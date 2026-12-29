# OpenGen Hardware Tiers & ResourceBudget Guide

OpenGen uses **continuous, vendor-neutral hardware sizing** (`src/opengen/hardware/budget.py`) rather than GPU marketing-name allowlists.

| Envelope | Accelerator | Safe Budget Formula | Typical Local LLM | Local Media Stack |
| :--- | :--- | :--- | :--- | :--- |
| **CPU-Only (`8 GB` RAM)** | `cpu` | `available_ram * 0.60` | `ollama/qwen2.5:1.5b` | Typst, D2, DiagramEngine SVG, Kokoro-82M, vtracer, faster-whisper `tiny`/`base` |
| **Budget Discrete (`4 GB` VRAM)** | `cuda` / `rocm` / `directml` | `min(total_vram * 0.85, free_vram)` | `ollama/qwen3:4b` | SD 1.5 + LoRA (`512x768`), ACE-Step 1.5 (`<4 GB`), Kokoro-82M |
| **Mainstream (`8 GB` VRAM)** | `cuda` / `rocm` / `directml` | `min(total_vram * 0.85, free_vram)` | `ollama/qwen3:8b` | GGUF SDXL / Anime (`832x1216`), Qwen3-TTS, ACE-Step 1.5, LTX-2.5 |
| **Pro (`12–16 GB` VRAM)** | `cuda` / `rocm` | `min(total_vram * 0.85, free_vram)` | `ollama/qwen3:14b` | Full SDXL + LoRA + Upscaler, Wan 2.2, TRELLIS.2 |
| **Studio (`24–80+ GB` VRAM)** | `cuda` / `rocm` | `min(total_vram * 0.85, free_vram)` | `ollama/qwen3:32b` | Full local multi-modal workflows without offload |
| **Apple Silicon (`16–64+ GB`)** | `mps` (unified) | `min(total_ram * 0.65, available_ram * 0.85)` | `ollama/qwen3:8b`–`32b` | MLX/MPS LLM + Diffusers + Typst + Kokoro-82M |

On battery power, OpenGen applies an additional `0.85x` thermal/battery safety factor. Disk budget caps downloads at `free_disk_gb * 0.65`.

## Quick Diagnostics
```bash
opengen doctor --json
opengen init --dry-run
```
