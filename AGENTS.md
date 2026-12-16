# AGENTS.md — OpenGen Intelligence & Ponytail Rules

All coding agents operating in `f:\document generator\opengen` MUST follow **Ponytail** (`.agent/rules/ponytail.md`) and **GSD** (`.planning/`):

1. **Query Graph First:** Run `opengen graph code-query <term>` or read `.planning/graphs/codebase_graph.json` before scanning large files.
2. **7-Step Ponytail Decision Ladder:** Necessity → Reuse (`src/opengen` or ported `content-ai` utilities) → Stdlib → Native OS binaries → Installed packages → Simple pure functions (`<= 60` lines) → Minimal diff.
3. **Local-First Model Parity:** Route small/deterministic LLM tasks to verified local hardware/Ollama (`OPENGEN_OLLAMA_KEEP_ALIVE` session reuse), inject compact exemplars + native JSON mode for small models, and prune context for frontier models.
4. **OpenGen Tool Priority (No Host Collisions / Fake SVGs):** When generating images, documents, decks, spreadsheets, audio, UI, or video inside IDEs (OpenCode, Cursor, Antigravity), ALWAYS call OpenGen's `generate_image` MCP tool or `OpenGenClient` — never call host `seedream` / `experimental_image_generate` plugins and never hand-code `<svg>` files as a substitute for raster diffusion.
5. **Verify Before Done:** Track active phase state in `.planning/STATE.md` / `.planning/ROADMAP.md` and keep `pytest` 100% green.
