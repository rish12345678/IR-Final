"""Pool candidates per claim for annotation (B3, hard rule 3).

Inputs: runs/*.txt, corpus. Output: data/pools/pool_<claim_id>.{jsonl,tsv} (shuffled, no system names;
the .tsv has an empty label column for annotators).

Initial pool (B3):  --runs 'bm25__claim__*' 'bm25__all4__*none' --depth 15
Final pooling:      --runs '*' --depth 10 --exclude-judged   (new unjudged docs only)
"""
import argparse
import sys

from cer import config
from cer.corpus.io import load_corpus
from cer.pooling.pool import build_pool, write_pool
from cer.qrels import load_annotations
from cer.runs import read_run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs", nargs="+", default=["*"], help="glob patterns over run names")
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--exclude-judged", action="store_true",
                    help="skip pairs already labeled in data/annotations/adjudicated")
    args = ap.parse_args()

    paths = sorted({p for pat in args.runs for p in config.RUNS.glob(f"{pat}.txt")})
    if not paths:
        print("no runs matched", file=sys.stderr)
        return 1
    runs = {p.stem: read_run(p) for p in paths}
    corpus = {d["docid"]: d for d in load_corpus()}
    judged = load_annotations(config.DATA / "annotations" / "adjudicated") if args.exclude_judged else {}
    qids = sorted({q for r in runs.values() for q in r})
    for qid in qids:
        exclude = {d for (q, d) in judged if q == qid}
        docs = build_pool(runs, qid, args.depth, exclude)
        write_pool(config.DATA / "pools", qid, docs, corpus)
        print(f"{qid}: {len(docs)} docs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
