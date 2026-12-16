# OpenGen Architecture Overview

OpenGen separates **intent planning** (optional LLM) from **deterministic compilation** (local CPU/OS runtimes and native format builders).

---

## Core Layers

```text
User Prompt / SDK / REST / MCP
        |
        v
PreSwitchRouter (src/opengen/orchestrator/pre_router.py)
  ├─ ToolRAGIndex (Top-3 schema pruning via OnnxSemanticRanker)
  └─ LayaDecisionAdapter / Confidence Gate (>= 0.85 -> direct dispatch)
        |
        v
ProviderManager + TaskComplexityRouter (src/opengen/providers/)
  ├─ trivial_local -> Ollama local tags (keep_alive="0s")
  └─ complex       -> Compact Exemplars + Graphify pruned context
        |
        v
11+ Deterministic Engine Studios (src/opengen/engines/)
  └─ document | presentation | image | handwriting | motion |
     social   | audio        | ui    | spreadsheet | 3d    | diagram
        |
        v
UniversalQualityHarness + CreativeCriticGate (src/opengen/creative/)
  ├─ 4D Score: Functionality + Critic/Anti-Slop + Efficiency + Decayed CSAT
  ├─ 1-Turn Auto-Heal + RetentionAuditor
  └─ Anti-Bias Guards: Isolation, UCB1 >= 25% explore, 0.85 decay, cosine/dHash novelty
```

---

## Directory Map

- `src/opengen/client.py`: Lazy `OpenGenClient` exposing 15 namespaces (`documents`, `presentations`, `images`, `handwriting`, `motion`, `social`, `audio`, `ui`, `spreadsheets`, `brand_kits`, `critic`, `hardware`, `graph`, `search`, `jobs`).
- `src/opengen/orchestrator/`: `AIOrchestrator`, `PreSwitchRouter`, `EngineDispatcher`, and `$prev.*` multi-step DAG resolution.
- `src/opengen/hardware/`: `CapabilityMatrix` live hardware/binary probe and `ToolchainBootstrapper` (`opengen setup-tools`).
- `src/opengen/skillopt/`: `SkillOptimizer` with bounded mutations (`<= 120` words) and `step_stratified` held-out validation.
- `src/opengen/security/`: `PathGuard`, network SSRF guard, and XXE-safe XML helpers.
- `crates/`: Optional `opengen-core` (PyO3 acceleration) and `opengen-mcp` (Rust stdio launcher).
- `tests/`: 61 offline-runnable unit and integration test suites (`pytest -q`).
