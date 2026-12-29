"""
OpenGen Configuration Module.
Provides centralized settings management for directories, providers, queues, and security.
"""
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Set, Tuple
from pydantic_settings import BaseSettings, SettingsConfigDict

def _resolve_work_root() -> Path:
    """Uses OPENGEN_WORK_DIR, repo root (if editable), or cwd/.opengen (when pip-installed)."""
    env_dir = os.environ.get("OPENGEN_WORK_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    repo_candidate = Path(__file__).resolve().parent.parent.parent
    if (repo_candidate / "pyproject.toml").exists():
        return repo_candidate
    return (Path.cwd() / ".opengen").resolve()


PROJECT_ROOT = _resolve_work_root()


def resolve_default_model() -> str:
    """
    Intelligently auto-resolves the default LLM model based on available environment credentials,
    ensuring OpenGen never assumes a single vendor and works out-of-the-box with any configured provider.
    Priority:
      1. OPENGEN_MODEL (explicit override)
      2. ANTHROPIC_API_KEY -> anthropic/claude-3-5-haiku-20241022
      3. OPENAI_API_KEY -> openai/gpt-4o-mini
      4. DEEPSEEK_API_KEY -> deepseek/deepseek-chat
      5. GEMINI_API_KEY / GOOGLE_API_KEY -> gemini/gemini-2.5-flash
      6. OPENROUTER_API_KEY -> openrouter/auto
      7. OPENGEN_DEFAULT_PRIMARY_MODEL (explicit primary model)
      8. OPENGEN_BASE_URL (remote GPU proxy model) -> os.environ.get("OPENGEN_REMOTE_MODEL", "openai/opengen-uncensored")
      9. Default local fallback -> os.environ.get("OPENGEN_DEFAULT_LOCAL_MODEL", "ollama/huihui_ai/qwen2.5-abliterated:7b")
    """
    if os.environ.get("OPENGEN_MODEL"):
        return os.environ["OPENGEN_MODEL"]
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic/claude-3-5-haiku-20241022"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai/gpt-4o-mini"
    if os.environ.get("DEEPSEEK_API_KEY"):
        return "deepseek/deepseek-chat"
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini/gemini-2.5-flash"
    if os.environ.get("OPENROUTER_API_KEY"):
        return "openrouter/auto"
    if os.environ.get("OPENGEN_DEFAULT_PRIMARY_MODEL") and not os.environ.get("OPENGEN_DEFAULT_PRIMARY_MODEL").startswith("gemini"):
        return os.environ["OPENGEN_DEFAULT_PRIMARY_MODEL"]
    if os.environ.get("OPENGEN_BASE_URL"):
        return os.environ.get("OPENGEN_REMOTE_MODEL", "openai/opengen-uncensored")
    return os.environ.get("OPENGEN_DEFAULT_LOCAL_MODEL", "ollama/huihui_ai/qwen2.5-abliterated:7b")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OPENGEN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="allow"
    )

    # Base Filesystem Paths
    BASE_DIR: Path = PROJECT_ROOT
    DATA_DIR: Path = PROJECT_ROOT / "data"
    CACHE_DIR: Path = PROJECT_ROOT / "cache"
    UPLOAD_DIR: Path = PROJECT_ROOT / "data" / "uploads"
    BRANDS_DIR: Path = PROJECT_ROOT / "data" / "brands"
    OUTPUT_DIR: Path = PROJECT_ROOT / "output"
    TEMPLATES_DIR: Path = PROJECT_ROOT / "templates"
    SFX_DIR: Path = PROJECT_ROOT / "data" / "sfx"
    CONTENT_DIR: Path = PROJECT_ROOT / "content"
    MUSIC_DIR: Path = PROJECT_ROOT / "music"
    STAGED_REELS_DIR: Path = PROJECT_ROOT / "output" / "staged_reels"
    DB_PATH: Path = PROJECT_ROOT / "cache" / "metadata.db"
    JOBS_DB_PATH: Path = PROJECT_ROOT / "cache" / "jobs.db"

    # Social Publishing Integrations
    POSTIZ_API_URL: Optional[str] = os.environ.get("POSTIZ_API_URL")
    POSTIZ_API_KEY: Optional[str] = os.environ.get("POSTIZ_API_KEY")

    # Queue Settings
    QUEUE_BACKEND: str = "sqlite"  # "sqlite" or "redis"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security & File Limits
    MAX_FILE_SIZE_BYTES: int = 50 * 1024 * 1024  # 50MB
    MAX_UNCOMPRESSED_BYTES: int = 100 * 1024 * 1024  # 100MB
    MAX_EXPANSION_RATIO: float = 10.0
    ALLOWED_EXTENSIONS: Set[str] = {".docx", ".pdf", ".jpg", ".jpeg", ".png", ".txt", ".pptx", ".svg"}

    # AI Provider Defaults (Dynamically resolved across all frontier, open-weight & local models)
    REMOTE_BASE_URL: Optional[str] = os.environ.get("OPENGEN_BASE_URL")
    REMOTE_API_TOKEN: Optional[str] = os.environ.get("OPENGEN_API_TOKEN")
    DEFAULT_LLM_MODEL: str = resolve_default_model()
    DEFAULT_PRIMARY_MODEL: str = resolve_default_model()
    DEFAULT_FAST_MODEL: str = os.environ.get("OPENGEN_DEFAULT_FAST_MODEL") or ("openai/opengen-uncensored" if os.environ.get("OPENGEN_BASE_URL") else "openai/gpt-4o-mini")
    DEFAULT_LOCAL_MODEL: str = os.environ.get("OPENGEN_DEFAULT_LOCAL_MODEL") or ("openai/opengen-uncensored" if os.environ.get("OPENGEN_BASE_URL") else "ollama/huihui_ai/qwen2.5-abliterated:7b")
    OLLAMA_BASE_URL: str = os.environ.get("OPENGEN_OLLAMA_BASE_URL") or os.environ.get("OPENGEN_BASE_URL") or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")

    # Token Reduction & Optimization Configurations (UTRA)
    ENABLE_DENSE_DSL: bool = True
    SURGICAL_REFLECTION_ENABLED: bool = True
    MAX_STREAM_STOP_TOKENS: list = ["<|im_end|>", "<|endoftext|>"]

    # Architecture Layer & Pre-Generation Grounding Policies
    ARCHITECTURE_LAYER: str = os.environ.get("OPENGEN_LAYER", "auto")  # auto | local | hybrid | frontier
    WEB_GROUNDING_MODE: str = os.environ.get("OPENGEN_WEB_GROUNDING", "auto")  # auto | always | off
    PRIVACY_MODE: str = os.environ.get("OPENGEN_PRIVACY_MODE", "local_default")  # offline_only | local_default | online_allowed
    COMMERCIAL_SAFE_ONLY: bool = os.environ.get("OPENGEN_COMMERCIAL_SAFE_ONLY", "0") == "1"
    STRICT_NO_PLACEHOLDER: bool = os.environ.get("OPENGEN_STRICT_NO_PLACEHOLDER", "0") == "1"

    # API Keys (read from environment)
    GEMINI_API_KEY: Optional[str] = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    OPENAI_API_KEY: Optional[str] = os.environ.get("OPENAI_API_KEY")
    ANTHROPIC_API_KEY: Optional[str] = os.environ.get("ANTHROPIC_API_KEY")
    DEEPSEEK_API_KEY: Optional[str] = os.environ.get("DEEPSEEK_API_KEY")
    OPENROUTER_API_KEY: Optional[str] = os.environ.get("OPENROUTER_API_KEY")
    TOGETHER_API_KEY: Optional[str] = os.environ.get("TOGETHER_API_KEY") or os.environ.get("TOGETHERAI_API_KEY")
    RECRAFT_API_KEY: Optional[str] = os.environ.get("RECRAFT_API_KEY")
    VLLM_BASE_URL: str = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
    LOCAL_LLM_BASE_URL: str = os.environ.get("LOCAL_LLM_BASE_URL", "http://localhost:1234/v1")

    # Processing Limits
    MAX_VALIDATION_ATTEMPTS: int = 3
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.70

    # Adaptive Hardware Governor Settings
    ENABLE_HARDWARE_ADAPTATION: bool = True
    HARDWARE_TIER: Optional[str] = os.environ.get("OPENGEN_HARDWARE_TIER")
    MAX_RAM_THRESHOLD_PCT: float = 88.0

    def ensure_directories(self):
        """Idempotently creates necessary working directories."""
        for path in [self.DATA_DIR, self.CACHE_DIR, self.UPLOAD_DIR, self.OUTPUT_DIR, self.SFX_DIR, self.CONTENT_DIR, self.MUSIC_DIR, self.STAGED_REELS_DIR]:
            path.mkdir(parents=True, exist_ok=True)

    def allocate_run_dir(self, engine: str, job_id: Optional[str] = None) -> Tuple[str, Path]:
        """
        Allocates an isolated per-generation directory under output/<engine>/<timestamp>_<job_id>/
        so consecutive or concurrent runs never overwrite or collide with each other.
        """
        jid = job_id or f"job_{uuid.uuid4().hex[:10]}"
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")[:20]
        run_dir = self.OUTPUT_DIR / engine / f"{ts}_{jid}"
        run_dir.mkdir(parents=True, exist_ok=True)
        return jid, run_dir


def _load_workspace_profile(work_dir: Optional[Path] = None) -> dict:
    import json
    prof_path = (Path(work_dir) if work_dir else PROJECT_ROOT) / "opengen.profile.json"
    if not prof_path.exists():
        return {}
    try:
        data = json.loads(prof_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def is_offline_only() -> bool:
    return os.environ.get("OPENGEN_PRIVACY_MODE", settings.PRIVACY_MODE).strip().lower() == "offline_only"


def is_strict_no_placeholder() -> bool:
    env_val = os.environ.get("OPENGEN_STRICT_NO_PLACEHOLDER")
    if env_val is not None:
        return env_val.strip().lower() in {"1", "true", "yes"}
    return bool(settings.STRICT_NO_PLACEHOLDER)


def is_commercial_safe_only() -> bool:
    env_val = os.environ.get("OPENGEN_COMMERCIAL_SAFE_ONLY")
    if env_val is not None:
        return env_val.strip().lower() in {"1", "true", "yes"}
    return bool(settings.COMMERCIAL_SAFE_ONLY)


settings = Settings()
