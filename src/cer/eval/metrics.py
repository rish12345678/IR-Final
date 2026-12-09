"""Metrics (B7, BP3). Relevant = label >= 2.

nDCG@10 graded gains: label 3 -> 2, label 2 -> 1, labels 1/0 -> 0 (ALT_GAINS is the
robustness variant 3 -> 1, 2 -> 1). Trap@10 = (# top-10 docs labeled 1) / 10.
"""
from __future__ import annotations

import math

import pandas as pd

GAINS = {3: 2, 2: 1}
ALT_GAINS = {3: 1, 2: 1}


def _dcg(gains: list[float]) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg_at_k(ranked: list[str], q: dict[str, int], k: int = 10, gains: dict[int, int] = GAINS) -> float:
    got = _dcg([gains.get(q.get(d, 0), 0) for d in ranked[:k]])
    ideal = _dcg(sorted((gains.get(label, 0) for label in q.values()), reverse=True)[:k])
    return got / ideal if ideal > 0 else 0.0


def average_precision(ranked: list[str], q: dict[str, int]) -> float:
    rel = {d for d, label in q.items() if label >= 2}
    if not rel:
        return 0.0
    hits, total = 0, 0.0
    for i, d in enumerate(ranked, start=1):
        if d in rel:
            hits += 1
            total += hits / i
    return total / len(rel)


def recall_at_k(ranked: list[str], q: dict[str, int], k: int = 20) -> float:
    rel = {d for d, label in q.items() if label >= 2}
    return len(rel & set(ranked[:k])) / len(rel) if rel else 0.0


def trap_at_k(ranked: list[str], q: dict[str, int], k: int = 10) -> float:
    return sum(1 for d in ranked[:k] if q.get(d) == 1) / k


def relevant_at_k(ranked: list[str], q: dict[str, int], k: int = 10) -> float:
    return sum(1 for d in ranked[:k] if q.get(d, 0) >= 2) / k


def judged_at_k(ranked: list[str], q: dict[str, int], k: int = 10) -> float:
    return sum(1 for d in ranked[:k] if d in q) / k


def evaluate_run(run: dict[str, list[str]], qrels: dict[str, dict[str, int]],
                 gains: dict[int, int] = GAINS) -> pd.DataFrame:
    """Per-claim metrics for every claim that has qrels."""
    rows = []
    for qid in sorted(qrels):
        ranked, q = run.get(qid, []), qrels[qid]
        rows.append({"qid": qid,
                     "ndcg@10": ndcg_at_k(ranked, q, 10, gains),
                     "map": average_precision(ranked, q),
                     "recall@20": recall_at_k(ranked, q, 20),
                     "trap@10": trap_at_k(ranked, q),
                     "relevant@10": relevant_at_k(ranked, q),
                     "judged@10": judged_at_k(ranked, q)})
    return pd.DataFrame(rows).set_index("qid")
