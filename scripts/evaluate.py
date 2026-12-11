"""Compute nDCG@10, MAP, Recall@20, Trap@10, Judged@10, strata, significance, agreement (B7, BP3, A1).

Inputs: runs/, qrels, claims.tsv, data/annotations/raw. Output: results/table_<n>_<slug>.{csv,md}.

  evaluate.py                                   # final: data/qrels/qrels.txt -> results/
  evaluate.py --qrels data/prelabels/qrels_llm.txt --out-dir results/preliminary_llm
                                                # PRELIMINARY tables from LLM-judge labels
"""
import argparse
import sys
from pathlib import Path

from cer import claims as claims_mod
from cer import config
from cer.eval.tables import build_tables
from cer.qrels import read_qrels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--qrels", type=Path, default=config.DATA / "qrels" / "qrels.txt")
    ap.add_argument("--out-dir", type=Path, default=config.RESULTS)
    args = ap.parse_args()
    build_tables(config.RUNS, read_qrels(args.qrels), claims_mod.load(), args.out_dir,
                 raw_dir=config.DATA / "annotations" / "raw")
    return 0


if __name__ == "__main__":
    sys.exit(main())
