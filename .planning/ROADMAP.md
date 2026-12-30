# OpenGen Roadmap (GSD Phases)

## Phase 0: GSD Governance, Graphify AST, Ponytail & Critical Fixes [COMPLETE]
- [x] Establish Ponytail rules (`.agent/rules/ponytail.md`, `.gemini/rules/ponytail.md`, `AGENTS.md`)
- [x] Establish GSD `.planning/` system (`config.json`, `PROJECT.md`, `ROADMAP.md`, `STATE.md`)
- [x] Implement AST `CodebaseGraphBuilder` (`src/opengen/graph/codebase_graph.py`) + CLI commands
- [x] Decouple `src/opengen/domain/dense_dsl.py` from legacy `app/` (keep `app` shim)
- [x] Fix `EngineDispatcher` missing `Path`, 8-engine `ENGINE_TOOLS` parity, and `MotionSubprocessAdapter` `--ir` handoff

## Phase 1: Capability Matrix & Model-Agnostic Local-First Parity [COMPLETE]
- [x] `CapabilityMatrix` probing live Ollama tags, NVENC nullsrc test, local binaries & daemons
- [x] Complexity-tiered router (`TRIVIAL_LOCAL`, `STRUCTURED_COMPACT`, `COMPLEX_REASONING`) + `keep_alive="0s"`
- [x] Small-LLM parity kit (exemplar injection, native `format="json"`, compact schemas, adaptive timeouts)
- [x] Hardware-governed local-first image routing (`LocalDiffusersAdapter` + `ImageEngine`)

## Phase 2: Content-AI Humanization, Video/SFX Port & Chatterbox Voice [COMPLETE]
- [x] Port `SpringMotionEngine`, `SeamlessLoopSynthesizer`, `RetakeScrubber`, `ViralHookScorer`
- [x] Port `UniversalSoundEngine` (`src/opengen/engines/audio/sfx_engine/`) + procedural NumPy foley
- [x] Replace synthetic `#090d16` motion fallback with deterministic FFmpeg compositor + wire LLM `AdDirectorAgent`
- [x] Integrate **Chatterbox** TTS adapter gated by `CapabilityMatrix` + `AudioTimingDirector` markers

## Phase 3: Anti-Slop, Humanizer, Design Systems & Branded Diagrams [COMPLETE]
- [x] `HumanizerFilter` + `Unslop` rules integrated into `StyleRedliner` & `CreativeCriticGate`
- [x] OKLCH `Impeccable` + `TasteSkill` + `Hallmark` + `UIUXProMax` + `Ibelick` (`wrap_device_frame`) in `UIEngine`
- [x] Editorial `DiagramEngine` (`diagram-design` SVG at 0 diffusion cost) across SDK, REST API & MCP

## Phase 4: Small-Footprint Specialized Engines & Optional Backends [COMPLETE]
- [x] `ocria nano-1` lightweight CPU OCR adapter for Tier 0/1 (`OcriaExtractor`)
- [x] `unlimitedsvg` layered SVG hook in `RasterVectorizer`
- [x] `Forma3DAdapter` pipe-DSL zero-GPU 3D + optional `BlenderFreeMoCapBridge`
- [x] Parameterized `MotionCanvas` & `Manim` explainer bridges (`ExplainerBridges`)

## Phase 5: Closed-Loop SkillOpt Self-Evolving Benchmark [COMPLETE]
- [x] `SkillOpt` rollout-reflect-edit-validate optimizer + persistent ledger (`data/skillopt/ledger.json`)
- [x] `opengen skillopt status` CLI + verified test suite

## Phase 6: Standalone Module Portability & Lazy Imports [COMPLETE]
- [x] Safe `OPENGEN_WORK_DIR` / `cwd/.opengen` runtime path resolution in `config.py`
- [x] PEP 562 lazy exports + `1.1.0` version parity in `src/opengen/__init__.py`
- [x] Complete `pyproject.toml` dependencies/extras + `Dockerfile` updated to `opengen.api.app:app`

