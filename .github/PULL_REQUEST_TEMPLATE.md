## Summary
<!-- Briefly describe what this PR changes and why. -->

## Related Issue
Closes #

## Change Type
- [ ] Bug fix
- [ ] New engine / adapter / provider
- [ ] Model-agnostic routing / small-LLM parity improvement
- [ ] Anti-slop / Humanizer / Quality Gauntlet rule
- [ ] Documentation / CI / packaging

## Models & Hardware Tested
- **LLM(s) Tested:** (e.g., `ollama/qwen3:4b`, `gemini/gemini-2.5-flash`, offline mock)
- **Hardware Tier:** (`tier_0_potato` / `tier_1_budget` / `tier_2_pro` / `tier_3_studio`)

## Ponytail & GSD Checklist
- [ ] Followed the 7-step Ponytail ladder (reuse & stdlib first; functions `<= 60` lines)
- [ ] No hardcoded API keys, `.env` secrets, tunnel URLs, or local absolute paths
- [ ] Ran `opengen graph code-build` and `opengen graph ponytail-audit` if adding modules
- [ ] `pytest` passes locally (`tests/test_repo_hygiene.py` + affected suites)
