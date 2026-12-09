"""BM25 over title + text using bm25s (B1). Interface: search(query, k) -> [(docid, score)]."""
from __future__ import annotations

import json
from pathlib import Path

import bm25s


class BM25Index:
    def __init__(self, k1: float = 0.9, b: float = 0.4):
        self.k1, self.b = k1, b
        self.docids: list[str] = []
        self.model: bm25s.BM25 | None = None

    def build(self, docs: list[dict]) -> "BM25Index":
        self.docids = [d["docid"] for d in docs]
        texts = [f"{d.get('title', '')} {d['text']}" for d in docs]
        tokens = bm25s.tokenize(texts, stopwords="en", show_progress=False)
        self.model = bm25s.BM25(k1=self.k1, b=self.b)
        self.model.index(tokens, show_progress=False)
        return self

    def search(self, query: str, k: int = 100) -> list[tuple[str, float]]:
        k = min(k, len(self.docids))
        q = bm25s.tokenize(query, stopwords="en", show_progress=False)
        if not q.ids or not q.ids[0]:
            return []
        res = self.model.retrieve(q, k=k, show_progress=False)
        return [(self.docids[int(i)], float(s)) for i, s in zip(res.documents[0], res.scores[0])]

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.model.save(str(directory))
        (directory / "docids.json").write_text(json.dumps(self.docids))

    @classmethod
    def load(cls, directory: Path) -> "BM25Index":
        idx = cls()
        idx.model = bm25s.BM25.load(str(directory))
        idx.docids = json.loads((directory / "docids.json").read_text())
        return idx
