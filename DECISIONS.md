# Decisions

One line per design choice not covered by AGENTS.md.

- Scaffold uses `bm25s` for BM25 (no Java dependency); revisit if Pyserini is needed.
- Dependency versions in `pyproject.toml` are pinned; verify they resolve on first install.
- `AGENT.md` in the repo root is the spec (layout section calls it AGENTS.md).
