"""
Local ComfyUI Diffusion Provider Adapter for Engine C (Image Studio).
Connects to an open-source ComfyUI instance (OPENGEN_COMFY_URL, default
http://127.0.0.1:8188), dynamically discovers checkpoints/upscalers, and runs
SDXL/Lightning/SD1.5 workflows locally with zero cloud token cost.
"""
import io
import os
import random
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import httpx
from PIL import Image

from opengen.domain.image import ImageRequest
from opengen.engines.image.providers.base import AbstractImageProvider


def _target_dims(aspect_ratio: str) -> Tuple[int, int]:
    mapping = {
        "1:1": (1024, 1024),
        "16:9": (1280, 720),
        "9:16": (720, 1280),
        "4:3": (1024, 768),
        "3:4": (768, 1024),
    }
    return mapping.get(aspect_ratio, (1024, 1024))


class LocalComfyUIAdapter(AbstractImageProvider):
    """Calls a local ComfyUI HTTP server to synthesize raster images on GPU."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        checkpoint: Optional[str] = None,
        upscaler: Optional[str] = None,
    ):
        self.base_url = (base_url or os.getenv("OPENGEN_COMFY_URL", "http://127.0.0.1:8188")).rstrip("/")
        self.checkpoint = checkpoint or os.getenv("OPENGEN_COMFY_CHECKPOINT", "")
        self.upscaler = upscaler or os.getenv("OPENGEN_COMFY_UPSCALER", "")

    def is_available(self, timeout_sec: float = 1.5) -> bool:
        try:
            with httpx.Client(timeout=timeout_sec) as client:
                r = client.get(f"{self.base_url}/system_stats")
                return r.status_code == 200
        except Exception:
            return False

    def free_vram(self, unload_models: bool = True) -> bool:
        try:
            with httpx.Client(timeout=3.0) as client:
                r = client.post(f"{self.base_url}/free", json={"unload_models": unload_models, "free_memory": True})
                return r.status_code == 200
        except Exception:
            return False

    def list_checkpoints(self, client: Optional[httpx.Client] = None) -> List[str]:
        try:
            c = client or httpx.Client(timeout=2.0)
            r = c.get(f"{self.base_url}/object_info/CheckpointLoaderSimple", timeout=2.0)
            if r.status_code == 200:
                names = r.json().get("CheckpointLoaderSimple", {}).get("input", {}).get("required", {}).get("ckpt_name", [[]])[0]
                if names:
                    return list(names)
        except Exception:
            pass
        models_root = os.getenv("OPENGEN_COMFY_MODELS_DIR", "")
        if models_root:
            ckpt_dir = Path(models_root) / "checkpoints"
            if ckpt_dir.exists():
                return sorted(p.name for p in ckpt_dir.iterdir() if p.suffix.lower() in (".safetensors", ".ckpt"))
        return []

    def list_upscalers(self, client: Optional[httpx.Client] = None) -> List[str]:
        try:
            c = client or httpx.Client(timeout=2.0)
            r = c.get(f"{self.base_url}/object_info/UpscaleModelLoader", timeout=2.0)
            if r.status_code == 200:
                names = r.json().get("UpscaleModelLoader", {}).get("input", {}).get("required", {}).get("model_name", [[]])[0]
                if names:
                    return list(names)
        except Exception:
            pass
        return []

    def _resolve_checkpoint(self, client: httpx.Client, hint: str = "") -> Tuple[str, Dict[str, Any]]:
        avail = self.list_checkpoints(client)
        chosen = self.checkpoint if (self.checkpoint and (not avail or self.checkpoint in avail)) else ""
        if not chosen and hint:
            low_hint = hint.lower()
            if any(w in low_hint for w in ("anime", "cel-shaded", "manga", "crimson blazer", "school uniform")):
                chosen = next(
                    (n for n in avail if any(k in n.lower() for k in ("illustrious", "anime", "pony", "counterfeit", "noob", "anything"))),
                    "",
                )
        if not chosen:
            chosen = next((n for n in avail if "lightning" in n.lower() or "turbo" in n.lower()), "") or (
                avail[0] if avail else "DreamShaperXL_Lightning.safetensors"
            )
        low = chosen.lower()
        if "lightning" in low or "turbo" in low:
            profile = {"steps": 6, "cfg": 2.0, "sampler_name": "dpmpp_sde", "scheduler": "karras", "family": "sdxl"}
        elif "xl" in low:
            profile = {"steps": 20, "cfg": 6.5, "sampler_name": "dpmpp_2m", "scheduler": "karras", "family": "sdxl"}
        else:
            profile = {"steps": 20, "cfg": 7.0, "sampler_name": "euler_ancestral", "scheduler": "normal", "family": "sd15"}
        return chosen, profile

    @staticmethod
    def _native_latent_dims(target_w: int, target_h: int, family: str = "sdxl") -> Tuple[int, int]:
        if family == "sd15":
            return (512, 896) if target_h > target_w else ((896, 512) if target_w > target_h else (512, 512))
        return (768, 1344) if target_h > target_w else ((1216, 832) if target_w > target_h else (1024, 1024))

    def _build_workflow(
        self,
        prompt: str,
        negative_prompt: str,
        lat_w: int,
        lat_h: int,
        seed: int,
        profile: Dict[str, Any],
        checkpoint: str,
        upscaler_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        wf: Dict[str, Any] = {
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": seed,
                    "steps": profile["steps"],
                    "cfg": profile["cfg"],
                    "sampler_name": profile["sampler_name"],
                    "scheduler": profile["scheduler"],
                    "denoise": 1.0,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["5", 0],
                },
            },
            "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
            "5": {"class_type": "EmptyLatentImage", "inputs": {"width": lat_w, "height": lat_h, "batch_size": 1}},
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
            "7": {"class_type": "CLIPTextEncode", "inputs": {"text": negative_prompt, "clip": ["4", 1]}},
            "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        }
        img_ref = ["8", 0]
        if upscaler_name:
            wf["10"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": upscaler_name}}
            wf["11"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["10", 0], "image": ["8", 0]}}
            img_ref = ["11", 0]
        wf["9"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": "opengen_comfy", "images": img_ref}}
        return wf

    def _build_inpaint_workflow(
        self,
        prompt: str,
        image_name: str,
        mask_name: str,
        seed: int,
        profile: Dict[str, Any],
        checkpoint: str,
    ) -> Dict[str, Any]:
        return {
            "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
            "12": {"class_type": "LoadImage", "inputs": {"image": image_name}},
            "13": {"class_type": "LoadImageMask", "inputs": {"image": mask_name, "channel": "red"}},
            "14": {
                "class_type": "VAEEncodeForInpaint",
                "inputs": {"pixels": ["12", 0], "vae": ["4", 2], "mask": ["13", 0], "grow_mask_by": 6},
            },
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
            "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "blurry, deformed, watermark", "clip": ["4", 1]}},
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": seed, "steps": profile["steps"], "cfg": profile["cfg"],
                    "sampler_name": profile["sampler_name"], "scheduler": profile["scheduler"], "denoise": 0.75,
                    "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["14", 0],
                },
            },
            "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
            "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "opengen_inpaint", "images": ["8", 0]}},
        }

    def edit_image(self, image_path: str, instruction: str, mask_path: Optional[str] = None) -> Tuple[bytes, str, float]:
        """Uploads source plate/mask and runs ComfyUI inpaint workflow."""
        seed = random.randint(1, 2**31 - 1)
        with httpx.Client(timeout=30.0) as client:
            ckpt, profile = self._resolve_checkpoint(client)
            up_img = client.post(f"{self.base_url}/upload/image", files={"image": Path(image_path).read_bytes()}).json()
            img_name = up_img.get("name", Path(image_path).name)
            mask_name = img_name
            if mask_path and Path(mask_path).exists():
                up_mask = client.post(f"{self.base_url}/upload/image", files={"image": Path(mask_path).read_bytes()}).json()
                mask_name = up_mask.get("name", img_name)
            wf = self._build_inpaint_workflow(instruction, img_name, mask_name, seed, profile, ckpt)
            prompt_id = client.post(f"{self.base_url}/prompt", json={"prompt": wf}).json()["prompt_id"]
            out_meta = self._poll_history(client, prompt_id, timeout_sec=180.0)
            q = urllib.parse.urlencode({"filename": out_meta["filename"], "subfolder": out_meta.get("subfolder", ""), "type": out_meta.get("type", "output")})
            img_res = client.get(f"{self.base_url}/view?{q}")
            img_res.raise_for_status()
            return img_res.content, "image/png", 0.0

    def generate(self, request: ImageRequest) -> Tuple[bytes, str, float]:
        target_w, target_h = _target_dims(request.aspect_ratio)
        seed = request.seed if request.seed is not None else random.randint(1, 2**31 - 1)
        neg = request.negative_prompt or "blurry, low quality, deformed, watermark"

        with httpx.Client(timeout=30.0) as client:
            ckpt, profile = self._resolve_checkpoint(client, hint=request.prompt)
            lat_w, lat_h = self._native_latent_dims(target_w, target_h, family=profile["family"])
            upscalers = [] if self.upscaler else self.list_upscalers(client)
            upscaler_name = self.upscaler or (upscalers[0] if upscalers else None)
            wf = self._build_workflow(request.prompt.strip(), neg, lat_w, lat_h, seed, profile, ckpt, upscaler_name=upscaler_name)
            res = client.post(f"{self.base_url}/prompt", json={"prompt": wf})
            res.raise_for_status()
            prompt_id = res.json()["prompt_id"]
            out_meta = self._poll_history(client, prompt_id, timeout_sec=180.0)
            q = urllib.parse.urlencode({
                "filename": out_meta["filename"],
                "subfolder": out_meta.get("subfolder", ""),
                "type": out_meta.get("type", "output"),
            })
            img_res = client.get(f"{self.base_url}/view?{q}")
            img_res.raise_for_status()
            raw_bytes = img_res.content

        with Image.open(io.BytesIO(raw_bytes)) as im:
            if im.size != (target_w, target_h):
                buf = io.BytesIO()
                im.convert("RGB").resize((target_w, target_h), Image.Resampling.LANCZOS).save(buf, format="PNG")
                raw_bytes = buf.getvalue()
        return raw_bytes, "image/png", 0.0

    def _poll_history(self, client: httpx.Client, prompt_id: str, timeout_sec: float) -> Dict[str, Any]:
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            time.sleep(1.0)
            h_res = client.get(f"{self.base_url}/history/{prompt_id}")
            if h_res.status_code == 200:
                outputs = (h_res.json().get(prompt_id) or {}).get("outputs") or {}
                if "9" in outputs and outputs["9"].get("images"):
                    return outputs["9"]["images"][0]
        raise TimeoutError(f"ComfyUI generation timed out (prompt_id={prompt_id})")
