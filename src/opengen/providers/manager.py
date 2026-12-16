"""
Universal Multi-Provider Manager using LiteLLM.
Standardizes structured JSON schema output across Google Gemini, OpenAI, Claude,
DeepSeek, OpenRouter, and local/uncensored Ollama/vLLM models.
Includes De-Chatter extraction, 1-turn reflection self-healing, and automatic fallback chains.
"""
import json
import logging
import os
import re
from typing import Type, TypeVar, Optional, Tuple, List, Dict, Any
from pydantic import BaseModel, ValidationError
import json_repair
from opengen.config import settings
from opengen.domain.errors import ProviderError
from opengen.domain.provider import TokenCostReport
from opengen.providers.registry import MODEL_REGISTRY
from opengen.providers.exemplars import build_compact_schema_json, get_exemplar_for_model
from opengen.providers.router import (
    classify_task_complexity,
    infer_parameter_tier,
    is_local_model,
    resolve_execution_model,
)
from opengen.hardware.governor import hardware_governor
from opengen.hardware.memory_guard import MemoryGuard

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

NEGATIVE_AESTHETIC_INVARIANT = (
    "\n[ZERO-CHATTER DIRECTIVE & NEGATIVE AESTHETIC INVARIANT]\n"
    "1. STRICT INVARIANT: You MUST return ONLY valid JSON matching the schema.\n"
    "2. DO NOT include any conversational preamble, apologies, explanations, or postscripts.\n"
    "3. DO NOT include markdown code blocks (no ``` or ```json).\n"
    "4. DO NOT include emojis (such as 🚀, 🔥, 💡, 🥛, 📈).\n"
    "5. Terminate generation immediately after the final character of JSON.\n"
)


def extract_json_payload(text: str) -> str:
    """Extracts the outermost JSON object or array, stripping markdown fences and conversational banter."""
    if not text or not text.strip():
        return "{}"
    
    cleaned = text.strip()
    
    # Strip markdown codeblock if present
    if "```" in cleaned:
        code_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
        if code_match:
            cleaned = code_match.group(1).strip()

    # Find outermost JSON boundaries
    start_brace = cleaned.find("{")
    start_bracket = cleaned.find("[")
    
    start = -1
    if start_brace != -1 and start_bracket != -1:
        start = min(start_brace, start_bracket)
    elif start_brace != -1:
        start = start_brace
    elif start_bracket != -1:
        start = start_bracket

    if start != -1:
        end_brace = cleaned.rfind("}")
        end_bracket = cleaned.rfind("]")
        end = max(end_brace, end_bracket)
        if end > start:
            return cleaned[start:end + 1]

    return cleaned


