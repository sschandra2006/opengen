# OpenGen

**Modular, open-source, model-agnostic multi-modal AI generation framework.**  
Designed so **small local models (1.5B–8B)** and **frontier cloud LLMs** produce publication-grade outputs with minimal tokens, local-first CPU execution, and anti-slop quality gates.

[![OpenGen CI](https://github.com/sschandra2006/opengen/actions/workflows/ci.yml/badge.svg)](https://github.com/sschandra2006/opengen/actions/workflows/ci.yml)
[![Rust Wheels & MCP](https://github.com/sschandra2006/opengen/actions/workflows/rust-wheels.yml/badge.svg)](https://github.com/sschandra2006/opengen/actions/workflows/rust-wheels.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

[**Quick Start**](#quick-start) | [**12 Studios**](#studios--capabilities) | [**Hardware Tiers**](docs/HARDWARE_TIERS.md) | [**Plugins**](docs/PLUGINS.md) | [**Architecture**](docs/ARCHITECTURE.md) | [**CLI & MCP**](#cli-rest-api--mcp-server) | [**Contributing**](CONTRIBUTING.md)

---

## Why OpenGen?

1. **Zero-Pixel Semantic IR:** LLMs generate clean structured intents; deterministic compilers (`python-docx`, `python-pptx`, Typst, `openpyxl`, Pillow, FFmpeg, Manim, Remotion) handle layout, grids, physics, audio mastering, and video compositing.
2. **Pre-Switch RAG + Laya Routing:** `PreSwitchRouter` prunes tool schemas with `ToolRAGIndex` (`<10ms`) and dispatches high-confidence single-engine intents directly before paying Turn-1 LLM tokens, while `TaskComplexityRouter` routes small structured steps to local Ollama (`keep_alive="0s"`).
3. **Capability-Aware Hardware Parity:** `CapabilityMatrix` probes local RAM/VRAM, Ollama tags, FFmpeg NVENC, Rust binaries (`typst`, `vtracer`), `RapidOCR`, `faster-whisper`, and `forma` / `blender` / `manim` before choosing an execution backend.
4. **Anti-Slop & Anti-Bias Self-Improvement:** `HumanizerFilter` (+ `SentenceRhythmChecker`), `CreativeCriticGate`, `RetentionAuditor`, and `UniversalQualityHarness` (4D scoring, 1-turn auto-heal, UCB1 `>=25%` exploration, `0.85` decay, cross-run cosine/`dHash` novelty checks, and stratified `SkillOptimizer`) keep generations consistent without bias toward prior runs.

---

## Studios & Capabilities

| Studio | Outputs | Compilers & Local Intelligence |
| :--- | :--- | :--- |
| **Documents** | `.docx`, `.pdf` | `python-docx`, `docxtpl`, Typst Swiss Editorial, auto-embedded flow SVGs, `PyMuPDF` + singleton `RapidOCR`, XML/Typst escaping |
| **Presentations** | `.pptx`, `.html`, `.md` | 12-column Bento grid compiler, native editable charts & shapes, Marp/Slidev decks |
| **Images & Diagrams** | `.png`, `.svg` | 100% open-source local ComfyUI / Diffusers / opt-in Public AI, cinema camera/LoRA presets, `CharacterProfileStore`, `DiagramEngine` + `D2` |
| **3D & CAD** | `.obj`, `.glb`, `.svg` | `Sculta`/FreeCAD/`Forma3DAdapter`, `Model3DEngine`, lazy `TRELLIS.2` (MIT) & license-flagged `Hunyuan3D` |
| **Code (Sandboxed)** | `.py`, `.ts`, `.json` | `CodeEngine` (`udiff` patching, AST/delimiter syntax verification, opt-in sandboxed subprocesses) |
| **Handwriting** | `.pdf`, `.mp4` | Biomechanical pen physics, cursive glyph bank (`letter` / `a4` / `a5`), piped `WhiteboardStrokeAnimator` |
| **Motion & NLE** | `.mp4`, `.edl`, `.fcpxml` | 5-phase ad director, `SpringMotionEngine`, breath-padded `OneTakeCutter`, Remotion TSX + Manim/MotionCanvas, PySceneDetect, isolated NLE stem bundles |
| **Social Studio** | `9:16` `.mp4`, `.png`, `.pdf` | `CODE_VELOCITY`, `METRIC_EXPLAINER`, `SPLIT_COMPARISON`, `DOCUMENTARY_BROLL`, `AnimeFramedCompositor`, `DMFunnelGenerator`, Carousels, `RetentionAuditor` |
| **Audio & Voice** | `.mp3`, `.wav` | `KokoroOnnxAdapter` (cached ONNX), `F5TTSAdapter` + phrase retake matching, syllable-weighted `LocalAudioTranscriber`, `-28 LUFS` room tone, `-14 LUFS` EBU R128 mastering |
| **UI & Artifacts** | `.html`, JSX | 5 offline Tailwind/OKLCH layout archetypes (`pricing`, `auth_form`, `editorial_article`, `landing_hero`, `dashboard`) + `CreativeCriticGate` auto-heal |
| **Spreadsheets** | `.xlsx`, `.csv` | Styled multi-sheet workbooks with `=SUM`/`=AVERAGE` KPI rows, conditional formatting, `BarChart`, and multi-file CSV fallback |
| **Rust Extensions** | Native PyO3 & CLI | Optional `crates/opengen-core` fast text/HTML filters and `crates/opengen-mcp` stdio launcher |

---

## Quick Start

### Install
```bash
pip install -e ".[dev,spreadsheets,vision]"
# Or minimal package install:
pip install opengen
# Optional extras:
# pip install "opengen[vision,audio,spreadsheets,web]"
# pip install "opengen[local-gpu]"
```

### Python SDK
```python
from opengen import OpenGenClient, CapabilityMatrix

print(CapabilityMatrix.snapshot()["binaries"])

client = OpenGenClient()
deck = client.presentations.create(topic="Edge AI Architecture", slide_count=5)
svg = client.images.diagram(
    nodes=[
        {"id": "n1", "label": "PreSwitchRouter", "connect_to": ["n2"]},
        {"id": "n2", "label": "Local Compiler"},
    ],
    design_world="obsidian_fintech",
)
sheet = client.spreadsheets.create(
    title="Q4 Telemetry",
    sheets=[{"name": "Metrics", "headers": ["Quarter", "Users"], "rows": [["Q1", 1200], ["Q2", 2900]]}],
)

# Submit CSAT feedback into the anti-bias quality harness
client.jobs.feedback(deck.job_id, rating=5.0, accepted=True, notes="Clean Bento layout")
print(deck.pptx_path, svg, sheet["file_path"])
```

### CLI, REST API & MCP Server
```bash
opengen init --dry-run
opengen doctor --json
opengen generate "create a diagram of API gateway architecture" --offline --json
opengen hardware profile
opengen graph code-query OpenGenClient
opengen setup-tools --dry-run
opengen jobs feedback <job_id> --rating 5 --accepted
opengen serve --port 8000
opengen mcp
```

---

## Try OpenGen & Contribute (PRs Welcome!)

We welcome testers, bug reports, model compatibility benchmarks, and pull requests:
- **Test Locally:** Run `pytest -q` (`287` automated tests run offline with zero paid API keys required).
- **Report Issues or Compatibility:** Use our [Issue Templates](.github/ISSUE_TEMPLATE/) (including model compatibility reports for local Ollama / LM Studio setups).
- **Open a Pull Request:** Follow [CONTRIBUTING.md](CONTRIBUTING.md) and fill out [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md).
- **Community & Docs:** See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [examples/](examples/), [docs/kaggle-bridge.md](docs/kaggle-bridge.md), and [reports/README.md](reports/README.md).

---

## License
Apache License 2.0 — see [LICENSE](LICENSE).