## Phase 7: Repo Hygiene, Bloat Isolation & Scrubbing [COMPLETE]
- [x] Scrubbed `opencode.json` tunnel URL, added `docs/kaggle-bridge.md`, updated `.env.example`
- [x] Untracked vendored `motion studio/` (`20,162` files) via `.gitignore` + `git rm -r --cached`
- [x] Expanded `tests/test_repo_hygiene.py` security & portability guardrails

## Phase 8: GitHub Templates, CI/CD & Community Docs [COMPLETE]
- [x] `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/*.yml`, `CODEOWNERS`, `dependabot.yml`
- [x] `.github/workflows/ci.yml` & `release.yml`
- [x] `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`

## Phase 9: README Overhaul & Runnable Examples [COMPLETE]
- [x] Rewrote `README.md` around 8-engine model-agnostic framework + `examples/01`–`03`

## Phase 10: Fallback Telemetry, DocumentPlanner, Kokoro ONNX & Multi-Step DAG [COMPLETE]
- [x] Added `is_fallback` & `fallback_reason` telemetry across all 7 Result models + `reportlab>=4.2.0` in `pyproject.toml`
- [x] Implemented LLM-backed `DocumentPlanner` with `HumanizerFilter` + deterministic offline outline fallback
- [x] Implemented `KokoroOnnxAdapter` local CPU TTS + `audio_prompt_path` voice-cloning plumbing
- [x] Added `$prev.*` multi-step DAG resolution + `generate_diagram` & `generate_3d` in orchestrator tools/dispatcher

## Phase 11: Real Visual Editing, Local ComfyUI, Handwriting & Footage Saliency [COMPLETE]
- [x] Ported `LocalComfyUIAdapter` (`OPENGEN_COMFY_URL`), replaced static SVG mock with `DiagramEngine.render_svg`
- [x] Added real pixel/mask `ImageEngine.edit_image` across SDK, REST (`/api/v1/images/edit`), and MCP `tool_edit_image`
- [x] Upgraded `GlyphVariantBank` to cursive `.ttf` discovery + added `WhiteboardStrokeAnimator.render_mp4`
- [x] Upgraded `FootageAuditor` with real OpenCV frame-diff shot cuts, motion energy, and face/edge saliency

## Phase 12: Dynamic UI Page Generation, Explainable Motion & Blender [COMPLETE]
- [x] Added `UIEngine.generate_page` with `ProviderManager`, `HumanizerFilter`, and 1-turn `CreativeCriticGate` auto-heal
- [x] Wired `MotionEngine.generate_explainer` (`Manim`/`MotionCanvas`) + headless `BlenderFreeMoCapBridge.render_turntable`

## Phase 13: Port Content-AI Social Studios & Neutralize Defaults [COMPLETE]
- [x] Ported `carousel.py`, `thumbnails.py` (`ThumbnailSelfImprovingHarness`), `meme_generator.py`, and `youtube.py`
- [x] Neutralized hardcoded `TweetReelConfig` defaults to `"OpenGen Creator"` / `"@opengen"` and exposed on `SocialClient`/REST

## Phase 14: Spreadsheets, T2V Video, Generative Music & Verification [COMPLETE]
- [x] Added `SpreadsheetEngine` (`.xlsx` via `openpyxl` + `.csv` fallback), `SpreadsheetsClient`, and `generate_spreadsheet`
- [x] Added capability-gated `GenerativeVideoAdapter` (T2V/I2V) and `GenerativeMusicAdapter` (MusicGen / NumPy synth)

## Phase 15: CPU Perception & Retrieval Small Models (`RapidOCR`, `faster-whisper`, ONNX Semantic Ranker) [COMPLETE]
- [x] Wired `RapidOCR` tier in `OcriaExtractor` for image inputs & low-text scanned PDFs
- [x] Added `LocalAudioTranscriber` (`faster-whisper` int8) wired to `MotionEngine.transcribe_and_match_memes`
- [x] Added `OnnxSemanticRanker` (`onnxruntime` + 3-gram fallback) & `SubgraphPruner.rank_entities`

