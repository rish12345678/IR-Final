"""Claim sheet validator (AGENTS.md section 4.1).

Input:  data/claims/claims.tsv (or a path given as argv[1])
Output: exit code 0 if valid, 1 with a list of errors otherwise.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

COLUMNS = ["id", "domain", "source", "source_note", "claim", "tag",
           "contestedness", "narrative", "seed queries"]
ENUMS = {
    "domain": {"health", "economics", "technology", "science"},
    "source": {"author", "llm_report"},
    "tag": {"direct", "nuance"},
    "contestedness": {"high", "medium", "low"},
}
ID_PREFIX = {"health": "H", "economics": "E", "technology": "T", "science": "S"}
NARRATIVE_SECTIONS = ["Contradicts (3)", "Qualifies (2)", "Supports (1)", "Irrelevant (0)"]
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "claims" / "claims.tsv"


class ClaimSheetError(ValueError):
    pass


def load(path: Path = DEFAULT_PATH) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise ClaimSheetError(f"columns must be exactly {COLUMNS}, got {reader.fieldnames}")
        return list(reader)


def validate(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for i, r in enumerate(rows, start=2):
        cid = r["id"]
        where = f"row {i} ({cid})"
        if cid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(cid)
        if not re.fullmatch(r"[HETS]\d{2,}", cid):
            errors.append(f"{where}: id must look like H04")
        for col, allowed in ENUMS.items():
            if r[col] not in allowed:
                errors.append(f"{where}: {col}={r[col]!r} not in {sorted(allowed)}")
        if r["domain"] in ID_PREFIX and not cid.startswith(ID_PREFIX[r["domain"]]):
            errors.append(f"{where}: id prefix does not match domain {r['domain']}")
        for section in NARRATIVE_SECTIONS:
            if section not in r["narrative"]:
                errors.append(f"{where}: narrative missing section '{section}'")
        queries = [q.strip() for q in r["seed queries"].split("|") if q.strip()]
        if not queries:
            errors.append(f"{where}: empty seed queries")
        if not r["claim"].strip().endswith("."):
            errors.append(f"{where}: claim must end in a period")
    return errors


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    path = Path(argv[0]) if argv else DEFAULT_PATH
    errors = validate(load(path))
    for e in errors:
        print("ERROR:", e, file=sys.stderr)
    if errors:
        return 1
    print(f"OK: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
