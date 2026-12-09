"""Regenerate every report table from scratch (A3, AGENTS.md section 8).

Usage: python scripts/reproduce_all.py [--offline] [--rebuild-corpus]
Steps run in order; the script exits non-zero if any fails. Until the corpus and
adjudicated annotations exist, step 2 fails by design.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cer import claims  # noqa: E402
from cer.corpus.io import verify_manifest  # noqa: E402


def sh(script: str, *extra: str) -> int:
    return subprocess.call([sys.executable, str(ROOT / "scripts" / script), *extra])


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

    print("2. corpus")
    if args.rebuild_corpus:
        if sh("build_corpus.py", "--finalize"):
            return 1
    else:
        try:
            verify_manifest()
        except (OSError, RuntimeError) as e:
            print(f"FAILED: corpus check: {e}", file=sys.stderr)
            return 1

    steps = [("3. indexes", ["build_index.py"]),
             ("4-5. queries and runs", ["run_all.py"] + (["--offline"] if args.offline else [])),
             ("6. qrels", ["build_qrels.py"]),
             ("7-8. evaluation and tables", ["evaluate.py"])]
    for label, cmd in steps:
        print(label)
        if sh(*cmd):
            print(f"FAILED: {label}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
