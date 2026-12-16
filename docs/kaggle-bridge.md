# Hybrid Remote GPU / Kaggle Bridge Guide

OpenGen runs its orchestration, deterministic compilers, and quality gates locally while optionally offloading LLM or diffusion inference to a remote OpenAI-compatible GPU server (e.g., Kaggle, Colab, vLLM, or self-hosted Ollama).

## 1. Configure Local Environment
Set the remote proxy URL and bearer token in your `.env` (never commit `.env`):

```bash
OPENGEN_BASE_URL=https://your-gpu-proxy.example.com
OPENGEN_API_TOKEN=your-bearer-token
OPENGEN_REMOTE_MODEL=openai/opengen-uncensored
```

## 2. Verify Connectivity
```bash
opengen config check
opengen hardware profile
```

## 3. Local-First Priority
Even with remote endpoints configured, `TaskComplexityRouter` routes small deterministic tasks (`trivial_local`) to verified local Ollama models (`keep_alive="0s"`) when available, reserving remote GPU or cloud APIs for complex reasoning.
