"""Build data/qrels/qrels.txt from data/annotations/adjudicated/*.tsv (hard rule 2: reads labels only)."""
import argparse
import sys

from cer import config
from cer.qrels import build_qrels


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    n = build_qrels(config.DATA / "annotations" / "adjudicated", config.DATA / "qrels" / "qrels.txt")
    print(f"{n} judgments")
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main())
