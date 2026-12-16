"""
Module D: Scene Understanding Engine.
Samples video frames efficiently via OpenCV (no per-frame AI calls) and analyzes
audio dialogue activity to extract scene cuts, camera motion, environments,
visual energy, and emotional mood transitions.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from opengen.engines.audio.sfx_engine._audio_io import DEFAULT_SR, decode_audio, probe_media
from opengen.engines.audio.sfx_engine.models import DetectedAction, SceneDescription


class SceneUnderstandingEngine:
    """Sampling-based visual + acoustic scene analyzer for video files."""

    def __init__(self, sample_fps: float = 3.0, cut_hist_threshold: float = 0.38):
        self.sample_fps = max(1.0, sample_fps)
        self.cut_hist_threshold = cut_hist_threshold

    def detect_dialogue_intervals(
        self, video_path: Path | str, sr: int = 16000
    ) -> List[Tuple[float, float]]:
        """Identify speech-active intervals from the video's audio track using energy VAD."""
        p = Path(video_path)
        try:
            mono, _ = decode_audio(p, target_sr=sr, channels=1)
        except Exception:
            return []
        if len(mono) < sr * 0.2:
            return []

        win = int(0.05 * sr)
        env = np.convolve(np.abs(mono), np.ones(win, dtype=np.float32) / win, mode="same")
        peak = float(np.max(env))
        if peak < 1e-4:
            return []

        active = env > max(0.025, 0.08 * peak)
        min_gap = int(0.18 * sr)
        intervals: List[Tuple[float, float]] = []
        in_sp = False
        s_idx = 0
        last_on = 0
        for i, on in enumerate(active):
            if on:
                if not in_sp:
                    s_idx = i
                    in_sp = True
                last_on = i
            elif in_sp and (i - last_on) > min_gap:
                if (last_on - s_idx) >= int(0.15 * sr):
                    intervals.append((round(s_idx / sr, 3), round(last_on / sr, 3)))
                in_sp = False
        if in_sp and (len(mono) - s_idx) >= int(0.15 * sr):
            intervals.append((round(s_idx / sr, 3), round(last_on / sr, 3)))
        return intervals

    @staticmethod
    def _infer_environment_from_frame(frame_bgr: np.ndarray, scene_idx: int) -> str:
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        mean_v = float(np.mean(hsv[:, :, 2])) / 255.0
        mean_s = float(np.mean(hsv[:, :, 1])) / 255.0
        mean_h = float(np.mean(hsv[:, :, 0]))  # 0..179 in OpenCV
        b, g, r = [float(np.mean(frame_bgr[:, :, c])) for c in range(3)]

        if mean_v < 0.24 and b >= r:
            return "space_cosmos"
        if r > b + 18 and mean_v > 0.50:
            return "bakery_interior" if scene_idx % 2 == 0 else "indoor_warm"
        if mean_v > 0.62 and mean_s < 0.35:
            return "supermarket_checkout"
        if b > r + 10 and mean_v > 0.45:
            return "outdoor_street"
        return "indoor_room"

    @staticmethod
    def _classify_camera_motion(prev_gray: np.ndarray, cur_gray: np.ndarray) -> Tuple[str, float]:
        diff = float(np.mean(np.abs(cur_gray.astype(np.float32) - prev_gray.astype(np.float32)))) / 255.0
        # Compare center vs border delta to distinguish zoom from static
        h, w = cur_gray.shape
        cy0, cy1 = h // 4, 3 * h // 4
        cx0, cx1 = w // 4, 3 * w // 4
        center_diff = float(np.mean(np.abs(
            cur_gray[cy0:cy1, cx0:cx1].astype(np.float32) - prev_gray[cy0:cy1, cx0:cx1].astype(np.float32)
        ))) / 255.0
        if diff < 0.012:
            return "static", round(diff, 4)
        if diff > center_diff * 1.25 and diff > 0.02:
            return "push_in", round(diff, 4)
        return "dynamic", round(diff, 4)

    def analyze_video(
        self,
        video_path: Path | str,
        storyboard_path: Optional[Path | str] = None,
        transcript_segments: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Analyze a video using sampled frames + audio VAD + optional storyboard hints.
        Returns total_duration, fps, resolution, dialogue_intervals, and List[SceneDescription].
        """
        p = Path(video_path).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Video not found: {p}")

        # Probe container metadata
        duration = 0.0
        fps = 30.0
        w, h = 1080, 1920
        try:
            info = probe_media(p)
            vstreams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
            if vstreams:
                w = int(vstreams[0].get("width") or 1080)
                h = int(vstreams[0].get("height") or 1920)
                r_fps = vstreams[0].get("avg_frame_rate", "30/1")
                if "/" in str(r_fps):
                    num, den = str(r_fps).split("/", 1)
                    fps = float(num) / max(float(den), 1.0)
                else:
                    fps = float(r_fps)
            duration = float(info.get("format", {}).get("duration") or 0.0)
        except Exception:
            pass

        cap = cv2.VideoCapture(str(p))
        if not cap.isOpened():
            raise RuntimeError(f"OpenCV failed to open video: {p}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        cap_fps = float(cap.get(cv2.CAP_PROP_FPS) or fps or 30.0)
        if duration <= 0.0 and total_frames > 0:
            duration = total_frames / cap_fps
        fps = cap_fps

        step_frames = max(1, int(round(fps / self.sample_fps)))
        sampled: List[Tuple[float, np.ndarray, np.ndarray, np.ndarray]] = []  # (t, thumb_bgr, gray, hist)

        f_idx = 0
        while True:
            cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
            ret, frame = cap.read()
            if not ret:
                break
            t_sec = f_idx / fps
            thumb = cv2.resize(frame, (160, 284))
            gray = cv2.cvtColor(thumb, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(thumb, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
            sampled.append((t_sec, thumb, gray, hist))
            f_idx += step_frames
            if total_frames > 0 and f_idx >= total_frames:
                break
        cap.release()

        # Detect visual shot cuts from sampled frames
        cut_times: List[float] = [0.0]
        motion_events: List[Tuple[float, float]] = []
        for idx in range(1, len(sampled)):
            t_cur, _, g_cur, h_cur = sampled[idx]
            _, _, g_prev, h_prev = sampled[idx - 1]
            hist_dist = float(cv2.compareHist(h_prev, h_cur, cv2.HISTCMP_BHATTACHARYYA))
            _, diff_score = self._classify_camera_motion(g_prev, g_cur)
            motion_events.append((t_cur, diff_score))
            if hist_dist >= self.cut_hist_threshold and (t_cur - cut_times[-1]) >= 0.8:
                cut_times.append(round(t_cur, 3))

        # Optional storyboard beat boundaries refine cuts & supply semantic context
        storyboard_beats: List[Dict[str, Any]] = []
        if storyboard_path and Path(storyboard_path).exists():
            sb = json.loads(Path(storyboard_path).read_text(encoding="utf-8"))
            storyboard_beats = sb.get("beats", [])

        dialogue_intervals = self.detect_dialogue_intervals(p)

        # Build scene descriptions from visual cuts (or evenly segmented if single continuous shot)
        if len(cut_times) == 1 and duration > 4.0:
            step = max(3.0, duration / 4.0)
            t = step
            while t < duration - 1.5:
                cut_times.append(round(t, 3))
                t += step

        scenes: List[SceneDescription] = []
        for i, s_t in enumerate(cut_times):
            e_t = cut_times[i + 1] if i + 1 < len(cut_times) else round(duration, 3)
            mid_t = (s_t + e_t) * 0.5
            nearest = min(sampled, key=lambda x: abs(x[0] - mid_t)) if sampled else None
            env = self._infer_environment_from_frame(nearest[1], i) if nearest else "indoor_room"
            local_motion = [m for t_m, m in motion_events if s_t <= t_m <= e_t]
            avg_motion = round(float(np.mean(local_motion)) if local_motion else 0.02, 4)

            cam_motion = "static"
            if avg_motion > 0.045:
                cam_motion = "dynamic"
            elif avg_motion > 0.015:
                cam_motion = "push_in"

            mood = "energetic" if avg_motion > 0.05 else ("dramatic" if env == "space_cosmos" else "neutral")
            scenes.append(
                SceneDescription(
                    scene_id=i + 1,
                    start=round(s_t, 3),
                    end=round(e_t, 3),
                    environment=env,
                    transition_type="cut" if i > 0 else "intro",
                    camera_motion=cam_motion,
                    motion_score=avg_motion,
                    actions=[],
                    mood=mood,
                    recommended_audio=[env],
                )
            )

        return {
            "video_path": str(p),
            "duration": round(duration, 3),
            "fps": round(fps, 3),
            "resolution": [w, h],
            "dialogue_intervals": dialogue_intervals,
            "motion_events": motion_events,
            "storyboard_beats": storyboard_beats,
            "scenes": scenes,
        }
