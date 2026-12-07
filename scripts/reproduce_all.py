"""Regenerate every report table from scratch (A3, AGENTS.md section 8).

Usage: python scripts/reproduce_all.py [--offline] [--rebuild-corpus]
Steps run in order and the script exits non-zero if any fails. Steps 2-8 are
wired in as their scripts are implemented.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cer import claims  # noqa: E402

STEPS = [
    # (name, script) executed after claim validation; uncomment as implemented
    # ("build corpus", "build_corpus.py"),
    # ("build indexes", "build_index.py"),
    # ("produce runs", "run_all.py"),
    # ("evaluate", "evaluate.py"),
]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true", help="LLM cache read-only")
    ap.add_argument("--rebuild-corpus", action="store_true")
    args = ap.parse_args()
    if args.offline:
        os.environ["CER_OFFLINE"] = "1"

    errors = claims.validate(claims.load())
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("1. claims.tsv valid")

    for i, (name, script) in enumerate(STEPS, start=2):
        print(f"{i}. {name}")
        rc = subprocess.call([sys.executable, str(ROOT / "scripts" / script)])
        if rc != 0:
            print(f"FAILED: {name}", file=sys.stderr)
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
