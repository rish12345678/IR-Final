"""LLM-as-judge pre-labels for pooled documents (B3 shortcut; output is PRELABELS, not human labels).

Inputs: runs/*.txt, corpus, claims. Output: data/prelabels/llm_judge/<qid>.tsv and
data/prelabels/qrels_llm.txt (TREC qrels for preliminary evaluation only).
Hide data/prelabels from human annotators until they finish (AGENTS.md rule 2).
Resumable: already-judged pairs are skipped.

  llm_judge.py --runs 'bm25__*' --depth 10 --workers 8
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.judge.llm_judge import PRELABEL_DIR, judge, load_prelabels, write_prelabels
from cer.pooling.pool import build_pool
from cer.runs import read_run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs", nargs="+", default=["*"])
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    paths = sorted({p for pat in args.runs for p in config.RUNS.glob(f"{pat}.txt")})
    runs = {p.stem: read_run(p) for p in paths}
    claims = {c["id"]: c for c in claims_mod.load()}
    corpus = {d["docid"]: d for d in load_corpus()}
    done = load_prelabels()
    todo = []
    for qid in sorted({q for r in runs.values() for q in r}):
        for docid in build_pool(runs, qid, args.depth):
            if (qid, docid) not in done:
                todo.append((qid, docid))
    print(f"{len(runs)} runs, {len(todo)} pairs to judge ({len(done)} already done)", flush=True)

    def work(pair):
        qid, docid = pair
        return pair, judge(claims[qid], corpus[docid])

    failed = 0
    with ThreadPoolExecutor(args.workers) as ex:
        for i, (pair, label) in enumerate(ex.map(work, todo), start=1):
            if label is None:
                failed += 1
            else:
                done[pair] = label
            if i % 100 == 0:
                print(f"{i}/{len(todo)} judged", flush=True)
                write_prelabels(done)
    write_prelabels(done)
    with open(config.DATA / "prelabels" / "qrels_llm.txt", "w") as f:
        for (qid, docid), label in sorted(done.items()):
            f.write(f"{qid} 0 {docid} {label}\n")
    print(f"done: {len(done)} labels, {failed} unparseable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
