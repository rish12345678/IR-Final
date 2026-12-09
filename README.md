# Counter-Evidence Retrieval (CS 4220)

Retrieve documents that contradict or qualify a factual claim, rather than ones that only share its topic. See `AGENT.md` for the full spec, grade contract, and hard rules.

## Setup

```
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
export GEMINI_API_KEY=...      # only needed to fill the LLM cache
```

## Check

```
pytest
python -m cer.claims          # validate data/claims/claims.tsv
```

## Reproduce

```
python scripts/reproduce_all.py --offline
```

Status: code complete for everything that does not need claims or corpus (indexes, query pipeline, reranker, pooling, metrics, tables, A2 tooling). Waiting on claims.tsv, corpus sources, and annotations. Corpus download is not implemented.
