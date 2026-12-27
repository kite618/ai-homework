"""Path search strategies over a knowledge graph.

Every strategy returns a ranked list of (score, path) tuples where ``path`` is
a list of :class:`~src.kg.Edge` objects starting at the anchor entity.
"""
from __future__ import annotations

import heapq
import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

from .kg import Edge, KnowledgeGraph
from .scorer import PathScorer

Path = List[Edge]
Scored = Tuple[float, Path]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _prefix_tokens(question: str, edges: Sequence[Edge], scorer: PathScorer) -> Tuple[float, set]:
    """Greedy token consumption for a path prefix. Returns (score_sum, used_tokens)."""
    tokens = scorer.question_tokens(question)
    used = set()
    total = 0.0
    for e in edges:
        best_j, best_v = -1, 0.0
        for j, t in enumerate(tokens):
            if j in used:
                continue
            v = scorer._sim(e.relation, t)
            if v > best_v:
                best_j, best_v = j, v
        if best_j >= 0:
            used.add(best_j)
            total += best_v
    return total, used


def _dedupe(scored: List[Scored], top_k: int = 50) -> List[Scored]:
    """Keep the best scoring path per distinct answer entity."""
    best: Dict[str, Scored] = {}
    for s, p in scored:
        ans = p[-1].target
        if ans not in best or s > best[ans][0]:
            best[ans] = (s, p)
    ranked = sorted(best.values(), key=lambda x: x[0], reverse=True)
    return ranked[:top_k]


# ---------------------------------------------------------------------------
# 1. breadth-first enumeration
# ---------------------------------------------------------------------------
def bfs_paths(kg: KnowledgeGraph, start: str, hop: int, width: int = 3000) -> List[Path]:
    """Enumerate simple paths of length exactly ``hop`` from ``start``.

    ``width`` caps the number of path prefixes kept at every depth so that
    hubs (e.g. a release year with 4000 incident edges) cannot explode.
    """
    frontier: List[Path] = [[]]
    for _ in range(hop):
        nxt: List[Path] = []
        for p in frontier:
            node = p[-1].target if p else start
            seen = {start} | {e.target for e in p}
            for e in kg.out_edges(node):
                if e.target in seen:  # avoid trivial cycles
                    continue
                nxt.append(p + [e])
        if not nxt:
            return []
        if len(nxt) > width:
            nxt = nxt[:width]
        frontier = nxt
    return frontier


def search_bfs(kg: KnowledgeGraph, scorer: PathScorer, question: str, start: str,
               hop: int, budget: int = 3000) -> List[Scored]:
    paths = bfs_paths(kg, start, hop, width=budget)
    scored = [(scorer.score(question, p), p) for p in paths if len(p) == hop]
    return _dedupe(scored)


# ---------------------------------------------------------------------------
# 2. beam search (budget-limited breadth first)
# ---------------------------------------------------------------------------
def search_beam(kg: KnowledgeGraph, scorer: PathScorer, question: str, start: str,
                hop: int, width: int = 8) -> List[Scored]:
    beam: List[Path] = [[]]
    for _ in range(hop):
        candidates: List[Path] = []
        for p in beam:
            node = p[-1].target if p else start
            seen = {start} | {e.target for e in p}
            for e in kg.out_edges(node):
                if e.target in seen:
                    continue
                candidates.append(p + [e])
        if not candidates:
            break
        scored = []
        for c in candidates:
            s, _ = _prefix_tokens(question, c, scorer)
            scored.append((s / len(c), c))
        scored.sort(key=lambda x: x[0], reverse=True)
        beam = [c for _, c in scored[:width]]
    return _dedupe([(scorer.score(question, p), p) for p in beam if len(p) == hop])


# ---------------------------------------------------------------------------
# 3. A* heuristic search
# ---------------------------------------------------------------------------
def search_astar(kg: KnowledgeGraph, scorer: PathScorer, question: str, start: str,
                 hop: int, budget: int = 1000) -> List[Scored]:
    """Best-first search with an admissible heuristic.

    g(n) = -(intent score already matched along the prefix)
    h(n) = -(optimistic score still obtainable in the remaining steps)
    f(n) = g(n) + h(n)
    """
    tokens = scorer.question_tokens(question)
    counter = 0
    # (f, -depth, tie) -> deeper nodes are expanded first on ties
    heap = [(0.0, 0, counter, [], frozenset())]
    complete: List[Scored] = []
    expanded = 0

    while heap and expanded < budget:
        f, _, _, path, used = heapq.heappop(heap)
        expanded += 1
        depth = len(path)

        if depth == hop:
            complete.append((scorer.score(question, path), path))
            continue

        node = path[-1].target if path else start
        seen = {start} | {e.target for e in path}

        for e in kg.out_edges(node):
            if e.target in seen:
                continue
            new_path = path + [e]
            score_sum, new_used = _prefix_tokens(question, new_path, scorer)
            g = -score_sum
            remaining = hop - len(new_path)
            free = len(tokens) - len(new_used)
            h = -float(min(remaining, free))
            counter += 1
            heapq.heappush(heap, (g + h, -len(new_path), counter, new_path, frozenset(new_used)))

    return _dedupe(complete)


