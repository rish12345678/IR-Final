"""Build data/qrels/qrels.txt (TREC) from label files.

  build_qrels.py                       # from data/llm_labels (the project's labels: LLM judge)
  build_qrels.py --source adjudicated  # from data/annotations/adjudicated (human labels, if ever used)
"""
import argparse
import sys

from cer import config
from cer.qrels import build_qrels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--source", choices=["llm", "adjudicated"], default="llm")
    args = ap.parse_args()
    src = config.DATA / ("llm_labels" if args.source == "llm" else "annotations/adjudicated")
    n = build_qrels(src, config.DATA / "qrels" / "qrels.txt")
    print(f"{n} judgments from {args.source}")
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main())
