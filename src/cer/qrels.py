"""Annotation and qrels IO. Reads labels only; this module never invents labels.

Annotation files: data/annotations/{raw/<name>,adjudicated}/*.tsv with columns
`qid  docid  label` (header row required, label in 0..3).
Qrels (TREC): `qid 0 docid label`, built ONLY from adjudicated/ (hard rule 2).
"""
from __future__ import annotations

import csv
from pathlib import Path

LEGAL = {0, 1, 2, 3}
Qrels = dict[str, dict[str, int]]


def load_annotations(directory: Path) -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = {}
    for path in sorted(Path(directory).glob("*.tsv")):
        with open(path, newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                if row["label"].strip() == "":
                    continue  # unlabeled template row
                label = int(row["label"])
                if label not in LEGAL:
                    raise ValueError(f"{path}: illegal label {label}")
                key = (row["qid"], row["docid"])
                if key in out and out[key] != label:
                    raise ValueError(f"{path}: conflicting labels for {key}")
                out[key] = label
    return out


def build_qrels(adjudicated_dir: Path, out_path: Path) -> int:
    labels = load_annotations(adjudicated_dir)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        for (qid, docid), label in sorted(labels.items()):
            f.write(f"{qid} 0 {docid} {label}\n")
    return len(labels)


def read_qrels(path: Path) -> Qrels:
    q: Qrels = {}
    for line in Path(path).read_text().splitlines():
        if line.strip():
            qid, _, docid, label = line.split()
            q.setdefault(qid, {})[docid] = int(label)
    return q
