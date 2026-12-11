"""Generate and cache counter-queries for all claims and styles in parallel (B6, BP4).

Inputs: claims.tsv. Output: cache/queries/<style>_<version>/<claim_id>.json. Resumable.
  gen_queries.py --workers 8 [--limit N]
"""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

from cer import claims as claims_mod
from cer.queries.generator import STYLES, generate


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    jobs = [(s, c["id"], c["claim"]) for c in claims_mod.load()[:args.limit] for s in STYLES]
    with ThreadPoolExecutor(args.workers) as ex:
        results = list(ex.map(lambda j: generate(*j), jobs))
    print(f"{len(results)} style/claim combos ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
