"""LLM-as-judge pre-labels (hard rule 2: written ONLY to data/prelabels/, never to annotations/ or qrels/).

This is the one place the claim narrative is fed to an LLM, because it plays the annotator's role.
The generator and the stance reranker must never see it (see tests). Judge labels are system
predictions and must be disclosed as LLM-judged wherever they are reported.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from cer import config
from cer.llm.client import complete

PRELABEL_DIR = config.DATA / "prelabels" / "llm_judge"
MAX_WORDS = 400


def build_prompt(claim: str, narrative: str, title: str, text: str, version: str = "v1") -> str:
    template = (config.ROOT / "prompts" / f"judge_{version}.txt").read_text(encoding="utf-8")
    doc = " ".join(text.split()[:MAX_WORDS])
    return (template.replace("{claim}", claim).replace("{narrative}", narrative)
            .replace("{title}", title).replace("{document}", doc))


def parse(output: str) -> int | None:
    try:
        obj = json.loads(re.sub(r"^```(?:json)?|```$", "", output.strip(), flags=re.M).strip())
        label = int(obj["label"])
        return label if label in (0, 1, 2, 3) else None
    except (ValueError, KeyError, TypeError):
        return None


def judge(claim: dict, doc: dict) -> int | None:
    llm = config.load("llm")
    version = "v1"
    out = complete(build_prompt(claim["claim"], claim["narrative"], doc.get("title", ""), doc["text"], version),
                   model=llm["model"], prompt_version=f"judge_{version}", temperature=0.0,
                   max_tokens=llm["max_tokens"])
    return parse(out)


def load_prelabels(directory: Path = PRELABEL_DIR) -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = {}
    for path in sorted(Path(directory).glob("*.tsv")):
        with open(path, newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                out[(row["qid"], row["docid"])] = int(row["label"])
    return out


def write_prelabels(labels: dict[tuple[str, str], int], directory: Path = PRELABEL_DIR) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    by_q: dict[str, list[tuple[str, int]]] = {}
    for (qid, docid), label in sorted(labels.items()):
        by_q.setdefault(qid, []).append((docid, label))
    for qid, rows in by_q.items():
        with open(directory / f"{qid}.tsv", "w", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["qid", "docid", "label"])
            w.writerows((qid, d, l) for d, l in rows)
