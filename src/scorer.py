"""Path scorer: aligns a candidate relation path with the intent of a question.

The score combines two signals:

1. relation-intent alignment -- each edge of the path must be "licensed" by an
   intent word of the question (directed -> directed_by, language -> in_language...)
2. answer-type consistency -- a "what year" question should end at a year, a
   "who" question at a person, and so on.  The type ontology is induced from
   the knowledge graph itself (no external annotation is used).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set

from .kg import Edge, KnowledgeGraph
from .text import content_tokens, normalise, relation_of_token


def build_type_index(kg: KnowledgeGraph) -> Dict[str, Set[str]]:
    """Induce a fine-grained entity-type table from the relation schema.

    Value classes (year / genre / language / tag) come from the literal
    relations.  Person entities are further split into director / writer /
    actor according to the relation in which they appear as a tail, and films
    are marked as movie.  An entity may carry several types (a person can be
    both director and actor).
    """
    types: Dict[str, Set[str]] = {}
    role_rel = {"directed_by": "director", "written_by": "writer", "starred_actors": "actor"}
    for h, r, t in kg.triples:
        if r == "release_year":
            types.setdefault(t, set()).add("year")
        elif r == "has_genre":
            types.setdefault(t, set()).add("genre")
        elif r == "in_language":
            types.setdefault(t, set()).add("language")
        elif r == "has_tags":
            types.setdefault(t, set()).add("tag")
        elif r in role_rel:
            types.setdefault(t, set()).add(role_rel[r])
            types.setdefault(h, set()).add("movie")
        elif r in ("has_imdb_rating", "has_imdb_votes"):
            types.setdefault(h, set()).add("movie")
    return types


class PathScorer:
    """Scores a candidate path by optimally matching its relations to question tokens."""

    REUSE_DISCOUNT = 0.7
    TYPE_BONUS = 0.35

    def __init__(self, kg: Optional[KnowledgeGraph] = None, use_type: bool = True) -> None:
        self._cache: Dict[str, List[str]] = {}
        self.type_index: Dict[str, Set[str]] = build_type_index(kg) if kg is not None else {}
        self._qtype_cache: Dict[str, Optional[str]] = {}
        self.use_type = use_type

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _sim(relation: str, token: str) -> float:
        return 1.0 if relation_of_token(token) == relation else 0.0

    def question_tokens(self, question: str) -> List[str]:
        """Intent tokens of the question, deduplicated per relation.

        "when was X released" yields both "released" and "when", which both
        trigger release_year; keeping only the first avoids pretending that
        the question asks for two release-year hops.
        """
        if question not in self._cache:
            toks = content_tokens(question)
            seen_rel = set()
            kept = []
            for t in toks:
                r = relation_of_token(t)
                if r is not None:
                    if r in seen_rel:
                        continue
                    seen_rel.add(r)
                kept.append(t)
            self._cache[question] = kept
        return self._cache[question]

    # ----------------------------------------------------------- answer type
    ROLE_CUES = (
        ("director", ("director", "directed", "directing", "direct", "directs")),
        ("writer", ("writer", "written", "wrote", "write", "screenwriter", "author", "script")),
        ("actor", ("actor", "actress", "starred", "star", "acted", "acting", "costar",
                   "co-stars", "costars", "cast", "appear")),
    )

    def expected_type(self, question: str) -> Optional[str]:
        """Guess the expected answer type from interrogative cues.

        Value types (year / genre / language / tag) take precedence.  For
        person answers we look at the role cue closest to the interrogative
        "who": in "who directed the movies acted by X" the cue after "who"
        wins (director), while in "... were written by who" the cue before
        "who" wins (writer).
        """
        if question in self._qtype_cache:
            return self._qtype_cache[question]
        q = normalise(question)
        toks = set(q.replace("?", " ").replace(",", " ").split())
        etype: Optional[str] = None
        if "genre" in q or "genres" in q or "type" in toks or "types" in toks:
            etype = "genre"
        elif "language" in q or "languages" in q or "spoken" in q:
            etype = "language"
        elif ("year" in q or "years" in q or "when" in toks or "date" in q
              or "released" in q):
            etype = "year"
        elif "about" in toks or "describing" in q or "describe" in q or "words" in toks:
            etype = "tag"
        else:
            idx = q.find("who")
            role = None
            if idx >= 0:
                role = self._first_role(q[idx: idx + 45])
                if role is None:
                    role = self._last_role(q[:idx])
            else:
                role = self._first_role(q)
            if role is not None:
                etype = role
            elif q.strip().startswith("who") or " who " in q:
                etype = "person"
            elif ("what films" in q or "what movies" in q or "which movies" in q
                  or "which films" in q or "what film" in q or "what movie" in q):
                etype = "movie"
        self._qtype_cache[question] = etype
        return etype

    def _first_role(self, text: str) -> Optional[str]:
        best_pos, best_role = 10 ** 9, None
        for role, cues in self.ROLE_CUES:
            for c in cues:
                pos = text.find(c)
                if pos >= 0 and pos < best_pos:
                    best_pos, best_role = pos, role
        return best_role

    def _last_role(self, text: str) -> Optional[str]:
        best_pos, best_role = -1, None
        for role, cues in self.ROLE_CUES:
            for c in cues:
                pos = text.rfind(c)
                if pos > best_pos:
                    best_pos, best_role = pos, role
        return best_role

    def entity_types(self, entity: str) -> Set[str]:
        return self.type_index.get(entity, set())

    def entity_type(self, entity: str) -> str:
        ts = self.type_index.get(entity)
        return "/".join(sorted(ts)) if ts else "other"

    def _type_signal(self, exp: str, ent: Set[str]) -> float:
        """+1 on a compatible answer type, -1 on a conflicting one, 0 unknown."""
        if not ent:
            return 0.0
        if exp in ent:
            return 1.0
        if exp == "person" and ent & {"director", "writer", "actor"}:
            return 1.0
        if exp in ("director", "writer", "actor") and ent & {"director", "writer", "actor"}:
            return -1.0
        if exp in ("year", "genre", "language", "tag", "movie") and exp not in ent:
            if ent & {"year", "genre", "language", "tag", "movie"}:
                return -1.0
        return 0.0

    # ---------------------------------------------------------------- score
    def base_score(self, question: str, edges: Sequence[Edge]) -> float:
        """Relation-intent alignment only (no answer-type signal)."""
        if not edges:
            return 0.0
        tokens = self.question_tokens(question)
        if not tokens:
            return 0.0
        k = len(edges)
        mat = [[self._sim(e.relation, t) for t in tokens] for e in edges]

        pairs = []
        for i in range(k):
            for j in range(len(tokens)):
                if mat[i][j] > 0:
                    pairs.append((mat[i][j], i, j))
        pairs.sort(reverse=True)

        matched_edge = {}
        used_token = set()
        for val, i, j in pairs:
            if i in matched_edge or j in used_token:
                continue
            matched_edge[i] = val
            used_token.add(j)

        discount = self._reuse_discount(question)
        total = 0.0
        for i in range(k):
            if i in matched_edge:
                total += matched_edge[i]
            else:
                best = max(mat[i]) if mat[i] else 0.0
                total += best * discount
        return total / k

    @staticmethod
    def _reuse_discount(question: str) -> float:
        """Questions about "sharing" a relation legitimately use it twice."""
        q = normalise(question)
        cues = ("share", "same", "together", "co-star", "costar", "co-stars", "costars")
        return 0.95 if any(c in q for c in cues) else 0.7

    def score(self, question: str, edges: Sequence[Edge], use_type: Optional[bool] = None) -> float:
        base = self.base_score(question, edges)
        if use_type is None:
            use_type = self.use_type
        if not use_type or not edges:
            return base
        exp = self.expected_type(question)
        if exp is None:
            return base
        ent = self.entity_types(edges[-1].target)
        signal = self._type_signal(exp, ent)
        if signal == 0.0:
            return base
        return max(0.0, base + signal * self.TYPE_BONUS)

    # ------------------------------------------------------------ heuristic
    def edge_similarity(self, question: str, relation: str) -> float:
        tokens = self.question_tokens(question)
        if not tokens:
            return 0.0
        return max((self._sim(relation, t) for t in tokens), default=0.0)
