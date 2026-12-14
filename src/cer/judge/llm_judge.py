"""LLM-as-judge relevance labels. These are THE labels for this project.

Project decision (recorded in DECISIONS.md): human annotation was dropped, so Gemini labels the
pooled (claim, document) pairs on the 0-3 scale and those labels become the qrels. Reports must
say the labels are LLM-judged, not human. This deviates from AGENTS.md rule 2 on purpose.

Narrative use: the guided judge sees the claim narrative, like a human annotator would. The query
generator and the stance reranker must never see it (see tests). A narrative-free judge variant
exists only as a reliability check.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from cer import config
from cer.llm.client import complete

LABEL_DIR = config.DATA / "llm_labels"
NOGUIDE_DIR = config.DATA / "llm_labels_noguide"
MAX_WORDS = 400


def build_prompt(claim: str, narrative: str, title: str, text: str, version: str = "v1") -> str:
    template = (config.ROOT / "prompts" / f"judge_{version}.txt").read_text(encoding="utf-8")
    doc = " ".join(text.split()[:MAX_WORDS])
    return (template.replace("{claim}", claim).replace("{narrative}", narrative)
            .replace("{title}", title).replace("{document}", doc))


def build_noguide_prompt(claim: str, title: str, text: str, version: str = "v1") -> str:
    template = (config.ROOT / "prompts" / f"judge_noguide_{version}.txt").read_text(encoding="utf-8")
    doc = " ".join(text.split()[:MAX_WORDS])
    return template.replace("{claim}", claim).replace("{title}", title).replace("{document}", doc)


def parse(output: str) -> int | None:
    try:
        obj = json.loads(re.sub(r"^```(?:json)?|```$", "", output.strip(), flags=re.M).strip())
        label = int(obj["label"])
        return label if label in (0, 1, 2, 3) else None
    except (ValueError, KeyError, TypeError):
        return None


def judge(claim: dict, doc: dict) -> int | None:
    llm = config.load("llm")
    out = complete(build_prompt(claim["claim"], claim["narrative"], doc.get("title", ""), doc["text"]),
                   model=llm["model"], prompt_version="judge_v1", temperature=0.0,
                   max_tokens=llm["max_tokens"])
    return parse(out)


def judge_noguide(claim: dict, doc: dict) -> int | None:
    llm = config.load("llm")
    out = complete(build_noguide_prompt(claim["claim"], doc.get("title", ""), doc["text"]),
                   model=llm["model"], prompt_version="judge_noguide_v1", temperature=0.0,
                   max_tokens=llm["max_tokens"])
    return parse(out)


def load_labels(directory: Path = LABEL_DIR) -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = {}
    for path in sorted(Path(directory).glob("*.tsv")):
        with open(path, newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                out[(row["qid"], row["docid"])] = int(row["label"])
    return out


def write_labels(labels: dict[tuple[str, str], int], directory: Path = LABEL_DIR) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    by_q: dict[str, list[tuple[str, int]]] = {}
    for (qid, docid), label in sorted(labels.items()):
        by_q.setdefault(qid, []).append((docid, label))
    for qid, rows in by_q.items():
        with open(directory / f"{qid}.tsv", "w", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["qid", "docid", "label"])
            w.writerows((qid, d, l) for d, l in rows)
