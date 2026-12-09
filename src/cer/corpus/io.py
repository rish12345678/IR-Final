"""Corpus IO and freeze manifest (AGENTS.md 4.2). Supports B1."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

CORPUS_PATH = Path(__file__).resolve().parents[3] / "data" / "corpus" / "corpus.jsonl"
MANIFEST_PATH = Path(__file__).resolve().parents[3] / "results" / "corpus_manifest.json"
SOURCE_TYPES = {"abstract", "news", "report", "web"}


def load_corpus(path: Path = CORPUS_PATH) -> list[dict]:
    docs = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    ids = [d["docid"] for d in docs]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate docids in corpus")
    for d in docs:
        if d.get("source_type") not in SOURCE_TYPES:
            raise ValueError(f"{d['docid']}: bad source_type {d.get('source_type')!r}")
    return docs


def write_corpus(docs: list[dict], path: Path = CORPUS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False, sort_keys=True) + "\n")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_manifest(corpus_path: Path = CORPUS_PATH, manifest_path: Path = MANIFEST_PATH) -> dict:
    n = sum(1 for _ in open(corpus_path))
    m = {"sha256": sha256_file(corpus_path), "n_docs": n}
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(m, indent=2))
    return m


def verify_manifest(corpus_path: Path = CORPUS_PATH, manifest_path: Path = MANIFEST_PATH) -> None:
    """Raise if the corpus changed since it was frozen."""
    expected = json.loads(Path(manifest_path).read_text())["sha256"]
    actual = sha256_file(corpus_path)
    if expected != actual:
        raise RuntimeError(f"corpus hash mismatch: manifest {expected[:12]} vs file {actual[:12]}")
