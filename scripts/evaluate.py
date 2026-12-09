"""Compute nDCG@10, MAP, Recall@20, Trap@10, Judged@10, strata, significance, agreement (B7, BP3, A1).

Inputs: runs/, data/qrels/qrels.txt, claims.tsv, data/annotations/raw. Output: results/table_<n>_<slug>.{csv,md}.
"""
import argparse
import sys

from cer import claims as claims_mod
from cer import config
from cer.eval.tables import build_tables
from cer.qrels import read_qrels


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    qrels = read_qrels(config.DATA / "qrels" / "qrels.txt")
    build_tables(config.RUNS, qrels, claims_mod.load(), config.RESULTS,
                 raw_dir=config.DATA / "annotations" / "raw")
    return 0


if __name__ == "__main__":
    sys.exit(main())
