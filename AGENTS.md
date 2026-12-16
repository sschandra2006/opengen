# AGENTS.md — OpenGen Intelligence & Ponytail Rules

All coding agents operating in `f:\document generator\opengen` MUST follow **Ponytail** (`.agent/rules/ponytail.md`) and **GSD** (`.planning/`):

1. **Query Graph First:** Run `opengen graph code-query <term>` or read `.planning/graphs/codebase_graph.json` before scanning large files.
2. **7-Step Ponytail Decision Ladder:** Necessity → Reuse (`src/opengen` or ported `content-ai` utilities) → Stdlib → Native OS binaries → Installed packages → Simple pure functions (`<= 60` lines) → Minimal diff.
3. **Local-First Model Parity:** Route small/deterministic LLM tasks to verified local hardware/Ollama (`keep_alive="0s"`), inject compact exemplars + native JSON mode for small models, and prune context for frontier models.
4. **Verify Before Done:** Track active phase state in `.planning/STATE.md` / `.planning/ROADMAP.md` and keep `pytest` 100% green.
