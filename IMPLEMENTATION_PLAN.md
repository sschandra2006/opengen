# OpenGen — Final 100% Open-Source Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> **Status:** FINAL PLAN — **do NOT modify source code or run tests until the human approves execution.**

**Goal:** Make OpenGen (`F:\document generator\opengen`, Apache-2.0) a **simple, easy-to-use, 100% free & open-source local multi-modal studio** with **zero paid generator apps inside the module** — driven by a **model-agnostic LLM brain** (Claude, Codex, Gemini, OpenRouter, or free local Ollama/llama.cpp/vLLM), automatically sized to **any PC's live hardware** (`CPU-only` through `80+ GB` GPUs, Apple Silicon `MPS`, AMD `ROCm`, Intel Arc `DirectML`), producing honest non-placeholder outputs across **11 engines + `DiagramEngine`**, and validated by a **4-level scale test pyramid**.

**Architecture:** Preserve OpenGen's verified foundation (`245` `.py` files / `34,841` LOC, `69` test files, `2` Rust crates: `opengen-core` PyO3 + `opengen-mcp` proxy, `41` Python MCP tools, `dense_dsl.py`, `schema_projector.py`, `PreSwitchRouter`, `ToolRAGIndex`, `OnnxSemanticRanker`, `UniversalQualityHarness`, `SkillOptimizer`, bundled `typst.exe`, `vtracer.exe`, `embed/model.onnx`, `kokoro-v1.0.onnx`). Remove the 3 paid generator adapters (`openai_dalle.py`, `recraft_vector.py`, `together_flux.py`) from the core engine path; add continuous `ResourceBudget` selection, cross-platform `opengen init`, native GBNF/JSON-schema decoding + `Qwen3` `/no_think` + Chain of Draft + `TOON` inputs + L1 Motion Line-DSL, unified `entry_points` open-source catalog, `strict_no_placeholder` + `privacy_mode="offline_only"`, Open-Higgsfield-style local ComfyUI camera/LoRA/IP-Adapter/ControlNet workflows, lazy best-in-class open-weight adapters (`ACE-Step 1.5`, `Qwen3-TTS`, `PaddleOCR-VL` / `MinerU 2.5`, `Wan 2.2` / `LTX-2.5`, `TRELLIS.2`), MIT-default video bridges (`Remotion` opt-in), and a sandboxed `CodeEngine` (`udiff` patching + AST/test verification).

**Tech Stack:** Python `>=3.11` (`hatchling`, `pydantic`, `typer`, `fastapi`, `litellm`, `httpx`, `onnxruntime`, `pytest`, `hypothesis`), Rust (`crates/opengen-core`, `crates/opengen-mcp`), 100% free/open-source local engines (`ComfyUI`, `Diffusers`, `Ollama`/`llama.cpp`/`vLLM`, `FFmpeg`, `Typst`, `vtracer`, `D2`, `Kokoro-82M`, `Qwen3-TTS`, `ACE-Step 1.5`, `faster-whisper`, `Docling`/`MinerU 2.5`/`PaddleOCR-VL`, `TRELLIS.2`, `Sculta`/`FreeCAD`, `Manim`/`Motion Canvas`).

**Aligned Project Reports:**
- Full 245-file audit & engine model matrix: `opengen_final_research_report.md` (artifact dir)
- Hardware-neutral open-source blueprint: `opengen_open_source_blueprint.md` (artifact dir)
- Standalone first-report vs. real-code audit: `opengen_first_report_vs_real_code.md` (artifact dir)
- Standalone single-model & zero-API-key feasibility audit *(kept separate, not merged into blueprint)*: `opengen_single_model_audit_report.md` (artifact dir)

## Global Constraints

