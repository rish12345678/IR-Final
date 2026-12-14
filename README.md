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

Status: complete for the report. 49 claims, 7,285-passage OpenAlex corpus, 24 evaluated runs (BM25, dense, hybrid; stance reranker on BM25 claim, negation, all4). Relevance labels are LLM-judged (2,229 pairs, data/llm_labels); there is no human annotation. A2 was not run (LLM credits). `python scripts/reproduce_all.py --offline` regenerates every table from the committed cache in about 7 minutes.