## Phase 16: Local Vision Tagger & ComfyUI Multi-Workflow Sub-Pipelines [COMPLETE]
- [x] Added `LocalVisionTagger` (Ollama VLM + OpenCV heuristic fallback) & `FootageAuditor(..., tag_keyframes=True)`
- [x] Extended `LocalComfyUIAdapter` with Inpaint/Upscale graphs and wired into `ImageEngine.edit_image`

## Phase 17: Zero-Rewrite Rust CLI & ONNX Bootstrapper (`opengen setup-tools`) [COMPLETE]
- [x] Implemented `ToolchainBootstrapper` with SHA-256 verification and `opengen setup-tools` CLI command
- [x] Updated `CapabilityMatrix` binary resolution to include `~/.opengen/bin` & `DATA_DIR/bin`

## Phase 18: Optional `crates/opengen-core` Rust `PyO3` Acceleration Extension [COMPLETE]
- [x] Created `crates/opengen-core` (`aho-corasick`, `rayon`, `pyo3` + Cargo tests) and `src/opengen/native_bridge.py`
- [x] Wired optional `_native` fast paths into `HumanizerFilter` and `ShadercnPostProcessor` with zero-crash Python fallback

## Phase 19: Thin `crates/opengen-mcp` Rust Launcher & CI Wheels [COMPLETE]
- [x] Created `crates/opengen-mcp` Rust stdio gateway + lazy Python `python -m opengen.mcp.server` worker bridge
- [x] Added `.github/workflows/rust-wheels.yml` for cross-platform Cargo tests and `maturin` wheel builds

## Phase 20: Critical Security, API Validation, WAL & Docker Hardening [COMPLETE]
- [x] Added `PathGuard.validate_path`, IPv6 SSRF guard, upload extension/size checks, and `is_relative_to` download boundary
- [x] Fixed CORS/optional `OPENGEN_API_KEY` auth, removed duplicate `/images/relight`, added SQLite WAL, hardened `Dockerfile`

## Phase 21: Orchestrator Word Boundaries, Modern Pricing & Privacy Opt-In [COMPLETE]
- [x] Fixed substring `"ad" in prompt` collision (`\bad\b`), expanded `MODEL_REGISTRY`, wired `chat_with_tools` cost tracking
- [x] Gated Pollinations forwarding behind `OPENGEN_ALLOW_PUBLIC_AI=1`, isolated SVG prompts from optical expansion, and exposed edit fallback reasons

## Phase 22: Document/Typst Escaping, Multi-Sheet Fallback, 3D OBJ & UI Patterns [COMPLETE]
- [x] XML-escaped ReportLab inputs + proportional columns, Typst-escaped special chars, hardened `_hex_to_rgb`
- [x] Exported all sheets in CSV fallback, emitted `.obj` cube fallback offline, and added pattern-aware offline UI layouts

## Phase 23: Audio Kokoro Caching, Edge Voice Mapping, A4 Handwriting & Piped MP4 [COMPLETE]
- [x] Cached Kokoro ONNX sessions, mapped female voice in `edge-tts`, surfaced skipped voice-cloning telemetry, removed 0-byte audio creation
- [x] Deferred 18 SFX dir creations, added `letter`/`a4`/`a5` handwriting sizes, and piped raw RGB frames to FFmpeg for whiteboard MP4

## Phase 24: Social Publisher Honesty, Archive Extraction & CLI Parity [COMPLETE]
- [x] Added explicit `simulated: True` warnings & strict `allow_dry_run=False` guards in Postiz/Instagram publishers
- [x] Added archive extraction to `ToolchainBootstrapper`, exposed `audio`/`ui`/`spreadsheet` CLI commands, and calibrated YouTube quality defaults

## Phase 25: Performance Optimization, AI Discoverability & Graphify Cache [COMPLETE]
- [x] Made `OpenGenClient`, sub-clients (`SocialClient`/`GraphClient`), and `CostTracker` imports lazy (`5.28s` -> `~0.56s` import, `<10ms` init)
- [x] Cached `_rapidocr_instance`, unified lossless `Optional`/`List` MCP schemas (`MCP_TOOLS`), synced `SYSTEM_PROMPT`/`client.py` docstring, added `PlannedDocumentOutline`/`_GeneratedPage` exemplars
- [x] Minified `codebase_graph.json`, indexed `OpenGenClient` & entrypoints in `KNOWLEDGE_GRAPH.md`, cached `query()`, fixed `crates/opengen-mcp` `.nodes`, added root `llms.txt`