- **Zero paid generator apps inside OpenGen:** No paid SaaS APIs (`openai_dalle.py`, `recraft_vector.py`, `together_flux.py`, Higgsfield SaaS, Veo, Kling, Seedance, ElevenLabs, Suno, Udio, Tripo, Meshy, Ideogram) in the core module. Only the **LLM orchestrator/brain** is bring-your-own (Claude, Codex, Gemini, OpenRouter, or free local Ollama/llama.cpp/vLLM).
- **Optional publishers stay isolated:** `publisher_instagram.py` and `publisher_postiz.py` are optional *publishing* targets (not generators) and remain disabled unless explicitly configured.
- **Hardware neutrality:** Zero hardcoded GPU marketing-name allowlists. All sizing derives from measured `usable_mem_gb`, `available_ram_gb`, `free_disk_gb`, `accelerator`, and `hw_encoders`.
- **License safety:** Core repo stays `Apache-2.0`. Optional non-commercial / region-restricted weights (e.g., `F5-TTS`, `Hunyuan3D`, `Remotion` commercial SaaS terms) MUST carry `commercial_safe=False` / `region_notes` and require explicit opt-in.
- **Supply-chain & install safety:** Python `>=3.11`. Never install/upgrade system-wide tools silently. Downloads stay inside `DATA_DIR` or `~/.opengen/`, display plan + disk/VRAM/license/SHA-256 first, enforce pinned SHA-256 verification before activation, back up `.env` before additive merges, and never commit weights `>50 MB`.
- **Privacy & honesty:** `OPENGEN_ALLOW_PUBLIC_AI` defaults to `"0"`. `privacy_mode="offline_only"` blocks every outbound HTTP/CDN call (incl. `edge_tts`, `pollinations.ai`, and `cdn.tailwindcss.com` ×3 in `ui/engine.py`). Under `strict_no_placeholder=True`, no engine may silently emit a `220 Hz` sine beep, NumPy chord loop, Pillow geometric card, or empty transcript.
- **Simplicity:** Canonical studio names (`document`, `presentation`, `image`, `diagram`, `handwriting`, `motion`, `social`, `audio`, `ui`, `spreadsheet`, `model3d`, `code`), one `opengen init`, one `opengen doctor`, one `opengen.profile.json`.
- **Active repository root:** `F:\document generator\opengen` (with a space; `F:\documentgenerator\opengen` does not exist).

## Review Focus

1. **Zero paid generator paths in core:** Calling `ImageEngine.generate_image()` with no cloud keys must never invoke `api.openai.com`, `api.together.xyz`, or `external.api.recraft.ai`. *(Pinned in Task 1)*
2. **Kokoro auto-discovery + SHA-256 fail-closed:** `data/models/kokoro/` must be discovered automatically after `opengen setup-tools --apply`, and tampered downloads must fail closed & delete `.part` files. *(Pinned in Task 2)*
3. **Continuous hardware scaling:** `0 GB` CPU-only, `4 GB`, `8 GB` (e.g. RTX 4060), `12 GB`, `16 GB`, `24–80+ GB`, Apple Silicon `MPS`, `ROCm`, and `DirectML` must each resolve a valid non-overflowing `ResourceBudget`. *(Pinned in Task 4)*
4. **Honest errors under `strict_no_placeholder=True` + offline UI:** Missing local media backends must raise `MissingBackendError` with an actionable `opengen init` command; `offline_only=True` must emit zero `cdn.tailwindcss.com` tags and block `edge-tts` / `pollinations.ai`. *(Pinned in Task 8)*
5. **Sandboxed `CodeEngine` safety:** Unapproved execution raises `PermissionError`, path traversal raises `ValueError`, and runaway loops terminate cleanly on timeout. *(Pinned in Task 11)*
6. **Physical realism of "1B prompts" testing:** Executing `10^9` real end-to-end neural generations sequentially on one PC is physically impossible (`10^9 × 1 s ≈ 31.7 years`; even at `10 ms` each, `115.7 days`). The test pyramid (Task 13) uses **`100K–1M+` CPU fuzz/property tests + pairwise matrix + `100–500` real golden prompts + resumable `10K+` soak campaign** to achieve mathematically rigorous coverage in realistic time.

---

## Verified Current Baseline (`[Observed]` Read-Only Audit)

