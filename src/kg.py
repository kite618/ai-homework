"""Knowledge graph loader and traversal utilities for MetaQA / WikiMovies."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple


@dataclass(frozen=True)
class Edge:
    """One traversable edge out of an entity.

    direction = +1 means head --relation--> tail (forward in kb.txt),
    direction = -1 means the edge is traversed backwards.
    """

    relation: str
    direction: int
    target: str

    @property
    def key(self) -> Tuple[str, int]:
        return (self.relation, self.direction)


class KnowledgeGraph:
    """In-memory knowledge graph with forward and reverse adjacency lists."""

    def __init__(self) -> None:
        self.triples: List[Tuple[str, str, str]] = []
        self._fwd: Dict[str, List[Edge]] = defaultdict(list)
        self._rev: Dict[str, List[Edge]] = defaultdict(list)
        self._entities = set()
        self._relations = set()

    # ------------------------------------------------------------------ load
    @classmethod
    def load(cls, path: str) -> "KnowledgeGraph":
        kg = cls()
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                parts = line.split("|")
                if len(parts) != 3:
                    continue
                head, rel, tail = (p.strip() for p in parts)
                kg.add(head, rel, tail)
        return kg

    def add(self, head: str, relation: str, tail: str) -> None:
        self.triples.append((head, relation, tail))
        self._fwd[head].append(Edge(relation, +1, tail))
        self._rev[tail].append(Edge(relation, -1, head))
        self._entities.add(head)
        self._entities.add(tail)
        self._relations.add(relation)

    # ------------------------------------------------------------- accessors
    @property
    def entities(self) -> set:
        return self._entities

    @property
    def relations(self) -> List[str]:
        return sorted(self._relations)

    def has_entity(self, name: str) -> bool:
        return name in self._entities

    def out_edges(self, entity: str) -> List[Edge]:
        """All edges leaving ``entity``, forward and reverse, deduplicated."""
        seen = set()
        result: List[Edge] = []
        for e in self._fwd.get(entity, []) + self._rev.get(entity, []):
            sig = (e.relation, e.direction, e.target)
            if sig not in seen:
                seen.add(sig)
                result.append(e)
        return result

    def degree(self, entity: str) -> int:
        return len(self.out_edges(entity))

    def reachable(self, start: str, max_hops: int) -> set:
        """Entities reachable from ``start`` within ``max_hops`` edges."""
        frontier = {start}
        visited = {start}
        for _ in range(max_hops):
            nxt = set()
            for node in frontier:
                for e in self.out_edges(node):
                    if e.target not in visited:
                        visited.add(e.target)
                        nxt.add(e.target)
            if not nxt:
                break
            frontier = nxt
        return visited

    def stats(self) -> Dict[str, object]:
        degrees = [self.degree(e) for e in self._entities]
        return {
            "entities": len(self._entities),
            "relations": len(self._relations),
            "triples": len(self.triples),
            "avg_degree": round(sum(degrees) / max(len(degrees), 1), 3),
            "max_degree": max(degrees) if degrees else 0,
        }
