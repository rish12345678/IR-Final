"""Build data/corpus/corpus.jsonl from claim seed queries (B1).

Inputs: data/claims/claims.tsv, configs/corpus.yaml. Output: data/corpus/corpus.jsonl,
results/corpus_manifest.json (SHA-256).

  --download   fetch OpenAlex abstracts/preprints/reports for every claim's seed queries
               (raw responses cached in data/corpus/raw/). News is not implemented yet.
  --finalize   chunk + dedupe corpus.jsonl and write the freeze manifest.
  --limit N    only the first N claims (smoke test; do not finalize a limited corpus).
"""
import argparse
import sys

from cer import claims as claims_mod
from cer import config
from cer.corpus.chunk import chunk_doc
from cer.corpus.dedupe import dedupe
from cer.corpus.io import CORPUS_PATH, load_corpus, write_corpus, write_manifest
from cer.corpus.openalex import gather


def download(limit: int | None) -> None:
    cfg = config.load("corpus")
    rows = claims_mod.load()[:limit]
    docs: dict[str, dict] = {}
    for r in rows:
        seeds = [q.strip() for q in r["seed queries"].split("|") if q.strip()]
        for d in gather(seeds, cfg["openalex"]):
            docs.setdefault(d["docid"], d)
        print(f"{r['id']}: {len(docs)} docs so far", flush=True)
    write_corpus(list(docs.values()), CORPUS_PATH)


def finalize() -> None:
    cfg = config.load("corpus")
    docs = load_corpus(CORPUS_PATH)
    lo, hi = cfg["chunking"]["target_words"]
    chunked = [c for d in docs for c in chunk_doc(d, (lo + hi) // 2, cfg["chunking"]["overlap_words"])]
    kept = dedupe(chunked, cfg["dedupe"]["threshold"])
    write_corpus(kept, CORPUS_PATH)
    print(f"{len(docs)} docs -> {len(chunked)} passages -> {len(kept)} after dedupe;", write_manifest())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    if not (args.download or args.finalize):
        ap.error("choose --download and/or --finalize")
    if args.download:
        download(args.limit)
    if args.finalize:
        finalize()
    return 0


if __name__ == "__main__":
    sys.exit(main())