- **Only 3 paid generator adapter files** exist inside `src/opengen/engines/`: `image/providers/openai_dalle.py`, `image/providers/recraft_vector.py`, `image/providers/together_flux.py`.
- **3 external CDN/net leaks** inside engines: `ui/engine.py` lines `89, 168, 338` (`cdn.tailwindcss.com`), `audio/engine.py:127-131` (`edge_tts`), `image/providers/public_ai.py:34` (`pollinations.ai`, already gated by `OPENGEN_ALLOW_PUBLIC_AI=1`).
- **Missing high-value SLM wins (all `0` real hits in `src/opengen/*.py`):** `llguidance`, `xgrammar`, `gbnf`, `outlines` *(11 hits = English word)*, `no_think`, `chain of draft`, `TOON` *(17 hits = `"cartoon"`)*, `llmlingua`, `dspy`, `textgrad`, `unsloth`, `grpo`, `rlvr`, `udiff`, `optillm`, `routellm`, `mistral.rs`.
- **Active license check needed:** `remotion` has `15` hits inside `src/opengen/` (`motion/explainer_bridges.py`).
- **CLI/Doc drift:** duplicate `@app.command("doctor")` (`cli/main.py:686, 980`), duplicate `"Engine 6:"` (`cli/main.py:42, 49`), stale `"5 engines"` (`governor.py`), stale `"10 tools / 4 engines"` (`mcp/server.py`, really `41` Python MCP tools / `10` engine dirs), `kokoro_adapter.py` misses `data/models/kokoro/`, `bootstrap.py` omits pinned SHA-256 digests in `TOOL_CATALOG`.
- **Pre-existing uncommitted repo files (do NOT overwrite carelessly):** `src/opengen/client.py`, `src/opengen/hardware/capabilities.py`, `src/opengen/mcp/server.py`, `src/opengen/engines/model3d/`, `tests/test_model3d_engine.py`, `ayanokoji_classroom_of_elite*.png/.svg`, `media/`.

---

## File Structure Overview

- **Phase 0 (Tasks 1–3):** Paid-generator removal from core, `Kokoro` path fix, SHA-256 pinning, grounding heuristic fix, CLI deduplication, `README.md` / `pyproject.toml` simplification.
- **Phase 1 (Tasks 4–6):** Vendor-neutral `ResourceBudget` (`hardware/budget.py`), simple cross-platform `opengen init` (`hardware/setup_wizard.py`), native GBNF/JSON-schema decoding + `Qwen3` `/no_think` + Chain of Draft + `TOON` input encoder + L1 Motion Line-DSL (`providers/constrained.py`, `domain/dense_dsl.py`).
- **Phase 2 (Tasks 7–9):** Unified open-source `ProviderCatalog` + `entry_points` plugins (`providers/catalog.py`), `strict_no_placeholder` + `offline_only` + inline CSS in `UIEngine`, Rust MCP tool-profile pruning (`crates/opengen-mcp/src/main.rs`).
- **Phase 3 (Tasks 10–12):** `CharacterProfileStore` + Open-Higgsfield ComfyUI cinema/camera/LoRA/IP-Adapter presets + `LocalDiffusersAdapter` CFG fix, lazy open-source adapters (`ACE-Step 1.5`, `Qwen3-TTS`, `PaddleOCR-VL` / `MinerU 2.5`, `Wan 2.2` / `LTX-2.5`, `TRELLIS.2`, MIT-default video bridges with `Remotion` opt-in), and sandboxed `CodeEngine` (11th engine, `udiff` patching, reused by `motion`/`model3d`/`spreadsheet`/`ui`).
- **Phase 4 (Tasks 13–14):** **4-Level Scale Test Pyramid** (`Hypothesis` `100K–1M+` fuzz + pairwise matrix + real golden suite + resumable `10K+` soak campaign), provider conformance suite, Docker profiles (`cpu`/`cuda`/`rocm`), `docs/HARDWARE_TIERS.md`, `docs/PLUGINS.md`.

---

## Phase 0 — Pure Open-Source Cleanup, Security & Simplicity

### Task 1: Retire Paid Generator Adapters From Core Engine Path

**Files:**
- Modify: `src/opengen/engines/image/engine.py` (remove default routing to `TogetherFluxAdapter`, `OpenAIDalleAdapter`, `RecraftVectorAdapter`; route default to local `comfy` → `local_diffusers` → `DiagramEngine` SVG / `MissingBackendError`)
- Archive/Remove from default exports: `src/opengen/engines/image/providers/openai_dalle.py`, `recraft_vector.py`, `together_flux.py` (move out of core or isolate behind explicit non-default warning until deleted per maintainer decision)
- Modify: `.env.example` (group LLM brain keys separately as optional; remove paid image/media generator keys from core required section)
- Test: `tests/test_no_paid_generators.py`

