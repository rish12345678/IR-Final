"""TREC run IO and run naming (AGENTS.md 4.3).

A run in memory is dict[qid, list[docid]] (best first). Files are written with
synthetic descending scores so rank order is unambiguous.
"""
from __future__ import annotations

from pathlib import Path

Run = dict[str, list[str]]


def run_name(retriever: str, queries: str, fusion: str, rerank: str) -> str:
    return f"{retriever}__{queries}__{fusion}__{rerank}"


def write_run(path: Path, run: Run, name: str, depth: int = 100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for qid in sorted(run):
            docs = run[qid][:depth]
            for rank, docid in enumerate(docs, start=1):
                f.write(f"{qid} Q0 {docid} {rank} {len(docs) - rank + 1:.6f} {name}\n")


def read_run(path: Path) -> Run:
    rows: dict[str, list[tuple[int, str]]] = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        qid, _, docid, rank, _score, _name = line.split()
        rows.setdefault(qid, []).append((int(rank), docid))
    return {q: [d for _, d in sorted(v)] for q, v in rows.items()}