# ---------------------------------------------------------------------------
# 4. Monte-Carlo tree search
# ---------------------------------------------------------------------------
class _MCTSNode:
    __slots__ = ("path", "parent", "children", "untried", "visits", "value")

    def __init__(self, path: Path, parent: Optional["_MCTSNode"], untried: List[Edge]):
        self.path = path
        self.parent = parent
        self.children: List["_MCTSNode"] = []
        self.untried = untried
        self.visits = 0
        self.value = 0.0


def search_mcts(kg: KnowledgeGraph, scorer: PathScorer, question: str, start: str,
                hop: int, rollouts: int = 120, c: float = 1.2,
                seed: int = 0) -> List[Scored]:
    rng = random.Random(seed)

    def expandable(path: Path) -> List[Edge]:
        node = path[-1].target if path else start
        seen = {start} | {e.target for e in path}
        return [e for e in kg.out_edges(node) if e.target not in seen]

    root = _MCTSNode([], None, expandable([]))
    leaves: List[Scored] = []

    for _ in range(rollouts):
        node = root
        # selection
        while not node.untried and node.children:
            node = max(
                node.children,
                key=lambda ch: (ch.value / ch.visits) + c * math.sqrt(
                    math.log(node.visits) / ch.visits) if ch.visits else 1e9,
            )
        # expansion
        if node.untried and len(node.path) < hop:
            idx = rng.randrange(len(node.untried))
            e = node.untried.pop(idx)
            child = _MCTSNode(node.path + [e], node, expandable(node.path + [e]))
            node.children.append(child)
            node = child
        # simulation
        path = list(node.path)
        while len(path) < hop:
            opts = expandable(path)
            if not opts:
                break
            # biased rollout: sample proportional to relation similarity
            weights = [0.15 + scorer.edge_similarity(question, e.relation) for e in opts]
            e = rng.choices(opts, weights=weights, k=1)[0]
            path.append(e)
        reward = scorer.score(question, path) if len(path) == hop else 0.0
        if len(path) == hop:
            leaves.append((reward, path))
        # back-propagation
        cur: Optional[_MCTSNode] = node
        while cur is not None:
            cur.visits += 1
            cur.value += reward
            cur = cur.parent

    return _dedupe(leaves)


# ---------------------------------------------------------------------------
# 5. genetic algorithm over relation sequences
# ---------------------------------------------------------------------------
def instantiate_sequence(kg: KnowledgeGraph, start: str, seq: Sequence[Tuple[str, int]],
                         limit: int = 200) -> List[Path]:
    """All paths from ``start`` that follow the given relation sequence."""
    frontier: List[Tuple[Path, str]] = [([], start)]
    for rel, direction in seq:
        nxt: List[Tuple[Path, str]] = []
        for path, node in frontier:
            seen = {start} | {e.target for e in path}
            for e in kg.out_edges(node):
                if e.relation == rel and e.direction == direction and e.target not in seen:
                    nxt.append((path + [e], e.target))
                    if len(nxt) >= limit:
                        break
            if len(nxt) >= limit:
                break
        frontier = nxt
        if not frontier:
            return []
    return [p for p, _ in frontier]


