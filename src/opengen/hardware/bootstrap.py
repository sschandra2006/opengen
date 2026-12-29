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
        "license": "Apache-2.0",
        "commercial_safe": True,
        "description": "Sub-50ms Rust typesetting engine for Swiss Editorial PDFs",
        "urls": {
            "windows-amd64": "https://github.com/typst/typst/releases/download/v0.12.0/typst-x86_64-pc-windows-msvc.zip",
            "linux-amd64": "https://github.com/typst/typst/releases/download/v0.12.0/typst-x86_64-unknown-linux-musl.tar.xz",
            "darwin-arm64": "https://github.com/typst/typst/releases/download/v0.12.0/typst-aarch64-apple-darwin.tar.xz",
        },
        "sha256": {
            "windows-amd64": "07dceb7666b8418d5f7a0b7ebacdf0ca4a4372c0588926374e60976d55b415ff",
            "linux-amd64": "605130a770ebd59a4a579673079cb913a13e75985231657a71d6239a57539ec3",
            "darwin-arm64": "0e7e7b370b240dab104654bad1ceffdbbcb17b1c98ee8b7778360ddad479fb5d",
        },
    },
    "vtracer": {
        "kind": "binary",
        "version": "0.6.4",
        "license": "MIT",
        "commercial_safe": True,
        "description": "Rust visioncortex contour spline SVG vectorizer",
        "urls": {
            "windows-amd64": "https://github.com/visioncortex/vtracer/releases/download/0.6.4/vtracer-x86_64-pc-windows-msvc.zip",
            "linux-amd64": "https://github.com/visioncortex/vtracer/releases/download/0.6.4/vtracer-x86_64-unknown-linux-musl.tar.gz",
            "darwin-arm64": "https://github.com/visioncortex/vtracer/releases/download/0.6.4/vtracer-aarch64-apple-darwin.tar.gz",
        },
        "sha256": {
            "windows-amd64": "6b5bc17a6b017129ee40461df254f65d16f3b494c001a8541d41861066b716bf",
            "linux-amd64": "9290ba0c90e224d6d212836dff5491407c1718bcb72f80b2b5a4a01816df5e40",
            "darwin-arm64": "4a597fd2df8b961d60620df40a7436109427d86e5c028758e6e8796b02d3d996",
        },
    },
    "d2": {
        "kind": "binary",
        "version": "0.6.9",
        "license": "MPL-2.0",
        "commercial_safe": True,
        "description": "Terrastruct D2 declarative architecture diagram renderer",
        "urls": {
            "windows-amd64": "https://github.com/terrastruct/d2/releases/download/v0.6.9/d2-v0.6.9-windows-amd64.tar.gz",
            "linux-amd64": "https://github.com/terrastruct/d2/releases/download/v0.6.9/d2-v0.6.9-linux-amd64.tar.gz",
            "darwin-arm64": "https://github.com/terrastruct/d2/releases/download/v0.6.9/d2-v0.6.9-macos-arm64.tar.gz",
        },
        "sha256": {
            "windows-amd64": "91989350143493d29173a49d132bc99f4d13a37bed268bd542977469344b571d",
            "linux-amd64": "5b72a7065ba2da0564acca9a44ec3a4205a4a69686990f947568b7ffa5f7f443",
            "darwin-arm64": "efb79d23d98033da8a441dd18296e77da2898482ced30433df84e21c93851857",
        },
    },
    "cursive_fonts": {
        "kind": "asset_pack",
        "version": "1.0",
        "license": "OFL-1.1",
        "commercial_safe": True,
        "description": "Open SIL OFL cursive handwriting fonts for Handwriting Studio",
        "files": {
            "Caveat-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/caveat/Caveat%5Bwght%5D.ttf",
            "PatrickHand-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/patrickhand/PatrickHand-Regular.ttf",
            "DancingScript-Regular.ttf": "https://github.com/google/fonts/raw/main/ofl/dancingscript/DancingScript%5Bwght%5D.ttf",
        },
        "sha256": {
            "Caveat-Regular.ttf": "0bdb6b660482d31531b3945849fba5916b3ef8695da7024a9e6b9ee3c4157988",
            "PatrickHand-Regular.ttf": "0f173b3e6cb6d1af25babf7f0057c5ac4ee11f9992b0469bb817e967ef4ad0fc",
            "DancingScript-Regular.ttf": "21808625578fe8d8cd10cb684be546dca077b27cd03a53a2f1ec11dc743c924c",
        },
        "urls": {
            "all": "https://github.com/google/fonts/raw/main/ofl/patrickhand/PatrickHand-Regular.ttf",
        },
    },
    "kokoro": {
        "kind": "onnx_model",
        "version": "v1.0",
        "license": "Apache-2.0",
        "commercial_safe": True,
        "description": "82M ONNX neural CPU TTS weights (kokoro-v1.0.onnx + voices-v1.0.bin)",
        "files": {
            "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
            "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        },
        "sha256": {
            "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
            "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
        },
        "urls": {
            "all": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
        },
    },
    "minilm": {
        "kind": "onnx_model",
        "version": "l6-v2",
        "license": "Apache-2.0",
        "commercial_safe": True,
        "description": "33M quantized ONNX embedding model for zero-LLM semantic pruning",
        "files": {
            "model.onnx": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/onnx/model_quantized.onnx",
            "tokenizer.json": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/tokenizer.json",
        },
        "sha256": {
            "model.onnx": "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
            "tokenizer.json": "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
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
                "license": spec.get("license", "unknown"),
                "commercial_safe": spec.get("commercial_safe", False),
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
    def download_verified(
        cls,
        url: str,
        dest_path: Path,
        expected_sha256: Optional[str] = None,
        make_executable: bool = False,
        require_sha256: bool = True,
    ) -> Path:
        if require_sha256 and not (expected_sha256 and len(expected_sha256.strip()) == 64):
            raise ValueError(f"Pinned SHA-256 digest required before downloading {dest_path.name}.")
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
    def install_tool(
        cls,
        tool_name: str,
        platform_override: Optional[str] = None,
        require_sha256: bool = True,
    ) -> Path:
        """Installs a catalog binary (extracting archives) or multi-file ONNX model pack."""
        import tempfile
        spec = TOOL_CATALOG.get(tool_name.lower())
        if not spec:
            raise ValueError(f"Unknown tool: {tool_name}")
        pkey = platform_override or cls.platform_key()
        sha_map = spec.get("sha256", {})
        if spec["kind"] == "binary":
            chosen_key = pkey if pkey in spec["urls"] else ("all" if "all" in spec["urls"] else "linux-amd64")
            url = spec["urls"][chosen_key]
            expected_sha = sha_map.get(chosen_key)
            with tempfile.TemporaryDirectory(prefix="opengen_dl_") as tmp_dir:
                arc_name = Path(url.split("?")[0]).name or f"{tool_name}.zip"
                arc_path = Path(tmp_dir) / arc_name
                cls.download_verified(url, arc_path, expected_sha256=expected_sha, require_sha256=require_sha256)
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
                cls.download_verified(furl, dest, expected_sha256=sha_map.get(fname), require_sha256=require_sha256)
            last_dest = dest
        return last_dest
