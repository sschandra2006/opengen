# Changelog

All notable changes to OpenGen are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **100% Open-Source Core & Security (`IMPLEMENTATION_PLAN.md`):** Retired paid generator adapters (`TogetherFluxAdapter`, `OpenAIDalleAdapter`, `RecraftVectorAdapter`) from default `ImageEngine` routing; pinned verified upstream SHA-256 digests + `license`/`commercial_safe` metadata in `TOOL_CATALOG` with fail-closed `require_sha256=True` downloads and `.part` cleanup; fixed `terrastruct/d2 v0.6.9` Windows archive URL (`.tar.gz`) and `data/models/kokoro/` auto-discovery.
- **Hardware-Neutral `ResourceBudget` & `opengen init`:** Added continuous memory/disk sizing (`src/opengen/hardware/budget.py`) across CPU, CUDA, ROCm, DirectML, and Apple Silicon MPS (preventing `7B`-on-`4 GB` overflow), plus cross-platform `opengen init [--dry-run|--apply]` writing `opengen.profile.json` and backing up `.env` additively.
- **SLM Token Efficiency Wins:** Added native JSON Schema decoding, `Qwen3` `/no_think`, Chain-of-Draft helpers (`src/opengen/providers/constrained.py`), KV-cache-friendly system prompt prefixing, `TOON` input table encoder/decoder, and L1 Motion Line-DSL (`src/opengen/domain/dense_dsl.py`).
- **Unified `ProviderCatalog`, Strict/Offline Guards & Rust MCP Pruning:** Added plugin-extensible open-source `ProviderCatalog` (`entry_points(group="opengen.providers")`), `MissingBackendError`, `OPENGEN_PRIVACY_MODE=offline_only` (replacing all 3 `cdn.tailwindcss.com` leaks with inline CSS), `OPENGEN_STRICT_NO_PLACEHOLDER=1`, and `OPENGEN_MCP_PROFILE` (`minimal|docs|media|code|full`) tool pruning in `crates/opengen-mcp`.
- **Sandboxed `CodeEngine`, Open-Weight Adapters & Unified CLI:** Added `CodeEngine` (11th/12th studio with `udiff` patching, AST/delimiter `verify_syntax`, opt-in sandboxed execution), `CharacterProfileStore`, Open-Higgsfield `comfy_presets.py`, anime CFG fix (`6.5`), MIT-default explainer bridges (`Remotion` opt-in), lazy `Qwen3TTSAdapter`/`ACEStepAdapter`/`MinerUAdapter`/`NeuralMeshAdapter`, `opengen generate`, `opengen doctor --json`, and canonical studio CLI labels.
- **Scale Verification, Docs & Docker:** Added `test_provider_conformance.py`, `test_fuzz_invariants.py`, resumable `scripts/soak_runner.py`, `docs/HARDWARE_TIERS.md`, `docs/PLUGINS.md`, and Docker `cpu`/`cuda`/`rocm` profiles.

## [1.1.0] - 2026-12-16

### Added
- **Lazy SDK & AI Discoverability (`opengen.client`, `opengen.mcp.server`, `llms.txt`):** Deferred heavy engine/registry imports for ~10x faster `OpenGenClient` cold import (`~0.56s`), unified lossless `Optional`/`List` MCP JSON schemas across all 11+ engines, cached Graphify `query()`, and added concise `llms.txt`.
- **Pre-Switch RAG + Laya Semantic Router (`opengen.orchestrator.pre_router`):** Added `ToolRAGIndex` (`OnnxSemanticRanker` Top-3 pruning in `<10ms`) and `DecisionSwitchRouter` (`LayaDecisionAdapter` + `>= 0.85` confidence direct dispatch bypassing Turn-1 LLM overhead).
- **Universal Anti-Bias Quality Harness & CSAT (`opengen.creative.universal_harness`, `opengen.skillopt`):** Added 4D evaluation (Functionality, Critic, Efficiency, CSAT), 1-turn auto-heal, fresh context isolation, `>= 25%` UCB1 exploration, `0.85` decay, cosine/`dHash` novelty gating, stratified `SkillOptimizer.step_stratified`, and `jobs.feedback` across SDK, REST (`POST /api/v1/jobs/{job_id}/feedback`), and CLI (`opengen jobs feedback`).
- **Cross-Engine & Human Audio Upgrades:** Added `SentenceRhythmChecker`, auto-embedded Document flow SVGs, Excel `=SUM`/`=AVERAGE` KPI summaries + conditional formatting + `BarChart` visuals, multi-primitive `.obj` synthesis in `Forma3DAdapter`, 5 offline Tailwind UI archetypes (`pricing`, `auth_form`, `editorial_article`, `landing_hero`, `dashboard`), `F5TTSAdapter` + phrase retake matching, syllable-weighted `LocalAudioTranscriber`, `120–180ms` breath-padded `OneTakeCutter`, and `-28 LUFS` room tone + beat-snapped SFX cues.
- **Social Video Creativity, Ports & NLE Stems:** Implemented distinct compositors in `UniversalVideoFactory` (`CODE_VELOCITY`, `METRIC_EXPLAINER`, `SPLIT_COMPARISON`, `DOCUMENTARY_BROLL`), ported `AnimeFramedCompositor` & `DMFunnelGenerator`, added `compile_remotion_scene`, PySceneDetect shot detection, `RetentionAuditor`, and `MotionClient.export_editable_bundle`.
- **CPU Perception, Rust Acceleration & Tooling (`opengen.hardware`, `crates/`):** Wired `RapidOCR` singleton, `faster-whisper` transcriber, `LocalVisionTagger`, `LocalComfyUIAdapter` inpaint/upscale, `ToolchainBootstrapper` (`opengen setup-tools`), optional PyO3 crate `crates/opengen-core`, stdio Rust launcher `crates/opengen-mcp`, and GitHub Actions CI/Release workflows.
- **Security & Portability Hardening:** Added `PathGuard.validate_path`, IPv6 SSRF guards, upload size/extension validation, SQLite WAL mode, opt-in `OPENGEN_ALLOW_PUBLIC_AI` privacy gating, ReportLab/Typst escaping, and `OPENGEN_WORK_DIR` / `.opengen` isolation.

## [1.0.0] - 2026-11-01
- Initial modular release with Document, Presentation, Image, Handwriting, Motion, Social, Audio, and UI engines.
