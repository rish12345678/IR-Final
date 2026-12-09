"""Build BM25 and dense indexes over the frozen corpus (B1, section 5.2).

Inputs: data/corpus/corpus.jsonl, configs/retrieval.yaml. Output: indexes/bm25, indexes/dense.
"""
import argparse
import sys

from cer import config
from cer.corpus.io import load_corpus
from cer.index.bm25 import BM25Index
from cer.index.dense import DenseIndex, st_encoder


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-dense", action="store_true")
    args = ap.parse_args()
    cfg = config.load("retrieval")
    docs = load_corpus()
    BM25Index(cfg["bm25"]["k1"], cfg["bm25"]["b"]).build(docs).save(config.INDEXES / "bm25")
    print(f"bm25: {len(docs)} passages")
    if not args.skip_dense:
        DenseIndex(st_encoder(cfg["dense"]["model"])).build(docs).save(config.INDEXES / "dense")
        print("dense: done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
