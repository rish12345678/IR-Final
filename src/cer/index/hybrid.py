"""Hybrid retriever = RRF over BM25 and dense for the same query (section 5.2)."""
from __future__ import annotations

from cer.fusion.rrf import rrf


class HybridIndex:
    def __init__(self, bm25, dense, rrf_k: int = 60, depth: int = 100):
        self.parts = [bm25, dense]
        self.rrf_k, self.depth = rrf_k, depth

    def search(self, query: str, k: int = 100) -> list[tuple[str, float]]:
        rankings = [[d for d, _ in p.search(query, self.depth)] for p in self.parts]
        return rrf(rankings, k=self.rrf_k)[:k]