## Phase 26: Pre-Switch RAG + Laya Semantic Router [COMPLETE]
- [x] Built `ToolRAGIndex` (`OnnxSemanticRanker` Top-3 pruning) & `DecisionSwitchRouter`/`LayaDecisionAdapter` in `src/opengen/orchestrator/pre_router.py`
- [x] Wired `PreSwitchRouter` into `AIOrchestrator.chat()` to bypass Turn-1 LLM on high-confidence single intents and prune tool schemas otherwise

## Phase 27: Universal Anti-Bias Self-Improving Quality Harness & CSAT [COMPLETE]
- [x] Expanded `SkillOptimizer` to all 11 engines with `<=120`-word bounded edits & `step_stratified` held-out overfitting checks
- [x] Built `UniversalQualityHarness` (4D scoring, 1-turn auto-heal, fresh context isolation, `>=25%` UCB1 exploration, `0.85` decay, cross-run cosine/`dHash` novelty gate)
- [x] Exposed `client.jobs.feedback`, `POST /api/v1/jobs/{job_id}/feedback`, and `opengen jobs feedback` CLI command

## Phase 28: Cross-Engine & Human Audio Creativity [COMPLETE]
- [x] Added `SentenceRhythmChecker` in `humanizer.py` and auto-embedded `DiagramEngine` SVGs in `DocumentCreator`
- [x] Upgraded `SpreadsheetEngine` with dynamic KPI formulas (`=SUM`/`=AVERAGE`), conditional color formatting, and `BarChart` visuals
- [x] Upgraded `Forma3DAdapter` with multi-primitive OBJ meshes and `UIEngine` with 5 distinct responsive layout archetypes
- [x] Added `F5TTSAdapter` + retake matching, syllable-weighted `align_words_syllable`, `120-180ms` breath-padded `OneTakeCutter`, and `-28 LUFS` room tone + beat-snapped SFX in `SoundDesigner`

## Phase 29: Deep Social Video Creativity, Ports & NLE Stem Bundles [COMPLETE]
- [x] Built genuinely distinct visual compositors in `UniversalVideoFactory` (`CODE_VELOCITY`, `METRIC_EXPLAINER`, `SPLIT_COMPARISON`, `DOCUMENTARY_BROLL` + Ken Burns & J-cut lead-in)
- [x] Ported `AnimeFramedCompositor` and `DMFunnelGenerator` from `content-ai` and exposed on `SocialClient`
- [x] Added `compile_remotion_scene`, `FootageAuditor.detect_scenes_pyscenedetect`, `RetentionAuditor`, and `MotionClient.export_editable_bundle`

## Phase 30: Global Verification, Graphify Refresh & Packaging [COMPLETE]
- [x] Refreshed `.planning/graphs/codebase_graph.json` & `KNOWLEDGE_GRAPH.md`, updated `.planning/STATE.md` / `ROADMAP.md`, verified full `pytest` suite & `uv build --wheel`

## Phase 31–36: User Flow, AI Understanding & 8B Parity [COMPLETE]
- [x] Added OpenCode/IDE agent tool rules (`AGENTS.md`, `opencode.json`, `llms.txt`), expanded `sanitize_image_provider` (`nemotron`, `phi`, `gemma`), deduplicated CLI commands & added `--provider`/`--web-grounding`
- [x] Plumbed `enable_web_grounding` (auto entity detection on character portraits like `"ayanokoji"` + richer visual tag extraction) across Domain, Engine, SDK, REST, MCP, and Orchestrator
- [x] Fixed 8B bottlenecks: removed `"```"` from `MAX_STREAM_STOP_TOKENS`, added `90s` keep-alive for 7B+, fixed `parameter_tier="small"` across all 8B entries, enabled `structured_compact` local routing, and pruned unkeyed cloud fallbacks
- [x] Added inline spreadsheet/diagram/3D extraction to `PreSwitchRouter`, XML `<tool_call>` repair in `chat_with_tools`, 2-stage chunked `PresentationPlanner`, typed `_GeneratedPage` UI blueprints, and semantic LLM+ONNX fallback in `IntelligentMapper`
- [x] Auto-wired `UniversalQualityHarness` telemetry into `OpenGenClient` & surfaced Web UI provider, auto-grounding, fallback transparency, and 1–5★ CSAT buttons

