# OpenGen Project Blueprint (GSD Spec)

## System Identity & Core Purpose
OpenGen is a modular, model-agnostic, hardware-adaptive AI multi-modal generation framework spanning 8 engines (`document`, `presentation`, `image`, `handwriting`, `motion`, `social`, `audio`, `ui`) plus local-first orchestration, creative quality gates, and self-evolving prompt optimization.

## Core Architectural Invariants
1. **Model-Agnostic Parity:** Small-parameter LLMs (1.5B–8B) and frontier LLMs produce equal visual/structural quality because deterministic compilers own 100% of layout, pixels, timing, and physics.
2. **Capability-Aware Local-First Routing:** Probe live device capabilities (`CapabilityMatrix`: Ollama tags, NVENC, VRAM/RAM, local binaries) and execute small/deterministic tasks locally at 0 cloud credits.
3. **Zero-Hallucination & Anti-Slop Quality:** All generated artifacts pass deterministic grounding, `HumanizerFilter` / `Unslop`, `CreativeCriticGate`, and `QualityGauntlet` (G0–G6).
4. **Broadcast & Mobile Standards:** 9:16 safe-zones (`1080x1920`), EBU R128 (`-14 LUFS`, `-1.5 dBTP`), isolated per-job output paths.
5. **Ponytail Simplicity:** Minimum diff, `<= 60` lines/function target, reuse-first over speculative wrappers.
