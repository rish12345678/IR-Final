# Decisions

One line per design choice not covered by AGENTS.md.

- Scaffold uses `bm25s` for BM25 (no Java dependency); revisit if Pyserini is needed.
- Dependency versions in `pyproject.toml` are pinned; verify they resolve on first install.
- `AGENT.md` in the repo root is the spec (layout section calls it AGENTS.md).
- LLM provider is Gemini (google-genai SDK, key in GEMINI_API_KEY); model pinned to gemini-2.5-flash in configs/llm.yaml.
- Stance reranker tiers: contradicts/qualifies, then irrelevant, then supports (so supports sit below every pushback doc and trap rate is penalized); within a tier by score then first-stage order.
- Unparseable reranker output is recorded as stance=irrelevant, rationale=parse_error (countable in the cache) rather than crashing a full run.
- Counter-query file cache is cache/queries/<style>_<version>/<claim_id>.json (one dir per style because versions are per style).
- Run files get synthetic descending scores; only rank order is meaningful.
- Single-style and all4 runs fuse every sub-query ranking with one RRF (k=60); all4 pools all 12 sub-queries.
- GEMINI_MODEL in .env overrides configs/llm.yaml model; the cache key includes the model, and the cache records it, so runs stay reproducible.