## Phase 37: Full Optional Stack, Unified Binary Resolution & WhisperX/CUDA Parity [COMPLETE]
- [x] Wired `ToolchainBootstrapper.resolve_binary(...)` across `TypstCompiler`, `RasterVectorizer` (vtracer CLI fallback), `Forma3DAdapter`, `BlenderFreeMoCapBridge`, `ExplainerBridges` (`manim`, `remotion`), and `CapabilityMatrix._probe_nvenc`
- [x] Added optional `WhisperX` phoneme-aligned word timing + `faster-whisper` native `seg.words` tier to `LocalAudioTranscriber` (with `align_words_syllable` fallback)
- [x] Surfaced `remotion`, `whisperx`, `f5_tts`, and `vtracer_py` capability flags in `CapabilityMatrix.snapshot()` and verified full local `cu126` CUDA + bootstrapped tools + optional extras

## Phase 38–42: Cross-Engine Parity, CLIP Prompt Budget, F5-TTS Cloning & CLI Doctor [COMPLETE]
- [x] Moved `should_auto_ground_image` before `OpticalPromptDirector.expand_prompt`, added `compact=True` 77-token mode for local SD-Turbo (`num_steps=3` + `seed`), and retained auto-grounding on named-entity prompts
- [x] Wired `F5TTSAdapter` into `AudioEngine.generate_speech` for real CUDA zero-shot voice cloning and upgraded `GenerativeMusicAdapter` multi-layer chord/bass synth
- [x] Fixed `UIEngine.generate_page` to dispatch sections into true multi-archetype renderers and upgraded `DiagramEngine` to multi-row flowchart & layered vertical topologies
- [x] Added `enable_web_grounding` to `DocumentPlanner`/`PresentationPlanner`, prioritized LibreOffice `soffice` before Word COM in `DocumentRenderer`, added `SpreadsheetEngine.plan_and_create`, `GenerativeVideoAdapter` ComfyUI video queueing, `DATA_DIR/fonts` handwriting lookup, and `opengen doctor` CLI

## Phase 43–47: Universal Model Readiness, Keyless Entity RAG, Cross-Tier Convergence & Unified Setup [COMPLETE]
- [x] **Phase 43:** Built zero-hardcode `DynamicModelCatalog` (`Ollama /api/tags` + `/api/show`, `/v1/models`, `parse_parameter_billions`), explicit 3-layer routing (`ARCHITECTURE_LAYER` = `auto|local|hybrid|frontier`), dynamic `_score_ollama_tag` ranking, and `ProviderManager` remote-endpoint guard fix
- [x] **Phase 44:** Added keyless anti-403 `WikipediaRestProvider` & `AniListJikanProvider`, unified `UniversalContextEnricher` (`SQLiteGraphStore` + `LiveWebRetriever`), and wired universal grounding + graph nodes across Document, Presentation, Spreadsheet, Diagram, UI, and Image pipelines
- [x] **Phase 45:** Implemented `TieredSchemaProjector` with `FlatDocumentSlot`, `FlatUISlot`, and `FlatWorkbookSlot` canonical hydrators + matching `EXEMPLARS` so `<=8B`, `14B+`, and frontier models converge on typed contracts
- [x] **Phase 46:** Added `d2` binary + `cursive_fonts` asset pack to `ToolchainBootstrapper`, optional `D2` compilation in `DiagramEngine`, anime/upscaler checkpoint selection in `LocalComfyUIAdapter`, dynamic `sanitize_image_provider`, and unified `opengen setup` CLI command
- [x] **Phase 47:** Added `tests/test_phase43_47_universal_readiness.py`, verified full offline `pytest -q`, refreshed Graphify cache, rebuilt wheel, and verified GitHub Actions CI green