def search_ga(kg: KnowledgeGraph, scorer: PathScorer, question: str, start: str,
              hop: int, generations: int = 8, pop_size: int = 24,
              seed: int = 0, seeds: Optional[List[Path]] = None) -> List[Scored]:
    """Genetic search over relation sequences.

    Individuals are relation sequences of length ``hop``.  The initial
    population is seeded with the sequences discovered by A*/MCTS and padded
    with single-gene mutants that are verified to be instantiable on the graph,
    so that the population never collapses to unreachable sequences.
    """
    rng = random.Random(seed)
    alphabet = [(r, d) for r in kg.relations for d in (+1, -1)]

    population: List[Tuple[Tuple[str, int], ...]] = []
    seen = set()
    for p in (seeds or []):
        seq = tuple((e.relation, e.direction) for e in p)
        if seq not in seen:
            seen.add(seq)
            population.append(seq)
    base = list(population)
    tries = 0
    while len(population) < pop_size and base and tries < 300:
        tries += 1
        parent = list(rng.choice(base))
        pos = rng.randrange(hop)
        parent[pos] = rng.choice(alphabet)
        seq = tuple(parent)
        if seq in seen:
            continue
        if instantiate_sequence(kg, start, seq, limit=1):
            seen.add(seq)
            population.append(seq)
    tries = 0
    while len(population) < pop_size and tries < 500:
        tries += 1
        seq = tuple(rng.choice(alphabet) for _ in range(hop))
        if seq not in seen:
            seen.add(seq)
            population.append(seq)

    cache: Dict[Tuple, Tuple[float, List[Scored]]] = {}
    discovered: List[Scored] = []

    def evaluate(seq):
        if seq not in cache:
            paths = instantiate_sequence(kg, start, seq)
            if paths:
                scored = sorted(((scorer.score(question, p), p) for p in paths),
                                key=lambda x: x[0], reverse=True)
                cache[seq] = (scored[0][0], scored)
                discovered.extend(scored[:3])
            else:
                cache[seq] = (0.0, [])
        return cache[seq][0]

    for _ in range(generations):
        ranked = sorted(population, key=evaluate, reverse=True)
        elites = ranked[: max(2, pop_size // 5)]
        offspring = list(elites)
        while len(offspring) < pop_size:
            a = rng.choice(elites) if rng.random() < 0.7 else rng.choice(ranked)
            b = rng.choice(elites) if rng.random() < 0.7 else rng.choice(ranked)
            cut = rng.randrange(1, hop) if hop > 1 else 0
            child = a[:cut] + b[cut:]
            if rng.random() < 0.3:
                pos = rng.randrange(hop)
                child = child[:pos] + (rng.choice(alphabet),) + child[pos + 1:]
            offspring.append(child)
        population = offspring[:pop_size]

    return _dedupe(discovered)


# ---------------------------------------------------------------------------
# unified entry point
# ---------------------------------------------------------------------------
def search_hybrid(kg: KnowledgeGraph, scorer: PathScorer, question: str, start: str,
                  hop: int, seed: int = 0, use_ga: bool = True) -> List[Scored]:
    """Ensemble of MCTS and A* with consensus voting, plus an optional GA pass.

    MCTS and A* each contribute at most one vote per distinct (answer, path)
    pair, so tied scores are broken by how many searchers agree on the path.
    The genetic algorithm is used as a refinement pass: it only replaces the
    current best path when it discovers a strictly higher scoring one, which
    keeps the ensemble monotone (adding GA can never degrade the answer).
    """
    a = search_astar(kg, scorer, question, start, hop, budget=800)
    m = search_mcts(kg, scorer, question, start, hop, rollouts=120, seed=seed)

    votes: Dict[Tuple, int] = {}
    best: Dict[Tuple, Scored] = {}
    for results in (m, a):
        seen = set()
        for s, p in results:
            key = (p[-1].target, tuple((e.relation, e.direction) for e in p))
            if key in seen:
                continue
            seen.add(key)
            votes[key] = votes.get(key, 0) + 1
            if key not in best or s > best[key][0]:
                best[key] = (s, p)
    ranked = sorted(best.items(),
                    key=lambda kv: (round(kv[1][0], 4), votes[kv[0]]), reverse=True)
    ranked_paths = _dedupe([v for _, v in ranked])

    if use_ga and ranked_paths:
        g = search_ga(kg, scorer, question, start, hop, seed=seed,
                      seeds=[p for _, p in (m + a)[:16]])
        top_s, top_p = ranked_paths[0]
        for s, p in g:
            if s > top_s + 1e-6:
                top_s, top_p = s, p
        if top_p is not ranked_paths[0][1]:
            rest = [x for x in ranked_paths if x[1] is not top_p]
            ranked_paths = [(top_s, top_p)] + rest
    return ranked_paths


def run_search(method: str, kg: KnowledgeGraph, scorer: PathScorer, question: str,
               start: str, hop: int, seed: int = 0) -> List[Scored]:
    method = method.lower()
    if method == "bfs":
        return search_bfs(kg, scorer, question, start, hop)
    if method == "beam":
        return search_beam(kg, scorer, question, start, hop, width=8)
    if method == "astar":
        return search_astar(kg, scorer, question, start, hop, budget=800)
    if method == "mcts":
        return search_mcts(kg, scorer, question, start, hop, rollouts=120, seed=seed)
    if method == "ga":
        return search_ga(kg, scorer, question, start, hop, seed=seed)
    if method == "hybrid":
        return search_hybrid(kg, scorer, question, start, hop, seed=seed)
    if method == "hybrid_noga":
        return search_hybrid(kg, scorer, question, start, hop, seed=seed, use_ga=False)
    raise ValueError(f"unknown method: {method}")
