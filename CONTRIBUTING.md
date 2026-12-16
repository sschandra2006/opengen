# Contributing to OpenGen

Thank you for contributing to **OpenGen**! We follow **GSD** (phased milestones in `.planning/`), **Graphify** (AST symbol queries), and **Ponytail** (minimal, reusable, test-verified code).

---

## 1. Local Setup

```bash
git clone https://github.com/sschandra2006/opengen.git
cd opengen
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -e ".[dev,spreadsheets,vision]"
```

Verify your local toolchain and capabilities:
```bash
opengen doctor
opengen hardware profile
opengen setup-tools --dry-run
```

---

## 2. Engineering Standards

1. **Query Graph First:** Run `opengen graph code-query <symbol>` (or read `llms.txt`) before scanning large files.
2. **Ponytail 7-Step Decision Ladder:**
   - Necessity -> Reuse (`src/opengen`) -> Python stdlib -> Native OS binaries (`ffmpeg`, `typst`, `ollama`) -> Installed packages -> Simple pure functions (`<= 60` lines) -> Minimal diff.
3. **Model-Agnosticism & Local-First Parity:**
   - Never hardcode a single LLM vendor or API key.
   - Route deterministic/small tasks through `ProviderManager(..., task_complexity="trivial_local")` (`keep_alive="0s"`) and prune tool selection via `PreSwitchRouter`.
   - Register compact exemplars in `src/opengen/providers/exemplars.py` for new Pydantic output schemas.
4. **Anti-Bias & Quality Guardrails:**
   - Generation improvements wired through `UniversalQualityHarness` (`src/opengen/creative/universal_harness.py`) must preserve fresh context isolation, `>=25%` UCB1 exploration, `0.85` decay, and novelty guards.
   - All generators must pass deterministic offline fallbacks when optional binaries or cloud keys are absent.
5. **Security & Repo Hygiene:** Never commit `.env`, API keys, tunnel URLs, local user paths, or model binaries.

---

## 3. Running Tests & Rust Checks

```bash
# Full offline-safe Python test suite (recommended before every PR)
python -m pytest -q

# Fast repo hygiene & CI sanity check
python -m pytest tests/test_repo_hygiene.py tests/test_mcp_server.py tests/test_surface_parity.py -v

# Ponytail & AST Graphify audit
opengen graph code-build
opengen graph ponytail-audit

# Optional Rust workspace checks (when modifying crates/)
cargo test --manifest-path crates/opengen-core/Cargo.toml
cargo test --manifest-path crates/opengen-mcp/Cargo.toml
```

---

## 4. Pull Request Process

1. Fork or create a feature branch from `main`.
2. Ensure all edits normalize cleanly under [.gitattributes](.gitattributes) and `python -m pytest tests/test_repo_hygiene.py -v` passes.
3. Add or update targeted `tests/test_*.py` unit tests covering both primary paths and offline fallbacks.
4. Fill out [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) noting tested models, hardware tier, and local test results.