**Interfaces:**
- Produces: `ImageEngine.generate_image()` never imports or calls `api.openai.com`, `api.together.xyz`, or `external.api.recraft.ai`.

- [ ] **Step 1: Write failing test** asserting `ImageEngine` has no active references to `TogetherFluxAdapter`, `OpenAIDalleAdapter`, or `RecraftVectorAdapter`, and never hits those domains during fallback.
- [ ] **Step 2: Run** `pytest tests/test_no_paid_generators.py -v` → Expected: FAIL.
- [ ] **Step 3: Refactor `ImageEngine` to local-first open-source routing only (`comfy` → `local_diffusers` → CPU `DiagramEngine` / strict error).**
- [ ] **Step 4: Re-run** `pytest tests/test_no_paid_generators.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `refactor(image): remove paid SaaS generator adapters from core engine path`.

---

### Task 2: Fix Kokoro Discovery Path & Enforce Pinned SHA-256 in `ToolchainBootstrapper`

**Files:**
- Modify: `src/opengen/engines/audio/kokoro_adapter.py:25-48`
- Modify: `src/opengen/hardware/bootstrap.py:21-92,195-247`
- Test: `tests/test_kokoro_paths.py`, `tests/test_bootstrap_sha256.py`

**Interfaces:**
- Produces: `KokoroOnnxAdapter.resolve_model_paths()` finds `data/models/kokoro/`; `TOOL_CATALOG[name]["sha256"]` holds verified upstream release digests + `license` / `commercial_safe` flags; `ToolchainBootstrapper.install_tool(..., require_sha256: bool = True)` fails closed and deletes `.part` files on mismatch.

- [ ] **Step 1: Write failing tests** for `data/models/kokoro/` discovery, `.part` cleanup on SHA-256 mismatch, and refusal of unpinned digests.
- [ ] **Step 2: Run** `pytest tests/test_kokoro_paths.py tests/test_bootstrap_sha256.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement path fix + fetch & pin real upstream SHA-256 digests (never guessed).**
- [ ] **Step 4: Re-run** `pytest tests/test_kokoro_paths.py tests/test_bootstrap_sha256.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `fix(security,audio): discover data/models/kokoro and enforce pinned SHA-256`.

---

### Task 3: Grounding Heuristic, Single CLI `doctor`, Canonical Studio Names & README/Extras

**Files:**
- Modify: `src/opengen/engines/image/engine.py:64-87`
- Modify: `src/opengen/cli/main.py:42-52,686-690,975-1005`
- Modify: `src/opengen/hardware/governor.py:1-10`, `src/opengen/mcp/server.py:1-8`
- Modify: `pyproject.toml:55-76`, `README.md`
- Test: `tests/test_phase0_hygiene.py`

- [ ] **Step 1: Write failing tests** asserting bare lowercase subject prompts (e.g. `"generate me a image of ayanokoji"`) trigger grounding while privacy words/common nouns do not; `app.registered_commands` contains exactly **one** `"doctor"` command; CLI help has zero duplicate `"Engine 6:"` labels.
- [ ] **Step 2: Run** `pytest tests/test_phase0_hygiene.py -v` → Expected: FAIL.
- [ ] **Step 3: Apply edits:** deduplicate `doctor` (add `--json`), replace duplicate numeric labels with canonical studio names, align `pyproject.toml` extras (`docs`, `media`, `vision`, `local-gpu`, `code`, `full`), update `README.md` (`ScultaAdapter`, `CodeEngine`, pure open-source local engines + BYO LLM brain).
- [ ] **Step 4: Re-run** `pytest tests/test_phase0_hygiene.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `chore: simplify CLI labels, dedupe doctor, fix grounding, align docs`.

---

## Phase 1 — Hardware-Neutral Setup & First-Report SLM Token Wins

### Task 4: Continuous Vendor-Neutral `ResourceBudget` Selector

**Files:**
- Create: `src/opengen/hardware/budget.py`
- Modify: `src/opengen/hardware/classifier.py`, `src/opengen/hardware/governor.py`
- Test: `tests/test_hardware_budget.py`

