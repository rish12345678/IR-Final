"""LLM-judge relevance labels for pooled documents (B3, rule 3). These labels ARE the qrels source.

Inputs: runs/*.txt, corpus, claims. Output: data/llm_labels/<qid>.tsv. Resumable: judged pairs are skipped.
Pools the top --depth documents of every matched run (union per claim), so every system is judged.

  llm_judge.py --runs 'bm25__*' --depth 20 --workers 16
  llm_judge.py --runs 'dense__*' 'hybrid__*' --depth 10
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

from cer import claims as claims_mod
from cer import config
from cer.corpus.io import load_corpus
from cer.judge.llm_judge import judge, load_labels, write_labels
from cer.pooling.pool import build_pool
from cer.runs import read_run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs", nargs="+", default=["*"])
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    paths = sorted({p for pat in args.runs for p in config.RUNS.glob(f"{pat}.txt")})
    runs = {p.stem: read_run(p) for p in paths}
    claims = {c["id"]: c for c in claims_mod.load()}
    corpus = {d["docid"]: d for d in load_corpus()}
    done = load_labels()
    todo = [(qid, d) for qid in sorted({q for r in runs.values() for q in r})
            for d in build_pool(runs, qid, args.depth) if (qid, d) not in done]
    print(f"{len(runs)} runs, {len(todo)} pairs to judge ({len(done)} already done)", flush=True)

    def work(pair):
        return pair, judge(claims[pair[0]], corpus[pair[1]])

    failed = 0
    with ThreadPoolExecutor(args.workers) as ex:
        for i, (pair, label) in enumerate(ex.map(work, todo), start=1):
            if label is None:
                failed += 1
            else:
                done[pair] = label
            if i % 200 == 0:
                print(f"{i}/{len(todo)} judged", flush=True)
                write_labels(done)
    write_labels(done)
    print(f"done: {len(done)} labels, {failed} unparseable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
