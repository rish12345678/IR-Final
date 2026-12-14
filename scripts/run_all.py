"""Produce every run in the section 5.5 matrix (B4-B6, BP5, AM2).

Inputs: indexes/, claims.tsv, cached/generated queries. Output: runs/<retriever>__<queries>__<fusion>__<rerank>.txt
Use --offline to read LLM caches only. Use --retrievers to limit (default from configs/retrieval.yaml).
"""
import argparse
import os
import sys

from cer import claims as claims_mod
from cer import config, pipeline
from cer.corpus.io import load_corpus
from cer.index.bm25 import BM25Index
from cer.index.dense import DenseIndex, st_encoder
from cer.index.hybrid import HybridIndex
from cer.runs import write_run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--retrievers", nargs="+")
    ap.add_argument("--methods", nargs="+", help="subset of query methods (default: all)")
    ap.add_argument("--reranks", nargs="+", help="subset of none/stance (default: all)")
    ap.add_argument("--stance-methods", nargs="+",
                    help="if given, stance reranking only for these methods (saves LLM cost)")
    args = ap.parse_args()
    if args.offline:
        os.environ["CER_OFFLINE"] = "1"
    cfg = config.load("retrieval")
    names = args.retrievers or cfg["retrievers"]
    claims = claims_mod.load()
    text = {d["docid"]: f"{d.get('title', '')}. {d['text']}" for d in load_corpus()}

    bm25 = BM25Index.load(config.INDEXES / "bm25")
    retrievers = {"bm25": bm25}
    if "dense" in names or "hybrid" in names:
        dense = DenseIndex.load(config.INDEXES / "dense", st_encoder(cfg["dense"]["model"]))
        retrievers["dense"] = dense
        retrievers["hybrid"] = HybridIndex(bm25, dense, cfg["rrf_k"], cfg["depth"])

    for rname, method, rerank in pipeline.matrix(names):
        if args.methods and method not in args.methods:
            continue
        if args.reranks and rerank not in args.reranks:
            continue
        if rerank == "stance" and args.stance_methods and method not in args.stance_methods:
            continue
        allowed = cfg.get("stance_methods", {}).get(rname, "all")
        if rerank == "stance" and allowed != "all" and method not in allowed:
            continue  # cost scoping, see configs/retrieval.yaml
        name = pipeline.name_for(rname, method, rerank)
        run = pipeline.make_run(claims, retrievers[rname], method, rerank, text.__getitem__,
                                depth=cfg["depth"], rrf_k=cfg["rrf_k"], rerank_depth=cfg["rerank_depth"])
        write_run(config.RUNS / f"{name}.txt", run, name, cfg["depth"])
        print("wrote", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