**Interfaces:**
- Produces: `ResourceBudget` + `compute_resource_budget(profile, free_disk_gb)` + `select_best_candidate(candidates, budget, *, modality, strength=None, allow_offload=True)`.
- Rules: Discrete GPU (`CUDA`/`ROCM`/`DIRECTML`): `min(total_vram_gb * 0.85, free_vram_gb)`; Unified (`MPS`): `min(total_ram_gb * 0.65, available_ram_gb * 0.85)`; `CPU_ONLY`: `available_ram_gb * 0.60`; battery factor `0.85`; `min_disk_gb <= free_disk_gb * 0.65`.

- [ ] **Step 1: Write parametrized failing tests** covering CPU-only (`8 GB`), `4 GB`, `8 GB` (e.g. RTX 4060), `12 GB`, `16 GB`, `24 GB`, `40–80 GB`, `MPS` (`16/32/64 GB`), `ROCm`, and `DirectML`.
- [ ] **Step 2: Run** `pytest tests/test_hardware_budget.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement `budget.py` and wire `classifier.py` / `governor.py` to remove hardcoded `7B`-on-`4GB` overflow.**
- [ ] **Step 4: Re-run** `pytest tests/test_hardware_budget.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(hardware): add continuous vendor-neutral ResourceBudget`.

---

### Task 5: Simple Cross-Platform `opengen init` Wizard

**Files:**
- Create: `src/opengen/hardware/setup_wizard.py`
- Modify: `src/opengen/cli/main.py` (register `opengen init`), `src/opengen/config.py` (load `opengen.profile.json`)
- Test: `tests/test_setup_wizard.py`

**Interfaces:**
- Produces: `build_setup_plan(*, mode="auto", commercial_safe_only=False, work_dir=None) -> SetupPlan`, `apply_setup_plan(plan, *, dry_run=True, work_dir=None) -> dict` (backs up `.env`, merges additively, writes `opengen.profile.json`).

- [ ] **Step 1: Write failing tests** proving `--dry-run` makes zero writes and `--apply` backs up existing `.env` without clobbering user keys.
- [ ] **Step 2: Run** `pytest tests/test_setup_wizard.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement wizard + CLI (`opengen init [--dry-run|--apply] [--mode local|hybrid|auto] [--commercial-safe-only] [--json]`).**
- [ ] **Step 4: Re-run** `pytest tests/test_setup_wizard.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(cli): add cross-platform hardware-adaptive opengen init wizard`.

---

### Task 6: First-Report SLM Token Wins (GBNF/JSON Schema, `/no_think`, Chain of Draft, `TOON` Inputs, L1 Motion DSL)

**Files:**
- Create: `src/opengen/providers/constrained.py` (Ollama/vLLM/llama.cpp native JSON Schema / `format` constraint + `Qwen3` `/no_think` toggle + Chain of Draft `<=5` words/step helper)
- Modify: `src/opengen/providers/manager.py` (pass native schema `format` when supported, prefix immutable system/brand/schema prompt for KV-cache reuse)
- Modify: `src/opengen/domain/dense_dsl.py` (add `encode_toon_table()` for **inputs only** + `parse_motion_l1_dsl()` → `SCENE_SCHEMA` L2 dict)
- Test: `tests/test_token_efficiency.py`

- [ ] **Step 1: Write failing tests** verifying: (a) constrained payload passes `format=response_model.model_json_schema()` for Ollama/OpenAI-compatible backends, (b) `/no_think` is attached for `qwen3` structured extraction, (c) `encode_toon_table()` shrinks uniform table inputs by `>=30%` chars vs indented JSON and round-trips losslessly, (d) `parse_motion_l1_dsl()` expands a 4-line DSL into valid L2 `scenes` with zero LLM tokens.
- [ ] **Step 2: Run** `pytest tests/test_token_efficiency.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement `constrained.py`, wire `manager.py`, and extend `dense_dsl.py`.**
- [ ] **Step 4: Re-run** `pytest tests/test_token_efficiency.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `perf(llm): add native schema decoding, /no_think, TOON inputs, and L1 Motion DSL`.

---

## Phase 2 — Unified Open-Source Catalog, Strict Honesty & MCP Pruning

### Task 7: Unified Open-Source `ProviderCatalog` & `entry_points` Plugin Loader

**Files:**
- Create: `src/opengen/providers/catalog.py`
- Test: `tests/test_provider_catalog.py`

