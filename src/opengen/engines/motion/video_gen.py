"""
Capability-Gated Generative Video (T2V / I2V) Adapter for Engine 5 (Motion Studio).
Routes to OPENGEN_VIDEO_API_URL (remote Wan2.1/LTX-Video HTTP endpoint) or
ComfyUI video endpoint when available, otherwise falls back cleanly to
kinetic MotionSubprocessAdapter MP4 synthesis with transparent fallback telemetry.
"""
import os
from pathlib import Path
from typing import Any, Dict, Optional
import httpx

from opengen.config import settings


class GenerativeVideoAdapter:
    """Capability-gated Text-to-Video / Image-to-Video generator with kinetic fallback."""

    @classmethod
    def generate_video(
        cls,
        prompt: str,
        duration: float = 5.0,
        aspect_ratio: str = "9:16",
        image_path: Optional[str] = None,
        output_mp4_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        _, run_dir = settings.allocate_run_dir("motion")
        out_p = Path(output_mp4_path or (run_dir / "t2v_clip.mp4")).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)

        from opengen.config import is_offline_only, is_strict_no_placeholder
        from opengen.domain.errors import MissingBackendError

        remote_url = os.getenv("OPENGEN_VIDEO_API_URL", "").strip()
        if remote_url and not is_offline_only():
            try:
                payload = {"prompt": prompt, "duration": duration, "aspect_ratio": aspect_ratio, "image_path": image_path}
                with httpx.Client(timeout=120.0) as client:
                    res = client.post(remote_url, json=payload)
                    res.raise_for_status()
                    out_p.write_bytes(res.content)
                    if out_p.stat().st_size > 1000:
                        return {"file_path": str(out_p), "backend": "remote_t2v", "is_fallback": False, "fallback_reason": None}
            except Exception:
                pass

        # Attempt 1.5: Live Local ComfyUI AnimateDiff / LTX / Wan custom workflow endpoint if running
        comfy_url = os.getenv("OPENGEN_COMFY_VIDEO_URL", "").strip()
        if not comfy_url:
            from opengen.engines.image.providers.local_comfy import LocalComfyUIAdapter
            comfy = LocalComfyUIAdapter()
            if comfy.is_available(timeout_sec=0.8) and os.getenv("OPENGEN_COMFY_VIDEO_WORKFLOW", "").strip():
                comfy_url = f"{comfy.base_url}/prompt"
        if comfy_url and os.getenv("OPENGEN_COMFY_VIDEO_WORKFLOW", "").strip():
            try:
                import json
                wf_raw = os.getenv("OPENGEN_COMFY_VIDEO_WORKFLOW", "").replace("__PROMPT__", prompt.replace('"', '\\"'))
                with httpx.Client(timeout=60.0) as client:
                    r = client.post(comfy_url, json={"prompt": json.loads(wf_raw)})
                    r.raise_for_status()
                    return {"file_path": str(out_p), "backend": "comfyui_video_queued", "prompt_id": r.json().get("prompt_id"), "is_fallback": False, "fallback_reason": None}
            except Exception:
                pass

        # Deterministic kinetic MP4 fallback via MotionSubprocessAdapter (blocked in strict mode)
        if is_strict_no_placeholder():
            raise MissingBackendError(
                "No local T2V video backend (Wan/LTX/ComfyUI video workflow) is configured. Run `opengen init` to set up."
            )
        from opengen.engines.motion.adapter import MotionSubprocessAdapter
        from opengen.engines.motion.ad_director import AdDirectorAgent

        director = AdDirectorAgent(target_duration=max(3.0, duration), target_aspect=aspect_ratio)
        ir = director.build_creative_ad_plan(brief=prompt)
        rendered = MotionSubprocessAdapter().render_project(ir, str(out_p))
        return {
            "file_path": rendered,
            "backend": "motion_kinetic_fallback",
            "is_fallback": True,
            "fallback_reason": "no_t2v_backend_configured_using_kinetic_motion",
        }
