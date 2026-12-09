"""Pooling for annotation (B3, hard rule 3).

Pools are the union of top-N docs across runs, shuffled with a fixed seed and stripped of
system names. `exclude` removes pairs that are already judged (for later pooling rounds).
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path


def build_pool(runs: dict[str, dict[str, list[str]]], qid: str, depth: int,
               exclude: set[str] | None = None, seed: int = 4220) -> list[str]:
    exclude = exclude or set()
    docs = {d for run in runs.values() for d in run.get(qid, [])[:depth]} - exclude
    ordered = sorted(docs)
    random.Random(f"{seed}-{qid}").shuffle(ordered)
    return ordered


def write_pool(out_dir: Path, qid: str, docids: list[str], corpus: dict[str, dict]) -> None:
    """Writes pool_<qid>.jsonl and a blank annotation sheet pool_<qid>.tsv (label column empty)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"pool_{qid}.jsonl", "w") as f:
        for d in docids:
            doc = corpus[d]
            f.write(json.dumps({"qid": qid, "docid": d, "title": doc.get("title", ""),
                                "text": doc["text"]}, ensure_ascii=False) + "\n")
    with open(out_dir / f"pool_{qid}.tsv", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["qid", "docid", "label", "title", "text"])
        for d in docids:
            w.writerow([qid, d, "", corpus[d].get("title", ""), corpus[d]["text"].replace("\n", " ")])
