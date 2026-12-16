"""
High-CTR Thumbnail & Self-Improving Critic Studio for Engine 6 (Social Studio).
Generates safe-zone Shorts/Reels/YouTube thumbnails and scores artwork with
Laplacian sharpness, zone luminance/edge clutter, subject contrast, and dHash dedup.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import json
from pathlib import Path
import random
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

from opengen.config import settings
from opengen.domain.image import ImageRequest
from opengen.engines.image.providers.local_comfy import LocalComfyUIAdapter


class ThumbnailFormat(str, Enum):
    REEL_COVER_9_16 = "9:16"
    YOUTUBE_THUMB_16_9 = "16:9"
    FEED_POST_4_5 = "4:5"


class ThumbnailSpec(BaseModel):
    video_path: Optional[str] = None
    background_image_path: Optional[str] = None
    timestamp_sec: float = 1.0
    title_hook: str
    subtitle_text: Optional[str] = None
    badge_text: Optional[str] = Field(default="MUST WATCH")
    format_type: ThumbnailFormat = ThumbnailFormat.REEL_COVER_9_16
    output_png_path: Optional[str] = None
    accent_color_hex: str = "#FFDF00"


class ThumbnailGenerator:
    """Generates high-CTR video covers and thumbnails for Shorts, Reels, and YouTube."""

    @staticmethod
    def _get_font(size: int) -> ImageFont.ImageFont:
        for c in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                continue
        return ImageFont.load_default()

    @classmethod
    def extract_frame_from_video(cls, video_path: str, timestamp_sec: float = 1.0, output_png_path: Optional[str] = None) -> str:
        in_p = Path(video_path).resolve()
        if not in_p.exists():
            raise FileNotFoundError(f"Video file not found: {in_p}")
        out_p = Path(output_png_path or (in_p.parent / f"frame_{int(timestamp_sec*100)}.png")).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
        cmd = [ffmpeg_bin, "-nostdin", "-y", "-ss", str(timestamp_sec), "-i", str(in_p), "-vframes", "1", str(out_p)]
        subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
        return str(out_p)

    @classmethod
    def generate_thumbnail(cls, spec: ThumbnailSpec) -> str:
        w, h = (1080, 1920) if spec.format_type == ThumbnailFormat.REEL_COVER_9_16 else (
            (1920, 1080) if spec.format_type == ThumbnailFormat.YOUTUBE_THUMB_16_9 else (1080, 1350)
        )
        if spec.video_path and Path(spec.video_path).exists():
            base_img = Image.open(cls.extract_frame_from_video(spec.video_path, spec.timestamp_sec)).convert("RGBA")
        elif spec.background_image_path and Path(spec.background_image_path).exists():
            base_img = Image.open(spec.background_image_path).convert("RGBA")
        else:
            base_img = Image.new("RGBA", (w, h), (9, 13, 22, 255))

        ratio, target_r = base_img.width / max(1, base_img.height), w / h
        sw, sh = (int(h * ratio), h) if ratio > target_r else (w, int(w / max(0.01, ratio)))
        scaled = base_img.resize((sw, sh), Image.Resampling.LANCZOS)
        canvas = scaled.crop(((sw - w) // 2, (sh - h) // 2, (sw - w) // 2 + w, (sh - h) // 2 + h))

        vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        vd = ImageDraw.Draw(vignette)
        for y in range(int(h * 0.45)):
            vd.line([(0, y), (w, y)], fill=(0, 0, 0, int(170 * (1 - y / max(1, int(h * 0.45))))))
        canvas = Image.alpha_composite(canvas, vignette)
        draw = ImageDraw.Draw(canvas)

        cy = int(h * 0.32) if spec.format_type == ThumbnailFormat.REEL_COVER_9_16 else int(h * 0.22)
        if spec.badge_text:
            bf = cls._get_font(28)
            bt = spec.badge_text.upper().strip()
            bb = bf.getbbox(bt)
            bw, bh = (bb[2] - bb[0]) + 40, (bb[3] - bb[1]) + 20
            bx = (w - bw) // 2
            draw.rounded_rectangle([bx, cy, bx + bw, cy + bh], radius=16, fill=spec.accent_color_hex)
            draw.text((bx + 20, cy + 8), bt, font=bf, fill="#111827")
            cy += bh + 32

        hf = cls._get_font(62 if spec.format_type == ThumbnailFormat.REEL_COVER_9_16 else 70)
        words, lines, curr = spec.title_hook.upper().split(), [], []
        for word in words:
            curr.append(word)
            bb = hf.getbbox(" ".join(curr))
            if (bb[2] - bb[0]) > (w - 180) and len(curr) > 1:
                curr.pop()
                lines.append(" ".join(curr))
                curr = [word]
        if curr:
            lines.append(" ".join(curr))

        for ln in lines[:3]:
            bb = hf.getbbox(ln)
            lx = (w - (bb[2] - bb[0])) // 2
            draw.text((lx + 3, cy + 3), ln, font=hf, fill=(0, 0, 0, 220))
            draw.text((lx, cy), ln, font=hf, fill="#FFFFFF")
            cy += (bb[3] - bb[1]) + 32

        if spec.subtitle_text:
            sf = cls._get_font(36)
            sb = sf.getbbox(spec.subtitle_text.strip())
            sx = (w - (sb[2] - sb[0])) // 2
            draw.text((sx, cy), spec.subtitle_text.strip(), font=sf, fill=spec.accent_color_hex)

        out_dir = settings.allocate_run_dir("thumbnails")[1] if not spec.output_png_path else None
        out_file = Path(spec.output_png_path or (out_dir / f"thumb_{abs(hash(spec.title_hook)) % 100000}.png")).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out_file), "PNG")
        return str(out_file)


@dataclass
class ThumbnailAudit:
    passed: bool
    score: float
    dhash: str
    violations: List[str]
    remedies: List[str]
    metrics: Dict[str, float]


class ThumbnailSelfImprovingHarness:
    """Closed-loop thumbnail critic and evolutionary prompt selector via ComfyUI."""

    MODIFIER_POOL: Dict[str, Tuple[str, ...]] = {
        "lighting": (
            "volumetric rim lighting from upper right, dramatic contrast",
            "chiaroscuro studio spotlight, clean edge highlight",
            "cinematic low-key backlight, crisp highlights",
        ),
        "composition": (
            "subject framed in left third with clean dark negative space on right half",
            "bold hero foreground silhouette and unobstructed text-safe background margin",
        ),
        "material": (
            "hyper-detailed surface texture, 85mm prime lens sharpness, filmic grain",
            "crisp studio commercial product photography finish, shallow depth of field",
        ),
    }

    def __init__(self, memory_path: Optional[Path] = None, comfy_adapter: Optional[LocalComfyUIAdapter] = None):
        self.memory_path = Path(memory_path or (settings.CACHE_DIR / "thumb_harness_memory.json")).resolve()
        self.comfy = comfy_adapter or LocalComfyUIAdapter()

    def _load_memory(self) -> List[Dict[str, Any]]:
        if not self.memory_path.exists():
            return []
        try:
            data = json.loads(self.memory_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else data.get("runs", [])
        except Exception:
            return []

    def _save_memory(self, runs: List[Dict[str, Any]]) -> None:
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        self.memory_path.write_text(json.dumps({"runs": runs[-120:]}, indent=2), encoding="utf-8")

    @staticmethod
    def compute_dhash(img_bgr: np.ndarray, hash_size: int = 8) -> str:
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
        bits = "".join("1" if b else "0" for b in (resized[:, 1:] > resized[:, :-1]).flatten())
        return f"{int(bits, 2):016x}"

    @staticmethod
    def hamming_distance(h1: str, h2: str) -> int:
        try:
            return bin(int(h1, 16) ^ int(h2, 16)).count("1")
        except Exception:
            return 64

    def propose_prompt(self, subject_desc: str, channel_id: str = "default", seed: Optional[int] = None) -> Tuple[str, Dict[str, str], int]:
        rng = random.Random(seed)
        mods = {dim: rng.choice(opts) for dim, opts in self.MODIFIER_POOL.items()}
        prompt = f"{subject_desc}, {mods['material']}, {mods['lighting']}, {mods['composition']}"
        return prompt, mods, (seed if seed is not None else rng.randint(1, 2**31 - 1))

    def audit_thumbnail_art(self, image_path_or_bytes: Any, channel_id: str = "default", text_zone: str = "right") -> ThumbnailAudit:
        if isinstance(image_path_or_bytes, (bytes, bytearray)):
            img = cv2.imdecode(np.frombuffer(image_path_or_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        else:
            img = cv2.imread(str(image_path_or_bytes))
        if img is None:
            raise ValueError("Unable to decode thumbnail image for critic audit.")

        h, w = img.shape[:2]
        sharpness = float(cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        tz = img[int(h * 0.22):int(h * 0.72), int(w * 0.54):int(w * 0.96)] if text_zone == "right" else img[:int(h * 0.24), :]
        tz_gray = cv2.cvtColor(tz, cv2.COLOR_BGR2GRAY)
        tz_luma = float(np.mean(tz_gray))
        tz_edges = float(np.mean(cv2.Canny(tz_gray, 50, 150) > 0))
        dhash = self.compute_dhash(img)
        prior = [r.get("dhash") for r in self._load_memory() if r.get("channel_id") == channel_id and r.get("dhash")]
        min_dist = min((self.hamming_distance(dhash, ph) for ph in prior), default=64)

        violations, remedies, score = [], [], 10.0
        if sharpness < 45.0:
            score -= 2.2
            violations.append(f"LOW_SHARPNESS ({sharpness:.1f} < 45)")
            remedies.append("Increase sampler steps.")
        if text_zone == "right" and tz_luma > 65.0:
            score -= 2.2
            violations.append(f"BRIGHT_TEXT_ZONE (luma {tz_luma:.1f} > 65)")
            remedies.append("Enforce clean dark negative space on right half.")
        if tz_edges > 0.085:
            score -= 1.8
            violations.append(f"CLUTTERED_TEXT_ZONE ({tz_edges:.3f} > 0.085)")
            remedies.append("Remove clutter in text zone.")
        if min_dist <= 6:
            score -= 3.0
            violations.append(f"DUPLICATE_COMPOSITION (dist {min_dist} <= 6)")
            remedies.append("Use new seed.")

        final_score = round(max(0.0, min(10.0, score)), 2)
        return ThumbnailAudit(
            passed=final_score >= 8.0 and min_dist > 6, score=final_score, dhash=dhash,
            violations=violations, remedies=remedies,
            metrics={"sharpness": round(sharpness, 2), "tz_luma": round(tz_luma, 2), "tz_edges": round(tz_edges, 4)},
        )

    def generate_with_self_improvement(
        self,
        subject_desc: str,
        output_path: Path,
        channel_id: str = "default",
        target_w: int = 1080,
        target_h: int = 1920,
        max_attempts: int = 2,
    ) -> Optional[Dict[str, Any]]:
        if not self.comfy.is_available():
            return None
        prompt, mods, seed = self.propose_prompt(subject_desc, channel_id=channel_id)
        aspect = "9:16" if target_h > target_w else ("16:9" if target_w > target_h else "1:1")
        best: Optional[Tuple[bytes, ThumbnailAudit, int, str]] = None
        for _ in range(max_attempts):
            raw_bytes, _, _ = self.comfy.generate(ImageRequest(prompt=prompt, aspect_ratio=aspect, seed=seed))
            audit = self.audit_thumbnail_art(raw_bytes, channel_id=channel_id)
            if best is None or audit.score > best[1].score:
                best = (raw_bytes, audit, seed, prompt)
            if audit.passed:
                break
            seed = random.randint(1, 2**31 - 1)
        assert best is not None
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(best[0])
        runs = self._load_memory()
        runs.append({"timestamp": datetime.now(timezone.utc).isoformat(), "channel_id": channel_id, "modifiers": mods, "dhash": best[1].dhash, "critic_score": best[1].score})
        self._save_memory(runs)
        return {"path": str(output_path), "audit": best[1], "seed": best[2], "prompt": best[3]}
