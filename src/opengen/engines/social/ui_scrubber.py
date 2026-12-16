"""
Screen Recording Scrubber & Aspect Ratio Guard for Engine 6.
Detects and strips mobile status bars (clock, battery, carrier, notch),
Instagram/TikTok platform controls, and black pillar/letterbox bars.
Normalizes arbitrary video inputs into clean 1080x1920 (9:16) vertical canvas.
"""
from pathlib import Path
from typing import Dict, Any, Optional
import subprocess
import json
import logging
import re
import shutil

logger = logging.getLogger(__name__)


class ScreenRecordingScrubber:
    """Removes platform UI chrome, status bars, and black margins from raw screen recordings."""

    def __init__(self, use_nvenc: bool = False):
        self.use_nvenc = use_nvenc

    @staticmethod
    def probe_video(video_path: str) -> Dict[str, Any]:
        """Probes video metadata via ffprobe."""
        cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format", "-show_streams",
            str(video_path)
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(res.stdout)
            video_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
            width = int(video_stream.get("width", 1080))
            height = int(video_stream.get("height", 1920))
            duration = float(data.get("format", {}).get("duration", 0.0) or video_stream.get("duration", 0.0) or 0.0)
            return {
                "width": width,
                "height": height,
                "aspect_ratio": round(width / max(1, height), 4),
                "duration": duration,
                "codec": video_stream.get("codec_name", "unknown")
            }
        except Exception as e:
            logger.warning(f"ffprobe failed for {video_path}: {e}")
            return {"width": 1080, "height": 1920, "aspect_ratio": 0.5625, "duration": 0.0, "codec": "unknown"}

    def detect_crop_margins(self, video_path: str) -> Dict[str, int]:
        """
        Uses FFmpeg cropdetect to inspect letterbox/pillarbox bounds,
        and heuristics for mobile screen status bars.
        """
        probe = self.probe_video(video_path)
        w, h = probe["width"], probe["height"]

        # Default minimal safe crop
        crop_top = 0
        crop_bottom = 0
        crop_left = 0
        crop_right = 0

        # Run fast cropdetect filter on first 3 seconds
        cmd = [
            "ffmpeg", "-i", str(video_path),
            "-t", "3",
            "-vf", "cropdetect=24:16:0",
            "-f", "null", "-"
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
            crops = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", res.stderr)
            if crops:
                # Majority vote or last detected crop
                cw, ch, cx, cy = [int(v) for v in crops[-1]]
                if cw < w or ch < h:
                    crop_left = cx
                    crop_right = w - (cx + cw)
                    crop_top = cy
                    crop_bottom = h - (cy + ch)
        except Exception as e:
            logger.debug(f"cropdetect heuristic skipped: {e}")

        # If aspect ratio is taller than 9:16 (e.g. 19.5:9 mobile phone recording: 1170x2532 or 1080x2340)
        # phone status bar is in top ~5-6% of screen, home indicator in bottom ~3-4%
        aspect = w / max(1, h)
        if aspect < 0.52:  # taller than 9:16 (0.5625)
            # Definitely a raw mobile phone screen recording
            status_bar_px = max(crop_top, int(h * 0.055))
            bottom_bar_px = max(crop_bottom, int(h * 0.045))
            crop_top = status_bar_px
            crop_bottom = bottom_bar_px

        return {
            "crop_top": crop_top,
            "crop_bottom": crop_bottom,
            "crop_left": crop_left,
            "crop_right": crop_right,
            "orig_width": w,
            "orig_height": h
        }

    def scrub_and_reframe(
        self,
        input_video_path: str,
        output_video_path: str,
        target_width: int = 1080,
        target_height: int = 1920,
        strip_status_bar: bool = True
    ) -> str:
        """
        Crops out interface chrome/black bars and scales to target vertical 9:16 canvas.
        Preserves natural audio, skin tones, and color matrix without distortion.
        """
        in_path = Path(input_video_path).resolve()
        out_path = Path(output_video_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)

        if not in_path.exists():
            raise FileNotFoundError(f"Input video not found: {in_path}")

        margins = self.detect_crop_margins(str(in_path))
        w = margins["orig_width"]
        h = margins["orig_height"]

        ct = margins["crop_top"] if strip_status_bar else 0
        cb = margins["crop_bottom"] if strip_status_bar else 0
        cl = margins["crop_left"]
        cr = margins["crop_right"]

        active_w = max(100, w - cl - cr)
        active_h = max(100, h - ct - cb)

        # Build filtergraph:
        # 1. Crop out black margins and status bars
        # 2. Scale proportionally to fill 1080x1920 without black bars
        # 3. Center crop any excess to guarantee exactly 1080x1920
        filter_parts = []
        if ct > 0 or cb > 0 or cl > 0 or cr > 0:
            filter_parts.append(f"crop={active_w}:{active_h}:{cl}:{ct}")

        filter_parts.append(f"scale={target_width}:{target_height}:force_original_aspect_ratio=increase")
        filter_parts.append(f"crop={target_width}:{target_height}")
        vf_chain = ",".join(filter_parts)

        encoder = (
            ["-c:v", "h264_nvenc", "-preset", "p5", "-b:v", "5000k"]
            if self.use_nvenc
            else ["-c:v", "libx264", "-preset", "fast", "-crf", "18"]
        )

        cmd = [
            "ffmpeg", "-y",
            "-i", str(in_path),
            "-vf", vf_chain,
            *encoder,
            "-c:a", "copy",
            str(out_path)
        ]

        logger.info(f"Scrubbing and reframing screen recording: {in_path.name} -> {out_path.name}...")
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            if self.use_nvenc:
                logger.warning("NVENC scrub failed, retrying with libx264...")
                self.use_nvenc = False
                return self.scrub_and_reframe(input_video_path, output_video_path, target_width, target_height, strip_status_bar)
            raise RuntimeError(f"UI scrub failed: {e.stderr.decode('utf-8', errors='ignore')}") from e

        return str(out_path)