- [ ] **Step 1: Write failing tests** proving `ProviderCatalog.filter()` excludes non-commercial weights under `commercial_safe_only=True`, excludes internet-dependent backends under `offline_only=True`, and loads external `entry_points(group="opengen.providers")` plugins.
- [ ] **Step 2: Run** `pytest tests/test_provider_catalog.py -v` → Expected: FAIL.
- [ ] **Step 3: Populate catalog strictly with free, open-source, local generation engines** (`SD1.5+LoRA`, `GGUF SDXL`, `Illustrious XL`, `NoobAI-XL`, `FLUX` open weights, `Kokoro-82M`, `Qwen3-TTS`, `F5-TTS` flagged non-commercial, `ACE-Step 1.5`, `Step Audio EditX`, `faster-whisper`, `Wan 2.2`, `LTX-2.5`, `Docling`, `PaddleOCR-VL`, `MinerU 2.5`, `TRELLIS.2`, `Hunyuan3D` flagged region-restricted, `Sculta`, `FreeCAD`, `Typst`, `vtracer`, `D2`, `Manim`, `Motion Canvas`) + BYO LLM brain entries.
- [ ] **Step 4: Re-run** `pytest tests/test_provider_catalog.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(providers): add pure open-source ProviderCatalog and plugin loader`.

---

### Task 8: `strict_no_placeholder`, `offline_only` & Offline Inline UI CSS

**Files:**
- Modify: `src/opengen/domain/errors.py` (add `MissingBackendError`)
- Modify: `src/opengen/config.py` (`PRIVACY_MODE`, `COMMERCIAL_SAFE_ONLY`, `STRICT_NO_PLACEHOLDER`)
- Modify: `src/opengen/engines/image/engine.py`, `audio/engine.py`, `audio/music_gen.py`, `audio/transcriber.py`, `motion/video_gen.py`, `ui/engine.py` (remove all 3 `cdn.tailwindcss.com` tags when offline/default-safe)
- Test: `tests/test_strict_no_placeholder.py`

- [ ] **Step 1: Write failing tests** proving `strict_no_placeholder=True` raises `MissingBackendError` instead of `220 Hz` sine wave, NumPy chord loop, Pillow geometric card, kinetic fallback, or empty transcript; `offline_only=True` blocks `edge-tts` & `pollinations.ai` and outputs **zero** `cdn.tailwindcss.com` occurrences across all `UIEngine` entrypoints (`lines 89, 168, 338`).
- [ ] **Step 2: Run** `pytest tests/test_strict_no_placeholder.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement `MissingBackendError`, policy guards, and bundled/inline minimal CSS in `UIEngine`.**
- [ ] **Step 4: Re-run** `pytest tests/test_strict_no_placeholder.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(policy): enforce strict_no_placeholder and offline_only UI/media guards`.

---

### Task 9: Rust MCP Tool-Profile Pruning (`crates/opengen-mcp`)

**Files:**
- Modify: `crates/opengen-mcp/src/main.rs`
- Test: `cargo test --manifest-path crates/opengen-mcp/Cargo.toml`

- [ ] **Step 1: Add failing Rust unit test** for `filter_tools_list(&resp, "minimal")` (`<=10` tools) vs `"full"` (all tools).
- [ ] **Step 2: Run** `cargo test --manifest-path crates/opengen-mcp/Cargo.toml` → Expected: FAIL.
- [ ] **Step 3: Implement `filter_tools_list()` driven by `OPENGEN_MCP_PROFILE` (`minimal|docs|media|code|full`).**
- [ ] **Step 4: Re-run** `cargo test --manifest-path crates/opengen-mcp/Cargo.toml` → Expected: PASS.
- [ ] **Step 5: Commit** `perf(mcp): add OPENGEN_MCP_PROFILE tool-list pruning in Rust proxy`.

---

## Phase 3 — Local Best-in-Class Open-Source Engines & `CodeEngine`

### Task 10: `CharacterProfileStore` + Open-Higgsfield ComfyUI Presets + Lazy Open-Source Adapters

**Files:**
- Create: `src/opengen/engines/image/character_store.py` (local Soul-ID parity)
- Create: `src/opengen/engines/image/comfy_presets.py` (open-Higgsfield cinema camera/LoRA/IP-Adapter/ControlNet workflow JSON builders scaled to `usable_mem_gb`)
- Create: `src/opengen/engines/audio/qwen3_tts_adapter.py` (Apache-2.0 cloning)
- Create: `src/opengen/engines/audio/acestep_adapter.py` (`<4 GB` VRAM full songs)
- Create: `src/opengen/engines/document/reference/mineru_adapter.py` (`MinerU 2.5` / `PaddleOCR-VL`)
- Create: `src/opengen/engines/model3d/neural_mesh_adapter.py` (`TRELLIS.2` MIT / license-flagged `Hunyuan3D`)
- Modify: `src/opengen/engines/image/providers/local_diffusers.py` (fix hardcoded `guidance=0.0` so non-turbo anime checkpoints use CFG `5.5–7.0`)
- Modify: `src/opengen/engines/motion/explainer_bridges.py` (default to MIT **`Motion Canvas` / `Manim`**, gate `Remotion` behind explicit `allow_remotion=True` commercial-license notice)
- Test: `tests/test_local_open_adapters.py`

- [ ] **Step 1: Write failing tests** for `CharacterProfileStore`, `comfy_presets.py` VRAM-scaled workflow generation, `LocalDiffusersAdapter` CFG rule, `Remotion` opt-in gate, and graceful `is_available() == False` + accurate `license`/`commercial_safe` flags on all 4 new lazy adapters.
- [ ] **Step 2: Run** `pytest tests/test_local_open_adapters.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement all modules (100% free/open-source, zero paid APIs).**
- [ ] **Step 4: Re-run** `pytest tests/test_local_open_adapters.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(engines): add Open-Higgsfield local presets, CFG fix, and open-weight adapters`.

