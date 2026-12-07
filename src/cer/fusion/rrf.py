"""Reciprocal rank fusion (B6, section 5.3). Implements B6.

Input:  list of ranked docid lists. Output: fused list of (docid, score), best first.
"""
from __future__ import annotations

from collections import defaultdict


def rrf(rankings: list[list[str]], k: int = 60, depth: int | None = None) -> list[tuple[str, float]]:
    scores: dict[str, float] = defaultdict(float)
    first_seen: dict[str, int] = {}
    for ranking in rankings:
        for rank, docid in enumerate(ranking[:depth], start=1):
            scores[docid] += 1.0 / (k + rank)
            first_seen.setdefault(docid, len(first_seen))
    # deterministic tie-break: first time the doc was seen
    return sorted(scores.items(), key=lambda kv: (-kv[1], first_seen[kv[0]]))
