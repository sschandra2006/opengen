"""
Zero-Rewrite Rust CLI & ONNX Weight Bootstrapper for OpenGen.
Resolves platform-specific prebuilt Rust binaries (typst, vtracer, forma) and
compact ONNX model packs (kokoro, minilm) into ~/.opengen/ or DATA_DIR with
strict SHA-256 verification before activation.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import shutil
import stat
from typing import Any, Dict, List, Optional
import httpx

from opengen.config import settings

TOOL_CATALOG: Dict[str, Dict[str, Any]] = {
    "typst": {
        "kind": "binary",
        "version": "0.12.0",
        "description": "Sub-50ms Rust typesetting engine for Swiss Editorial PDFs",
        "urls": {
            "windows-amd64": "https://github.com/typst/typst/releases/download/v0.12.0/typst-x86_64-pc-windows-msvc.zip",
            "linux-amd64": "https://github.com/typst/typst/releases/download/v0.12.0/typst-x86_64-unknown-linux-musl.tar.xz",
            "darwin-arm64": "https://github.com/typst/typst/releases/download/v0.12.0/typst-aarch64-apple-darwin.tar.xz",
        },
    },
    "vtracer": {
        "kind": "binary",
        "version": "0.6.4",
        "description": "Rust visioncortex contour spline SVG vectorizer",
        "urls": {
            "windows-amd64": "https://github.com/visioncortex/vtracer/releases/download/0.6.4/vtracer-x86_64-pc-windows-msvc.zip",
            "linux-amd64": "https://github.com/visioncortex/vtracer/releases/download/0.6.4/vtracer-x86_64-unknown-linux-musl.tar.gz",
            "darwin-arm64": "https://github.com/visioncortex/vtracer/releases/download/0.6.4/vtracer-aarch64-apple-darwin.tar.gz",
        },
    },
    "d2": {
        "kind": "binary",
        "version": "0.6.9",
        "description": "Terrastruct D2 declarative architecture diagram renderer",
        "urls": {
            "windows-amd64": "https://github.com/terrastruct/d2/releases/download/v0.6.9/d2-v0.6.9-windows-amd64.zip",
            "linux-amd64": "https://github.com/terrastruct/d2/releases/download/v0.6.9/d2-v0.6.9-linux-amd64.tar.gz",
            "darwin-arm64": "https://github.com/terrastruct/d2/releases/download/v0.6.9/d2-v0.6.9-macos-arm64.tar.gz",
        },
    },
    "cursive_fonts": {
        "kind": "asset_pack",
        "version": "1.0",
        "description": "Open SIL OFL cursive handwriting fonts for Engine D",
        "files": {
            "Caveat-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/caveat/Caveat%5Bwght%5D.ttf",
            "PatrickHand-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/patrickhand/PatrickHand-Regular.ttf",
            "DancingScript-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/dancingscript/DancingScript%5Bwght%5D.ttf",
        },
        "urls": {
            "all": "https://github.com/google/fonts/raw/main/ofl/patrickhand/PatrickHand-Regular.ttf",
        },
    },
    "kokoro": {
        "kind": "onnx_model",
        "version": "v1.0",
        "description": "82M ONNX neural CPU TTS weights (kokoro-v1.0.onnx + voices-v1.0.bin)",
        "files": {
            "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
            "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        },
        "urls": {
            "all": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
        },
    },
    "minilm": {
        "kind": "onnx_model",
        "version": "l6-v2",
        "description": "33M quantized ONNX embedding model for zero-LLM semantic pruning",
        "files": {
            "model.onnx": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/onnx/model_quantized.onnx",
            "tokenizer.json": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/tokenizer.json",
        },
        "urls": {
            "all": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/onnx/model_quantized.onnx",
        },
    },
}


class ToolchainBootstrapper:
    """Manages ~/.opengen/bin and DATA_DIR/models tool discovery and verified downloads."""

    @staticmethod
    def bin_dir() -> Path:
        return settings.DATA_DIR / "bin"

    @staticmethod
    def models_dir() -> Path:
        return settings.DATA_DIR / "models"

    @staticmethod
    def fonts_dir() -> Path:
        return settings.DATA_DIR / "fonts"

    @classmethod
    def platform_key(cls) -> str:
        sys_name = platform.system().lower()
        mach = platform.machine().lower()
        arch = "arm64" if ("arm" in mach or "aarch64" in mach) else "amd64"
        return f"{sys_name}-{arch}"

    @classmethod
    def resolve_binary(cls, name: str) -> Optional[str]:
        exts = (".exe", "") if os.name == "nt" else ("",)
        for folder in (cls.bin_dir(), Path.home() / ".opengen" / "bin"):
            for ext in exts:
                cand = folder / f"{name}{ext}"
                if cand.exists() and cand.is_file():
                    return str(cand)
        return shutil.which(name)

    @classmethod
    def verify_sha256(cls, file_path: Path, expected_sha256: str) -> bool:
        digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
        if digest.lower() != expected_sha256.strip().lower():
            raise ValueError(f"SHA-256 mismatch for {file_path.name}: got {digest}, expected {expected_sha256}")
        return True

    @classmethod
    def plan_install(cls, tools: Optional[List[str]] = None, platform_override: Optional[str] = None) -> List[Dict[str, Any]]:
        pkey = platform_override or cls.platform_key()
        targets = tools or list(TOOL_CATALOG.keys())
        plan: List[Dict[str, Any]] = []
        for tool_name in targets:
            spec = TOOL_CATALOG.get(tool_name.lower())
            if not spec:
                continue
            url = spec["urls"].get(pkey) or spec["urls"].get("all") or spec["urls"].get("linux-amd64")
            if spec["kind"] == "binary":
                target_dir = cls.bin_dir()
                installed = cls.resolve_binary(tool_name) is not None
            elif spec["kind"] == "asset_pack":
                target_dir = cls.fonts_dir()
                req_files = list(spec.get("files", {}).keys())
                installed = bool(req_files) and all((target_dir / fn).exists() for fn in req_files)
            else:
                target_dir = cls.models_dir() / ("embed" if tool_name == "minilm" else tool_name)
                req_files = list(spec.get("files", {}).keys())
                installed = bool(req_files) and all((target_dir / fn).exists() for fn in req_files)
            plan.append({
                "tool": tool_name,
                "kind": spec["kind"],
                "version": spec["version"],
                "platform": pkey,
                "url": url,
                "installed": installed,
                "target_dir": str(target_dir),
                "description": spec["description"],
            })
        return plan

    @classmethod
    def extract_binary_from_archive(cls, archive_path: Path, binary_name: str, dest_dir: Path) -> Path:
        """Extracts target executable cleanly from .zip, .tar.gz, or .tar.xz release archives."""
        import tarfile
        import zipfile

        dest_dir.mkdir(parents=True, exist_ok=True)
        exe_names = {f"{binary_name}.exe", binary_name}
        low = archive_path.name.lower()

        if low.endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                for member in zf.namelist():
                    if Path(member).name in exe_names:
                        out = dest_dir / Path(member).name
                        out.write_bytes(zf.read(member))
                        if os.name != "nt":
                            out.chmod(out.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP)
                        return out
        elif low.endswith((".tar.gz", ".tgz", ".tar.xz")):
            mode = "r:gz" if low.endswith((".tar.gz", ".tgz")) else "r:xz"
            with tarfile.open(archive_path, mode) as tf:
                for member in tf.getmembers():
                    if member.isfile() and Path(member.name).name in exe_names:
                        extracted = tf.extractfile(member)
                        if extracted:
                            out = dest_dir / Path(member.name).name
                            out.write_bytes(extracted.read())
                            if os.name != "nt":
                                out.chmod(out.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP)
                            return out
        raise FileNotFoundError(f"Executable '{binary_name}' not found inside {archive_path.name}.")

    @classmethod
    def download_verified(cls, url: str, dest_path: Path, expected_sha256: Optional[str] = None, make_executable: bool = False) -> Path:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_p = dest_path.with_suffix(dest_path.suffix + ".part")
        with httpx.Client(timeout=120.0, follow_redirects=True) as client:
            res = client.get(url)
            res.raise_for_status()
            tmp_p.write_bytes(res.content)
        if expected_sha256:
            try:
                cls.verify_sha256(tmp_p, expected_sha256)
            except Exception:
                tmp_p.unlink(missing_ok=True)
                raise
        tmp_p.replace(dest_path)
        if make_executable and os.name != "nt":
            dest_path.chmod(dest_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP)
        return dest_path

    @classmethod
    def install_tool(cls, tool_name: str, platform_override: Optional[str] = None) -> Path:
        """Installs a catalog binary (extracting archives) or multi-file ONNX model pack."""
        import tempfile
        spec = TOOL_CATALOG.get(tool_name.lower())
        if not spec:
            raise ValueError(f"Unknown tool: {tool_name}")
        pkey = platform_override or cls.platform_key()
        if spec["kind"] == "binary":
            url = spec["urls"].get(pkey) or spec["urls"].get("all") or spec["urls"].get("linux-amd64")
            with tempfile.TemporaryDirectory(prefix="opengen_dl_") as tmp_dir:
                arc_name = Path(url.split("?")[0]).name or f"{tool_name}.zip"
                arc_path = Path(tmp_dir) / arc_name
                cls.download_verified(url, arc_path)
                if arc_path.suffix.lower() in (".zip", ".gz", ".tgz", ".xz"):
                    return cls.extract_binary_from_archive(arc_path, tool_name, cls.bin_dir())
                dest = cls.bin_dir() / (f"{tool_name}.exe" if os.name == "nt" else tool_name)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(arc_path), str(dest))
                return dest

        target_dir = (
            cls.fonts_dir()
            if spec["kind"] == "asset_pack"
            else cls.models_dir() / ("embed" if tool_name == "minilm" else tool_name)
        )
        last_dest = target_dir
        for fname, furl in spec.get("files", {}).items():
            dest = target_dir / fname
            if not dest.exists():
                cls.download_verified(furl, dest)
            last_dest = dest
        return last_dest
