"""End-to-end question answering pipeline."""
from __future__ import annotations

import re
import time
from typing import Dict, List, Optional, Tuple

from .kg import KnowledgeGraph
from .scorer import PathScorer
from .search import run_search

_ENTITY_RE = re.compile(r"\[([^\]]+)\]")


def parse_question(question: str, kg: Optional[KnowledgeGraph] = None
                   ) -> Tuple[str, str, List[str]]:
    """Split a MetaQA question into (anchor entity, clean text, all entities).

    MetaQA marks the topic entity with square brackets.  If no bracket is
    present we fall back to longest-string matching against the KB entities.
    """
    marked = _ENTITY_RE.findall(question)
    clean = _ENTITY_RE.sub(" ", question)
    if marked:
        return marked[0].strip(), clean, [m.strip() for m in marked]
    if kg is not None:
        hits = [e for e in kg.entities if len(e) >= 3 and e.lower() in question.lower()]
        if hits:
            anchor = max(hits, key=len)
            return anchor, clean.replace(anchor, " "), [anchor]
    return "", clean, []


class QAEngine:
    """Runs the hybrid path search and returns a structured answer."""

    def __init__(self, kg: KnowledgeGraph, scorer: Optional[PathScorer] = None) -> None:
        self.kg = kg
        self.scorer = scorer or PathScorer(kg)

    def answer(self, question: str, hop: int, method: str = "hybrid",
               top_k: int = 5, seed: int = 0) -> Dict:
        t0 = time.time()
        anchor, clean, entities = parse_question(question, self.kg)
        result: Dict = {
            "question": question,
            "anchor": anchor,
            "hop": hop,
            "method": method,
            "answer": None,
            "score": 0.0,
            "path": [],
            "candidates": [],
            "error": None,
        }
        if not anchor or not self.kg.has_entity(anchor):
            result["error"] = "anchor entity not found in knowledge graph"
            result["elapsed_ms"] = round((time.time() - t0) * 1000, 2)
            return result

        scored = run_search(method, self.kg, self.scorer, clean, anchor, hop, seed=seed)
        if not scored:
            result["error"] = "no path found"
            result["elapsed_ms"] = round((time.time() - t0) * 1000, 2)
            return result

        best_score, best_path = scored[0]
        result["answer"] = best_path[-1].target
        result["score"] = round(best_score, 4)
        result["path"] = [
            {
                "head": anchor if i == 0 else best_path[i - 1].target,
                "relation": e.relation,
                "direction": "forward" if e.direction > 0 else "reverse",
                "tail": e.target,
            }
            for i, e in enumerate(best_path)
        ]
        result["candidates"] = [
            {"answer": p[-1].target, "score": round(s, 4),
             "relations": [e.relation for e in p]}
            for s, p in scored[:top_k]
        ]
        result["n_candidates"] = len(scored)
        result["elapsed_ms"] = round((time.time() - t0) * 1000, 2)
        return result