---

### Task 11: Dedicated Sandboxed `CodeEngine` (11th Engine, `udiff` Patching)

**Files:**
- Create: `src/opengen/engines/code/{__init__,sandbox,verifier,patcher,engine}.py`
- Modify: `src/opengen/orchestrator/tools.py`, `src/opengen/orchestrator/dispatcher.py`, `src/opengen/mcp/server.py`, `src/opengen/creative/universal_harness.py`, `src/opengen/skillopt/optimizer.py`
- Modify: `src/opengen/engines/motion/explainer_bridges.py`, `src/opengen/engines/model3d/adapters.py`, `src/opengen/engines/spreadsheet/engine.py` (reuse `verify_syntax()`)
- Test: `tests/test_code_engine.py`

- [ ] **Step 1: Write failing tests** verifying: `allow_execution=False` raises `PermissionError`, timeout kills subprocess cleanly, path traversal outside `allowed_root` raises `ValueError`, `apply_unified_diff()` patches cleanly and rejects mismatched hunks, `verify_syntax()` catches Python `SyntaxError`.
- [ ] **Step 2: Run** `pytest tests/test_code_engine.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement `CodeEngine` and register `generate_code` across orchestrator, MCP, `UniversalQualityHarness`, and `SkillOptimizer` (reusing `graph/codebase_graph.py` for zero-token context pruning).**
- [ ] **Step 4: Re-run** `pytest tests/test_code_engine.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(code): add sandboxed CodeEngine with udiff patching as 11th studio`.

---

### Task 12: One-Command Simplicity Pass (`opengen generate` + Clear Error UX)

**Files:**
- Modify: `src/opengen/cli/main.py` (add unified `opengen generate "<prompt>" [--strict] [--offline] [--json]` routing cleanly through `PreSwitchRouter` → `EngineDispatcher` → `UniversalQualityHarness`)
- Test: `tests/test_simple_cli.py`

- [ ] **Step 1: Write failing test** verifying `opengen generate` dispatches document/diagram/spreadsheet/presentation intents offline cleanly and prints exact artifact paths + `provider_used` + `is_fallback`.
- [ ] **Step 2: Run** `pytest tests/test_simple_cli.py -v` → Expected: FAIL.
- [ ] **Step 3: Implement `opengen generate` wrapper with concise rich/JSON output.**
- [ ] **Step 4: Re-run** `pytest tests/test_simple_cli.py -v` → Expected: PASS.
- [ ] **Step 5: Commit** `feat(cli): add unified opengen generate entrypoint`.

---

## Phase 4 — 4-Level Scale Verification Pyramid & Open-Source Release

### Task 13: Conformance Suite + 4-Level Scale Fuzz / Matrix / Golden / Soak Harness

> **Honest Wall-Clock Math for "1B Prompts":** Running `1,000,000,000` real LLM + diffusion/video/audio generations sequentially on a single PC takes `10^9 × 1 s ≈ 31.7 years` (and even at `10 ms` each, `115.7 days`). Therefore, OpenGen proves scale reliability through **4 mathematically rigorous, reproducible tiers**:

| Level | Target Volume | What It Tests | Cost / Time |
|---|---|---|---|
| **L1 — Property-Based Fuzzing (`Hypothesis`)** | **`100,000`–`1,000,000+` generated prompts/inputs** | `PreSwitchRouter`, `Dense DSL`, `TOON`, `L1 Motion DSL`, `ResourceBudget`, `ProviderCatalog`, `path_guard`, `xml_guard`, `CodeEngine` `patcher`/traversal, `DiagramEngine` SVG, `UIEngine` offline HTML, `Handwriting` layout | CPU-only, **`0` tokens**, minutes |
| **L2 — Pairwise Combinatorial Matrix** | Every `engine × hardware_envelope × privacy_mode × commercial_safe × strict_mode` | Zero unhandled exceptions, zero paid-domain leaks, zero silent placeholders under strict mode | CPU-only, `<2 min` |
| **L3 — Real Golden Prompt Suite** | **`100–500` curated prompts across all 11 engines** | Real local LLM + real local compilers/models scored by schema validity, overflow/contrast, OCR legibility, `-14 LUFS`, attribute/CLIP match, and `pytest`/syntax | Local GPU/CPU, reproducible |
| **L4 — Resumable Soak Campaign Runner** | **`10,000+` checkpointed prompts** (`scripts/soak_runner.py`) | Memory leaks, disk/cache eviction, SQLite lock resilience, telemetry drift (`runs.jsonl`), resume after crash | Unattended background run |

**Files:**
- Create: `tests/test_provider_conformance.py`
- Create: `tests/test_fuzz_invariants.py` (`Hypothesis`, configurable `OPENGEN_FUZZ_EXAMPLES`, default `1000` in CI / `100000+` in stress mode)
- Create: `scripts/soak_runner.py` (checkpointed JSONL campaign runner)
- Test: `tests/test_soak_runner.py`

- [ ] **Step 1: Write conformance + Hypothesis invariant tests + soak runner smoke test (100 prompts).**
- [ ] **Step 2: Run** `pytest tests/test_provider_conformance.py tests/test_fuzz_invariants.py tests/test_soak_runner.py -v` → Expected: PASS.
- [ ] **Step 3: Document how to launch `OPENGEN_FUZZ_EXAMPLES=1000000` and resumable `scripts/soak_runner.py`.**
- [ ] **Step 4: Commit** `test(scale): add provider conformance, Hypothesis fuzz suite, and resumable soak runner`.

---

### Task 14: Cross-Platform Docker Profiles, Docs & Final Release Gate

**Files:**
- Create: `docs/HARDWARE_TIERS.md`, `docs/PLUGINS.md`
- Modify: `docker-compose.yml` (`cpu`, `cuda`, `rocm` profiles), `README.md`

- [ ] **Step 1: Write concise `docs/HARDWARE_TIERS.md` (CPU-only through `80+ GB`, `MPS`, `ROCm`, `DirectML`), `docs/PLUGINS.md` (20-line plugin guide), and Docker profiles.**
- [ ] **Step 2: Run final offline verification:**
  - `pytest -q`
  - `cargo test --manifest-path crates/opengen-mcp/Cargo.toml`
  - `opengen doctor --json`
  - `opengen init --dry-run`
  - Expected: exit `0`, zero paid generator references in core, clean diff.
- [ ] **Step 3: Commit** `docs(release): add hardware guide, plugin guide, and Docker profiles`.

---

## Unverified Items Pending Execution Approval

- Upstream SHA-256 digests for `TOOL_CATALOG` archives/weights (`typst`, `vtracer`, `d2`, `cursive_fonts`, `kokoro`, `minilm`) must be fetched from official release checksums during Task 2 — never invented.
- Baseline `pytest -q` pass count and `motion studio/` TypeScript internal dependencies (e.g. GSAP) were not executed/deep-audited during this pre-execution planning turn.
- No source code was modified in `F:\document generator\opengen` or `f:\reverse engineering\rea` — awaiting your review & go-ahead before touching any code or running tests.