class ProviderManager:
    """Central gateway for all LLM inference operations across frontier, open-weight, and uncensored models."""

    def __init__(
        self,
        default_model: Optional[str] = None,
        api_key: Optional[str] = None,
        cost_tracker: Optional[Any] = None,
    ):
        self._explicit_default_model = default_model
        self.api_key = api_key
        self.cost_tracker = cost_tracker

    @property
    def default_model(self) -> str:
        return self._explicit_default_model or settings.DEFAULT_PRIMARY_MODEL or settings.DEFAULT_LLM_MODEL

    def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: str = "You are a professional generation assistant. Respond strictly with valid JSON conforming to the schema.",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        fallbacks: Optional[List[str]] = None,
        temperature: float = 0.1,
        max_output_tokens: Optional[int] = None,
        task_complexity: str = "auto",
        prefer_local_for_small: bool = True,
    ) -> Tuple[T, TokenCostReport]:
        """
        Executes structured generation using LiteLLM with complexity-tiered local-first routing,
        small-model exemplar scaffolding, 1-turn reflection self-healing, and fallback cascade.
        """
        base_model = model or self.default_model
        complexity = classify_task_complexity(prompt, response_model, explicit=task_complexity)
        target_model = (
            resolve_execution_model(base_model, complexity)
            if (model is None and prefer_local_for_small)
            else base_model
        )
        effective_key = api_key or self.api_key
        raw_fallbacks = fallbacks or [settings.DEFAULT_FAST_MODEL, settings.DEFAULT_LOCAL_MODEL]
        filtered_fallbacks = [
            f for f in raw_fallbacks
            if f != target_model and self._is_fallback_configured(f, effective_key)
        ]
        models_to_try = [target_model] + filtered_fallbacks

        last_error = None
        for m in models_to_try:
            try:
                result_obj, cost_report = self._call_model(
                    model=m,
                    prompt=prompt,
                    system_prompt=system_prompt,
                    response_model=response_model,
                    api_key=effective_key,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens
                )
                if self.cost_tracker is not None:
                    self.cost_tracker.add_report(cost_report)
                return result_obj, cost_report
            except Exception as e:
                logger.warning(f"Provider model '{m}' call failed: {e}. Trying fallback...")
                last_error = e

        raise ProviderError(f"All configured provider models failed. Last error: {last_error}")

    @staticmethod
    def _is_remote_endpoint_target(model_name: str) -> bool:
        """
        Determines if a model request should be dispatched to the remote GPU proxy.
        Fully model-agnostic: supports 'remote/<model>', local aliases, and unauthenticated openai/ routes.
        """
        if not settings.REMOTE_BASE_URL:
            return False

    @staticmethod
    def _is_fallback_configured(model_name: str, api_key: Optional[str] = None) -> bool:
        """Skips unauthenticated cloud fallback targets in offline/local-first runs."""
        if is_local_model(model_name) or ProviderManager._is_remote_endpoint_target(model_name):
            return True
        if api_key:
            return True
        m = model_name.lower()
        key_map = {
            "openai/": settings.OPENAI_API_KEY,
            "anthropic/": settings.ANTHROPIC_API_KEY,
            "gemini/": settings.GEMINI_API_KEY,
            "deepseek/": settings.DEEPSEEK_API_KEY,
            "openrouter/": settings.OPENROUTER_API_KEY,
            "together": settings.TOGETHER_API_KEY,
        }
        for prefix, key_val in key_map.items():
            if prefix in m:
                return bool(key_val)
        return True
        if model_name.startswith("remote/"):
            return True
        if "opengen" in model_name or "qwen" in model_name:
            return True
        if model_name.startswith("openai/") and not settings.OPENAI_API_KEY:
            return True
        if model_name in [settings.DEFAULT_PRIMARY_MODEL, settings.DEFAULT_LLM_MODEL] and not (
            settings.ANTHROPIC_API_KEY or settings.OPENAI_API_KEY or settings.GEMINI_API_KEY or settings.DEEPSEEK_API_KEY
        ):
            return True
        return False

    @staticmethod
    def _is_fallback_configured(model_name: str, api_key: Optional[str] = None) -> bool:
        """Skips unauthenticated cloud fallback targets in offline/local-first runs."""
        if is_local_model(model_name) or ProviderManager._is_remote_endpoint_target(model_name):
            return True
        if api_key:
            return True
        m = model_name.lower()
        key_map = {
            "openai/": settings.OPENAI_API_KEY,
            "anthropic/": settings.ANTHROPIC_API_KEY,
            "gemini/": settings.GEMINI_API_KEY,
            "deepseek/": settings.DEEPSEEK_API_KEY,
            "openrouter/": settings.OPENROUTER_API_KEY,
            "together": settings.TOGETHER_API_KEY,
        }
        for prefix, key_val in key_map.items():
            if prefix in m:
                return bool(key_val)
        return True

    def _call_model(
        self,
        model: str,
        prompt: str,
        system_prompt: str,
        response_model: Type[T],
        api_key: Optional[str],
        temperature: float,
        max_output_tokens: Optional[int] = None
    ) -> Tuple[T, TokenCostReport]:
        import litellm
        litellm.drop_params = True

        tier = infer_parameter_tier(model)
        local_mode = is_local_model(model)
        schema_json = build_compact_schema_json(response_model, compact=True)
        exemplar = get_exemplar_for_model(response_model) if tier in {"tiny", "small"} else None
        exemplar_block = f"\nExample Output:\n{exemplar}" if exemplar else ""
        full_system = f"{system_prompt}\nSchema:{schema_json}{exemplar_block}{NEGATIVE_AESTHETIC_INVARIANT}"

        kwargs: Dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": full_system},
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "timeout": 45 if local_mode else 15,
            "num_retries": 0,
            "stop": getattr(settings, "MAX_STREAM_STOP_TOKENS", ["<|im_end|>", "<|endoftext|>"])
        }
        if local_mode and "ollama" in model:
            kwargs["format"] = "json"
            kwargs["keep_alive"] = os.environ.get("OPENGEN_OLLAMA_KEEP_ALIVE") or ("0s" if tier == "tiny" else "90s")
        elif any(p in model for p in ("openai/", "deepseek/", "openrouter/")):
            kwargs["response_format"] = {"type": "json_object"}

        # Apply adaptive hardware token budgeting
        if settings.ENABLE_HARDWARE_ADAPTATION:
            _, safe_max = hardware_governor.get_token_budget(requested_max_tokens=max_output_tokens)
            kwargs["max_tokens"] = safe_max
        elif max_output_tokens:
            kwargs["max_tokens"] = max_output_tokens

        # Resolve API keys & base URLs across providers (Vendor-Agnostic)
        if api_key:
            kwargs["api_key"] = api_key
        elif self._is_remote_endpoint_target(model):
            kwargs["api_base"] = f"{settings.REMOTE_BASE_URL.rstrip('/')}/v1" if not settings.REMOTE_BASE_URL.endswith("/v1") else settings.REMOTE_BASE_URL
            kwargs["api_key"] = settings.REMOTE_API_TOKEN or "dummy-token"
            if model.startswith("remote/"):
                kwargs["model"] = f"openai/{model[7:]}"
        elif "gemini" in model and settings.GEMINI_API_KEY:
            kwargs["api_key"] = settings.GEMINI_API_KEY
        elif "openai" in model:
            if settings.OPENAI_API_KEY:
                kwargs["api_key"] = settings.OPENAI_API_KEY
        elif "anthropic" in model and settings.ANTHROPIC_API_KEY:
            kwargs["api_key"] = settings.ANTHROPIC_API_KEY
        elif "deepseek" in model and settings.DEEPSEEK_API_KEY:
            kwargs["api_key"] = settings.DEEPSEEK_API_KEY
        elif "openrouter" in model and settings.OPENROUTER_API_KEY:
            kwargs["api_key"] = settings.OPENROUTER_API_KEY
        elif "together" in model and settings.TOGETHER_API_KEY:
            kwargs["api_key"] = settings.TOGETHER_API_KEY
        elif "ollama" in model:
            kwargs["api_base"] = settings.OLLAMA_BASE_URL
            if settings.REMOTE_API_TOKEN:
                kwargs["extra_headers"] = {"Authorization": f"Bearer {settings.REMOTE_API_TOKEN}"}
        elif "vllm" in model:
            kwargs["api_base"] = settings.VLLM_BASE_URL
        elif "local" in model:
            kwargs["api_base"] = settings.LOCAL_LLM_BASE_URL

        # Request completion protected by MemoryGuard
        with hardware_governor.guard(operation_name=f"llm_{model}"):
            response = litellm.completion(**kwargs)
        raw_text = response.choices[0].message.content or "{}"

        # Clean extraction
        clean_json_str = extract_json_payload(raw_text)

        # Parse JSON
        try:
            parsed_dict = json.loads(clean_json_str)
        except Exception:
            parsed_dict = json_repair.loads(clean_json_str)

        # Validate with 1-turn reflection self-healing if needed
        try:
            validated_model = response_model.model_validate(parsed_dict)
        except ValidationError as val_err:
            logger.info(f"Model '{model}' produced schema validation error: {val_err}. Triggering 1-turn reflection self-healing...")
            repair_kwargs = dict(kwargs)
            repair_kwargs["messages"] = list(kwargs["messages"]) + [
                {"role": "assistant", "content": clean_json_str},
                {
                    "role": "user",
                    "content": (
                        f"Your previous JSON output failed schema validation:\n{val_err}\n"
                        f"Correct the fields according to the schema and return ONLY the valid JSON."
                    )
                }
            ]
            repair_resp = litellm.completion(**repair_kwargs)
            repair_text = repair_resp.choices[0].message.content or "{}"
            repaired_json = extract_json_payload(repair_text)
            try:
                repaired_dict = json.loads(repaired_json)
            except Exception:
                repaired_dict = json_repair.loads(repaired_json)
            validated_model = response_model.model_validate(repaired_dict)

        # Telemetry
        usage = getattr(response, "usage", None)
        in_tokens = getattr(usage, "prompt_tokens", len(prompt.split()) * 2) if usage else 0
        out_tokens = getattr(usage, "completion_tokens", len(raw_text.split()) * 2) if usage else 0

        cap = MODEL_REGISTRY.get(model)
        rate_in = 0.0 if is_local_model(model) else (cap.input_cost_per_m if cap else 0.30)
        rate_out = 0.0 if is_local_model(model) else (cap.output_cost_per_m if cap else 2.50)
        cost_usd = round(((in_tokens / 1_000_000.0) * rate_in) + ((out_tokens / 1_000_000.0) * rate_out), 6)

        return validated_model, TokenCostReport(
            model_used=model,
            provider_used=cap.provider_name if cap else ("local" if is_local_model(model) else "cloud"),
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            cost_usd=cost_usd,
            local_operations_count=1 if is_local_model(model) else 0,
        )

    def chat_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: float = 0.1,
        timeout: int = 60
    ) -> Any:
        """
        Executes a multi-turn chat completion with optional tool definitions.
        Supports OpenAI tool-calling protocol for remote Kaggle Qwen 2.5 and local models.
        """
        import litellm
        litellm.drop_params = True
        litellm.num_retries = 0

        target_model = model or self.default_model
        eff_timeout = max(45, timeout) if is_local_model(target_model) else timeout

        kwargs: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "timeout": eff_timeout,
            "num_retries": 0,
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        # Resolve credentials (Vendor-Agnostic)
        if self._is_remote_endpoint_target(target_model):
            kwargs["api_base"] = f"{settings.REMOTE_BASE_URL.rstrip('/')}/v1" if not settings.REMOTE_BASE_URL.endswith("/v1") else settings.REMOTE_BASE_URL
            kwargs["api_key"] = settings.REMOTE_API_TOKEN or "dummy-token"
            if target_model.startswith("remote/"):
                kwargs["model"] = f"openai/{target_model[7:]}"
        elif "openai" in target_model:
            if settings.OPENAI_API_KEY:
                kwargs["api_key"] = settings.OPENAI_API_KEY
        elif "gemini" in target_model and settings.GEMINI_API_KEY:
            kwargs["api_key"] = settings.GEMINI_API_KEY
        elif "anthropic" in target_model and settings.ANTHROPIC_API_KEY:
            kwargs["api_key"] = settings.ANTHROPIC_API_KEY
        elif "ollama" in target_model:
            kwargs["api_base"] = settings.OLLAMA_BASE_URL
            if settings.REMOTE_API_TOKEN:
                kwargs["extra_headers"] = {"Authorization": f"Bearer {settings.REMOTE_API_TOKEN}"}

        with hardware_governor.guard(operation_name=f"chat_{target_model}"):
            response = litellm.completion(**kwargs)

        if self.cost_tracker is not None:
            usage = getattr(response, "usage", None)
            in_toks = getattr(usage, "prompt_tokens", 0) or 0
            out_toks = getattr(usage, "completion_tokens", 0) or 0
            self.cost_tracker.record_usage(target_model, int(in_toks), int(out_toks))

        msg = response.choices[0].message
        if tools and not getattr(msg, "tool_calls", None):
            allowed = {t["function"]["name"] for t in tools if isinstance(t, dict) and "function" in t}
            repaired_calls = self._extract_fallback_tool_calls(getattr(msg, "content", "") or "", allowed)
            if repaired_calls:
                try:
                    msg.tool_calls = repaired_calls
                except Exception:
                    pass
        return msg

    @staticmethod
    def _extract_fallback_tool_calls(content: str, allowed_tools: set) -> List[Any]:
        """Parses XML <tool_call> or raw JSON tool calls when small LLMs omit native tool_calls."""
        from types import SimpleNamespace
        if not content or not allowed_tools:
            return []
        candidates = re.findall(r"<tool_call>\s*([\s\S]*?)\s*</tool_call>", content, re.I)
        if not candidates:
            extracted = extract_json_payload(content)
            if extracted.startswith("{"):
                candidates = [extracted]
        calls: List[Any] = []
        for idx, raw in enumerate(candidates):
            try:
                obj = json.loads(raw)
            except Exception:
                try:
                    obj = json_repair.loads(raw)
                except Exception:
                    continue
            if not isinstance(obj, dict):
                continue
            name = str(obj.get("name") or obj.get("tool") or obj.get("function", {}).get("name", ""))
            if name not in allowed_tools:
                continue
            args = obj.get("arguments") or obj.get("params") or obj.get("function", {}).get("arguments") or {}
            args_str = args if isinstance(args, str) else json.dumps(args)
            calls.append(
                SimpleNamespace(
                    id=f"call_repair_{idx}",
                    type="function",
                    function=SimpleNamespace(name=name, arguments=args_str),
                )
            )
        return calls


provider_manager = ProviderManager()
