"""Dense bi-encoder + FAISS flat inner-product index (section 5.2).

`encoder` is any callable list[str] -> np.ndarray; it defaults to a
sentence-transformers model, and tests inject a fake one.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import faiss
import numpy as np


def _normalize(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype="float32")
    return x / np.clip(np.linalg.norm(x, axis=1, keepdims=True), 1e-12, None)


def st_encoder(model_name: str) -> Callable[[list[str]], np.ndarray]:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    return lambda texts: model.encode(texts, batch_size=64, show_progress_bar=False)


class DenseIndex:
    def __init__(self, encoder: Callable[[list[str]], np.ndarray]):
        self.encoder = encoder
        self.docids: list[str] = []
        self.index: faiss.Index | None = None

    def build(self, docs: list[dict]) -> "DenseIndex":
        self.docids = [d["docid"] for d in docs]
        emb = _normalize(self.encoder([f"{d.get('title', '')}. {d['text']}" for d in docs]))
        self.index = faiss.IndexFlatIP(emb.shape[1])
        self.index.add(emb)
        return self

    def search(self, query: str, k: int = 100) -> list[tuple[str, float]]:
        k = min(k, len(self.docids))
        scores, ids = self.index.search(_normalize(self.encoder([query])), k)
        return [(self.docids[int(i)], float(s)) for i, s in zip(ids[0], scores[0]) if i >= 0]

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(directory / "faiss.index"))
        (directory / "docids.json").write_text(json.dumps(self.docids))

    @classmethod
    def load(cls, directory: Path, encoder: Callable[[list[str]], np.ndarray]) -> "DenseIndex":
        idx = cls(encoder)
        idx.index = faiss.read_index(str(directory / "faiss.index"))
        idx.docids = json.loads((directory / "docids.json").read_text())
        return idx
