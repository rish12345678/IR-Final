"""Build data/corpus/corpus.jsonl from claim seed queries plus distractors (B1).

Inputs: data/claims/claims.tsv, configs/corpus.yaml. Output: data/corpus/corpus.jsonl,
results/corpus_manifest.json (SHA-256).

Downloading is NOT implemented yet: it waits on the choice of news/report sources.
Once corpus.jsonl exists (however it was gathered), use --finalize to chunk, dedupe,
rewrite it and freeze the manifest.
"""
import argparse
import sys

from cer import config
from cer.corpus.chunk import chunk_doc
from cer.corpus.dedupe import dedupe
from cer.corpus.io import CORPUS_PATH, load_corpus, write_corpus, write_manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--finalize", action="store_true",
                    help="chunk + dedupe existing corpus.jsonl and write the freeze manifest")
    args = ap.parse_args()
    if not args.finalize:
        print("download step not implemented (needs corpus source choices); see --help", file=sys.stderr)
        return 2
    cfg = config.load("corpus")
    docs = load_corpus(CORPUS_PATH)
    lo, hi = cfg["chunking"]["target_words"]
    chunked = [c for d in docs for c in chunk_doc(d, (lo + hi) // 2, cfg["chunking"]["overlap_words"])]
    kept = dedupe(chunked, cfg["dedupe"]["threshold"])
    write_corpus(kept, CORPUS_PATH)
    print(f"{len(docs)} docs -> {len(chunked)} passages -> {len(kept)} after dedupe;", write_manifest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
