"""
Repository Hygiene, Portability & Security Guardrails Test Suite.
Verifies weight/bloat guardrails, zero leaked tunnels/paths, and pip-install portability.
"""
import re
from pathlib import Path
import opengen
from opengen.config import _resolve_work_root

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_gitignore_contains_critical_weight_and_bloat_patterns():
    content = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pat in ("*.gguf", "*.safetensors", "*.bin", "*.pt", "*.ckpt", "*.onnx", "motion studio/"):
        assert pat in content


def test_models_adapters_directory_configured():
    adapters_dir = PROJECT_ROOT / "models" / "adapters"
    assert adapters_dir.exists()
    assert (adapters_dir / ".gitkeep").exists()
    assert (adapters_dir / "README.md").exists()


def test_reports_directory_structure():
    reports_dir = PROJECT_ROOT / "reports"
    assert reports_dir.exists()
    assert (reports_dir / "README.md").exists()


def test_no_generated_catalog_or_raw_files_in_root():
    root_files = {f.name for f in PROJECT_ROOT.glob("*") if f.is_file()}
    for banned in ("Mani_Mahalaxmi_Traders_Catalog_MRP.pdf", "extracted_catalog.txt", "extracted_raw.txt"):
        assert banned not in root_files


def test_no_leaked_tunnels_or_local_paths_in_src_and_configs():
    bad_patterns = re.compile(r"trycloudflare\.com|ngrok\.io|F:\\\\|C:\\\\Users", re.IGNORECASE)
    targets = list((PROJECT_ROOT / "src" / "opengen").rglob("*.py")) + [
        PROJECT_ROOT / "opencode.json",
        PROJECT_ROOT / ".env.example",
    ]
    for path in targets:
        if path.exists():
            txt = path.read_text(encoding="utf-8", errors="ignore")
            assert not bad_patterns.search(txt), f"Leaked local path/tunnel in {path}"


def test_version_parity_and_install_work_dir(monkeypatch, tmp_path):
    toml_txt = (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{opengen.__version__}"' in toml_txt
    monkeypatch.setenv("OPENGEN_WORK_DIR", str(tmp_path / "custom_work"))
    assert _resolve_work_root() == (tmp_path / "custom_work").resolve()
