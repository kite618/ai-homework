"""Ablation / main-result evaluation on MetaQA.

Usage:
    python -m experiments.evaluate --n 800 --hops 1 2 3 --out experiments/results/main.json
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from typing import Dict, List, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.calibrate import (PlattCalibrator, brier_score, expected_calibration_error,
                           high_confidence_error_rate)
from src.kg import KnowledgeGraph
from src.pipeline import QAEngine, parse_question
from src.scorer import PathScorer
from src.search import run_search
from src.text import STOPWORDS, tokenize


class OverlapScorer:
    """Weak baseline: token overlap between the relation names and the question.

    No stemming, no trigger lexicon, no answer-type constraint.
    """

    def score(self, question: str, edges: Sequence) -> float:
        q = set(tokenize(question)) - STOPWORDS
        if not q or not edges:
            return 0.0
        rel = set()
        for e in edges:
            rel |= set(e.relation.split("_"))
        return len(q & rel) / len(edges)

    # methods used by the search heuristics
    def edge_similarity(self, question: str, relation: str) -> float:
        q = set(tokenize(question)) - STOPWORDS
        return 1.0 if q & set(relation.split("_")) else 0.0

    @staticmethod
    def _sim(relation: str, token: str) -> float:
        return 1.0 if token in relation.split("_") else 0.0

    def question_tokens(self, question: str) -> List[str]:
        return [t for t in tokenize(question) if t not in STOPWORDS]


CONFIGS = [
    {"name": "BFS + 词重叠", "method": "bfs", "scorer": "overlap", "use_type": False},
    {"name": "BFS + 关系匹配", "method": "bfs", "scorer": "rel", "use_type": False},
    {"name": "BFS + 关系匹配 + 类型", "method": "bfs", "scorer": "rel", "use_type": True},
    {"name": "A* + 完整打分", "method": "astar", "scorer": "rel", "use_type": True},
    {"name": "MCTS + 完整打分", "method": "mcts", "scorer": "rel", "use_type": True},
    {"name": "A*+MCTS", "method": "hybrid_noga", "scorer": "rel", "use_type": True},
    {"name": "A*+MCTS+GA（本文）", "method": "hybrid", "scorer": "rel", "use_type": True},
]


def load_split(path: str, n: int, seed: int = 1) -> List[Tuple[str, set]]:
    lines = [l.rstrip("\n") for l in open(path, encoding="utf-8") if l.strip()]
    rng = random.Random(seed)
    if n < len(lines):
        lines = rng.sample(lines, n)
    out = []
    for l in lines:
        q, a = l.split("\t")
        out.append((q, set(a.split("|"))))
    return out


def f1_score(pred: str, gold: set) -> float:
    if pred in gold:
        p = 1.0
        r = 1.0 / len(gold)
        return 2 * p * r / (p + r)
    return 0.0


def run_config(kg: KnowledgeGraph, cfg: Dict, samples: List[Tuple[str, set]],
               hop: int, calibrator: PlattCalibrator | None = None) -> Dict:
    scorer = OverlapScorer() if cfg["scorer"] == "overlap" else PathScorer(kg, use_type=cfg["use_type"])
    engine = QAEngine(kg, scorer)

    hits = 0
    f1s = []
    probs = []
    labels = []
    lat = []
    n_cand = 0
    errors = 0
    per_type: Dict[str, List[int]] = {}

    for i, (q, gold) in enumerate(samples):
        t0 = time.perf_counter()
        res = engine.answer(q, hop, method=cfg["method"], seed=i)
        lat.append((time.perf_counter() - t0) * 1000)
        if res["error"]:
            errors += 1
        correct = int(res["answer"] in gold) if res["answer"] else 0
        hits += correct
        f1s.append(f1_score(res["answer"], gold) if res["answer"] else 0.0)
        n_cand += res.get("n_candidates", 0)
        s = res["score"]
        prob = calibrator.predict(s) if calibrator is not None else s
        probs.append(prob)
        labels.append(correct)

    n = len(samples)
    return {
        "name": cfg["name"],
        "method": cfg["method"],
        "scorer": cfg["scorer"],
        "use_type": cfg["use_type"],
        "n": n,
        "hits@1": round(hits / n, 4),
        "f1": round(sum(f1s) / n, 4),
        "avg_candidates": round(n_cand / n, 2),
        "avg_latency_ms": round(sum(lat) / n, 2),
        "errors": errors,
        "ece": round(expected_calibration_error(probs, labels), 4),
        "brier": round(brier_score(probs, labels), 4),
        "high_conf_error": round(high_confidence_error_rate(probs, labels), 4),
    }


def fit_calibrator(kg: KnowledgeGraph, cfg: Dict, samples: List[Tuple[str, set]],
                   hop: int) -> PlattCalibrator:
    scorer = PathScorer(kg, use_type=cfg["use_type"])
    engine = QAEngine(kg, scorer)
    scores, labels = [], []
    for i, (q, gold) in enumerate(samples):
        res = engine.answer(q, hop, method=cfg["method"], seed=i)
        scores.append(res["score"])
        labels.append(int(res["answer"] in gold) if res["answer"] else 0)
    cal = PlattCalibrator().fit(scores, labels)
    return cal


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/metaqa")
    ap.add_argument("--n", type=int, default=500, help="test questions per hop")
    ap.add_argument("--dev-n", type=int, default=120, help="dev questions per hop for calibration")
    ap.add_argument("--hops", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--out", default="experiments/results/main.json")
    args = ap.parse_args()

    kg = KnowledgeGraph.load(os.path.join(args.data, "kb", "kb.txt"))
    print("KG:", kg.stats())

    results: Dict[str, Dict] = {}
    for hop in args.hops:
        test = load_split(os.path.join(args.data, f"{hop}-hop", "qa_test.txt"), args.n)
        dev = load_split(os.path.join(args.data, f"{hop}-hop", "qa_dev.txt"), args.dev_n, seed=7)
        print(f"\n=== {hop}-hop (n={len(test)}) ===")
        results[str(hop)] = {}
        for cfg in CONFIGS:
            cal = fit_calibrator(kg, cfg, dev, hop)
            m = run_config(kg, cfg, test, hop, calibrator=cal)
            results[str(hop)][cfg["name"]] = m
            print(f"  {cfg['name']:24s} Hits@1={m['hits@1']:.3f} F1={m['f1']:.3f} "
                  f"cand={m['avg_candidates']:5.1f} {m['avg_latency_ms']:6.1f}ms "
                  f"ECE={m['ece']:.3f} HCE={m['high_conf_error']:.3f}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
    print("\nsaved", args.out)


if __name__ == "__main__":
    main()