## Phase 48: 100% Open-Source Implementation Plan (`IMPLEMENTATION_PLAN.md`) [COMPLETE]
- [x] Retired paid generator adapters (`TogetherFluxAdapter`, `OpenAIDalleAdapter`, `RecraftVectorAdapter`) from core `ImageEngine` routing
- [x] Added `data/models/kokoro/` discovery, fixed `d2` v0.6.9 `.tar.gz` asset URL, pinned verified upstream SHA-256 digests + `license`/`commercial_safe` + `require_sha256=True` fail-closed downloads
- [x] Deduplicated CLI `doctor` (+ `--json`), fixed bare lowercase entity grounding, replaced duplicate `"Engine 6:"` labels with canonical studio names, aligned `pyproject.toml` extras & `.env.example`
- [x] Added continuous vendor-neutral `ResourceBudget` (`hardware/budget.py`), `opengen init` wizard (`hardware/setup_wizard.py`), and fixed `4 GB` GPU `7B` recommendation overflow
- [x] Added `providers/constrained.py` (native JSON schema, Qwen3 `/no_think`, Chain of Draft), `TOON` table encoder/decoder, and L1 Motion Line-DSL
- [x] Added pure open-source `ProviderCatalog` + `entry_points` plugin loader (`providers/catalog.py`)
- [x] Added `MissingBackendError`, `privacy_mode="offline_only"`, `strict_no_placeholder`, and inline CSS replacing all 3 `cdn.tailwindcss.com` tags in `UIEngine`
- [x] Added `OPENGEN_MCP_PROFILE` tool-list pruning (`minimal|docs|media|code|full`) in `crates/opengen-mcp/src/main.rs`
- [x] Added `CharacterProfileStore`, Open-Higgsfield `comfy_presets.py`, `LocalDiffusersAdapter` anime CFG fix, MIT-default `ExplainerBridges` (`Remotion` opt-in), and lazy adapters (`Qwen3TTSAdapter`, `ACEStepAdapter`, `MinerUAdapter`, `NeuralMeshAdapter`)
- [x] Added sandboxed `CodeEngine` (11th studio, `udiff` patching, AST/delimiter `verify_syntax`, opt-in subprocess timeout) + unified `opengen generate` CLI
- [x] Added `test_provider_conformance.py`, `test_fuzz_invariants.py`, resumable `scripts/soak_runner.py`, `docs/HARDWARE_TIERS.md`, `docs/PLUGINS.md`, and Docker `cpu`/`cuda`/`rocm` profiles

## Phases 53–56: `v6` Travel Reel Promotion (Geo Honesty, Beat-Sync, Blender Builder & CLI) [COMPLETE]
- [x] **Phase 53:** Added key-safe `src/opengen/engines/image/google_3dtiles.py` (ECEF->ENU, OBB distance, GLB copyright + photogrammetry detection), removed dead `CARTO_DARK_URL` + added optional `smooth_sigma` in `geo_terrain.py`, and added `tagged_height_ratio` / `recommended_scale_z` in `osm_context.py`
- [x] **Phase 54:** Added `src/opengen/engines/motion/beat_sync.py` (NumPy onset/BPM detector + multi-act EQ loop builder at `-14 LUFS`) and upgraded `UniversalVideoFactory.build_map_recap_ffmpeg_cmd` with exact `-frames:v`, `fade_out_sec`, and `+faststart`
- [x] **Phase 55:** Fixed missing `forward_axis="Y", up_axis="Z"` in `blender_scenes.py`, added `frame_range` resume + `build_qa_grid_sheet`, and created parameterized `src/opengen/engines/motion/blender_travel_reel.py` (animated roads/rails, `BLENDED` Domain Expansion dome, `90°` Reel #1 tunnel + `View Z` fade, `map_circle_logo` finale, auto-attribution)
- [x] **Phase 56:** Replaced hardcoded 2026 trips & dead flags in `opengen motion travel-reel` with `--trips-json`, `--music`, `--render`, `--frame-range`, `--logo`, `--signature`, and `--export-fcpxml`; added `tests/test_phase53`–`test_phase55`
