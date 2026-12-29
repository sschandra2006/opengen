"""Open-Higgsfield-style local ComfyUI cinema camera, LoRA & upscaler workflow builders."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

CAMERA_PRESETS: Dict[str, Dict[str, Any]] = {
    "anamorphic_35mm": {
        "prompt_suffix": "35mm anamorphic lens, shallow depth of field, subtle halation, filmic dynamic range",
        "cfg": 6.0,
        "steps": 20,
        "sampler_name": "dpmpp_2m",
        "scheduler": "karras",
    },
    "dolly_macro": {
        "prompt_suffix": "macro 85mm cinema lens, crisp micro-texture, soft studio rim light, creamy bokeh",
        "cfg": 6.5,
        "steps": 22,
        "sampler_name": "dpmpp_2m",
        "scheduler": "karras",
    },
    "handheld_doc": {
        "prompt_suffix": "35mm documentary still, natural window lighting, candid composition, authentic grain",
        "cfg": 5.5,
        "steps": 18,
        "sampler_name": "euler_ancestral",
        "scheduler": "normal",
    },
    "anime_cinema": {
        "prompt_suffix": "theatrical anime film frame, cel-shaded key art, volumetric light shafts, crisp linework",
        "cfg": 6.5,
        "steps": 22,
        "sampler_name": "euler_ancestral",
        "scheduler": "normal",
    },
}


def list_camera_presets() -> List[str]:
    return sorted(CAMERA_PRESETS.keys())


def build_cinema_workflow(
    *,
    prompt: str,
    preset_name: str = "anamorphic_35mm",
    usable_mem_gb: float = 8.0,
    checkpoint: str = "sdxl.safetensors",
    negative_prompt: str = "blurry, watermark, deformed, lowres",
    seed: int = 42,
    lora_name: Optional[str] = None,
    lora_strength: float = 0.7,
    upscaler_name: Optional[str] = None,
    controlnet_image: Optional[str] = None,
    ip_adapter_image: Optional[str] = None,
) -> Dict[str, Any]:
    """Builds a ComfyUI API workflow JSON scaled safely to usable GPU memory."""
    preset = CAMERA_PRESETS.get(preset_name, CAMERA_PRESETS["anamorphic_35mm"])
    full_prompt = f"{prompt.strip()}, {preset['prompt_suffix']}".strip(", ")

    if usable_mem_gb <= 4.5:
        width, height = 512, 768
        steps = min(16, int(preset["steps"]))
        allow_upscale = False
    elif usable_mem_gb <= 8.5:
        width, height = 832, 1216
        steps = int(preset["steps"])
        allow_upscale = False
    else:
        width, height = 1024, 1024
        steps = int(preset["steps"])
        allow_upscale = True

    wf: Dict[str, Any] = {
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": checkpoint}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
    }
    model_ref: List[Any] = ["4", 0]
    clip_ref: List[Any] = ["4", 1]

    if lora_name:
        wf["20"] = {
            "class_type": "LoraLoader",
            "inputs": {
                "model": model_ref,
                "clip": clip_ref,
                "lora_name": lora_name,
                "strength_model": lora_strength,
                "strength_clip": lora_strength,
            },
        }
        model_ref = ["20", 0]
        clip_ref = ["20", 1]

    wf["6"] = {"class_type": "CLIPTextEncode", "inputs": {"text": full_prompt, "clip": clip_ref}}
    wf["7"] = {"class_type": "CLIPTextEncode", "inputs": {"text": negative_prompt, "clip": clip_ref}}

    if controlnet_image:
        wf["21"] = {"class_type": "LoadImage", "inputs": {"image": controlnet_image}}
    if ip_adapter_image:
        wf["22"] = {"class_type": "LoadImage", "inputs": {"image": ip_adapter_image}}

    wf["3"] = {
        "class_type": "KSampler",
        "inputs": {
            "seed": int(seed),
            "steps": steps,
            "cfg": float(preset["cfg"]),
            "sampler_name": preset["sampler_name"],
            "scheduler": preset["scheduler"],
            "denoise": 1.0,
            "model": model_ref,
            "positive": ["6", 0],
            "negative": ["7", 0],
            "latent_image": ["5", 0],
        },
    }
    wf["8"] = {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}}

    img_ref: List[Any] = ["8", 0]
    if allow_upscale and upscaler_name:
        wf["10"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": upscaler_name}}
        wf["11"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["10", 0], "image": ["8", 0]}}
        img_ref = ["11", 0]

    wf["9"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": "opengen_cinema", "images": img_ref}}
    return wf
