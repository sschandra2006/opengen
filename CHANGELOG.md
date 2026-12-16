# Changelog

All notable changes to OpenGen are documented in this file following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
