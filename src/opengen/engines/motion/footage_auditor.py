"""
Multimodal Video Saliency Auditor for Engine 5 (Motion Graphics Studio).
Computes real OpenCV shot boundaries, normalized motion energy, dead-zone
spans, and Haar-cascade/edge focal centroids across video frames.
"""
from pathlib import Path
from typing import Any, List, Optional, Tuple

from opengen.engines.motion.models import DeadZone, FootageAuditReport, ScoredMicroShot


class FootageAuditor:
    """Evaluates raw footage with OpenCV motion energy and face saliency tracking."""

    def __init__(self, provider_mgr=None):
        self.provider_mgr = provider_mgr

    @staticmethod
    def _estimate_focal_x(gray_frame: Any, cv2_mod: Any) -> float:
        h, w = gray_frame.shape[:2]
        if w <= 0:
            return 0.5
        try:
            cascade_path = getattr(cv2_mod.data, "haarcascades", "") + "haarcascade_frontalface_default.xml"
            clf = cv2_mod.CascadeClassifier(cascade_path)
            if not clf.empty():
                faces = clf.detectMultiScale(gray_frame, scaleFactor=1.2, minNeighbors=4, minSize=(24, 24))
                if len(faces) > 0:
                    x, y, fw, fh = max(faces, key=lambda b: b[2] * b[3])
                    return round(min(0.9, max(0.1, (x + fw * 0.5) / w)), 2)
        except Exception:
            pass
        edges = cv2_mod.Canny(gray_frame, 60, 180)
        col_energy = edges.sum(axis=0)
        total = float(col_energy.sum())
        if total > 0:
            xs = [i * float(col_energy[i]) for i in range(w)]
            return round(min(0.9, max(0.1, sum(xs) / (total * w))), 2)
        return 0.5

    @classmethod
    def _scan_video_signals(cls, path: Path) -> Tuple[float, List[Tuple[float, float, float]]]:
        import cv2
        import numpy as np

        cap = cv2.VideoCapture(str(path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_count = max(1.0, cap.get(cv2.CAP_PROP_FRAME_COUNT) or fps * 2.0)
        duration = round(frame_count / fps, 2)
        step = max(1, int(fps // 2))
        prev_gray = None
        samples: List[Tuple[float, float, float]] = []
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % step == 0:
                small = cv2.resize(frame, (160, 90))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                diff = float(np.mean(cv2.absdiff(gray, prev_gray))) if prev_gray is not None else 12.0
                fx = cls._estimate_focal_x(gray, cv2)
                samples.append((round(idx / fps, 2), diff, fx))
                prev_gray = gray
            idx += 1
        cap.release()
        return max(0.5, duration), samples

    @staticmethod
    def _sample_frame_bytes(path: Path, timestamp_sec: float) -> Optional[bytes]:
        try:
            import cv2
            cap = cv2.VideoCapture(str(path))
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(timestamp_sec * fps)))
            ok, frame = cap.read()
            cap.release()
            if ok and frame is not None:
                ok_enc, buf = cv2.imencode(".jpg", frame)
                if ok_enc:
                    return buf.tobytes()
        except Exception:
            pass
        return None

    @classmethod
    def detect_scenes_pyscenedetect(cls, video_path: str, threshold: float = 28.0) -> List[Tuple[float, float]]:
        """Uses PySceneDetect AdaptiveDetector when available, else deterministic OpenCV boundary cuts."""
        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        try:
            from scenedetect import SceneManager, open_video  # type: ignore
            from scenedetect.detectors import AdaptiveDetector  # type: ignore

            video = open_video(str(path))
            sm = SceneManager()
            sm.add_detector(AdaptiveDetector())
            sm.detect_scenes(video)
            scene_list = sm.get_scene_list()
            if scene_list:
                return [(round(s.get_seconds(), 2), round(e.get_seconds(), 2)) for s, e in scene_list]
        except Exception:
            pass

        duration, samples = cls._scan_video_signals(path)
        cuts = [0.0]
        for t, diff, _ in samples:
            if diff > threshold and (t - cuts[-1]) >= 1.5:
                cuts.append(t)
        cuts.append(duration)
        return [(round(cuts[i], 2), round(cuts[i + 1], 2)) for i in range(len(cuts) - 1) if cuts[i + 1] > cuts[i]]

    def audit_footage(self, video_path: str, tag_keyframes: bool = False) -> FootageAuditReport:
        """Audits raw video file for high-saliency hooks, shot cuts, and pacing dead-zones."""
        path = Path(video_path)
        if not path.exists():
            raise FileNotFoundError(f"Video file not found for audit: {video_path}")

        duration, samples = self._scan_video_signals(path)
        if not samples:
            samples = [(0.0, 12.0, 0.5), (round(duration * 0.5, 2), 14.0, 0.5)]

        # Group sampled points into shots cut when frame delta exceeds 22.0 or fixed window
        shots: List[ScoredMicroShot] = []
        dead_zones: List[DeadZone] = []
        start_t = 0.0
        bucket: List[Tuple[float, float, float]] = []

        for t, diff, fx in samples:
            bucket.append((t, diff, fx))
            is_cut = (diff > 28.0 and (t - start_t) >= 1.5) or (t == samples[-1][0])
            if is_cut:
                end_t = duration if t == samples[-1][0] else max(start_t + 0.5, t)
                avg_motion = sum(b[1] for b in bucket) / len(bucket)
                avg_fx = round(sum(b[2] for b in bucket) / len(bucket), 2)
                energy_score = min(10, max(2, int(round(avg_motion / 3.5)) + 3))
                summary = f"OpenCV motion energy {avg_motion:.1f}, focal_x={avg_fx}"
                if tag_keyframes:
                    from opengen.engines.motion.local_vision_tagger import LocalVisionTagger
                    frame_bytes = self._sample_frame_bytes(path, (start_t + end_t) * 0.5)
                    if frame_bytes:
                        cap_info = LocalVisionTagger.caption_frame(frame_bytes)
                        summary = f"{summary}; visual: {cap_info['caption']}"
                shots.append(ScoredMicroShot(
                    shot_id=f"shot_{len(shots)+1:03d}",
                    start_time=round(start_t, 2),
                    end_time=round(end_t, 2),
                    duration=round(max(0.4, end_t - start_t), 2),
                    hook_score=min(10, energy_score + (2 if start_t == 0.0 else 0)),
                    climax_score=energy_score,
                    energy_level="high" if energy_score >= 7 else ("medium" if energy_score >= 4 else "low"),
                    subject_category="product_demo" if abs(avg_fx - 0.5) > 0.08 else "talking_head",
                    action_summary=summary,
                    focal_center_x=avg_fx,
                ))
                if avg_motion < 2.0 and (end_t - start_t) >= 1.2:
                    dead_zones.append(DeadZone(
                        start_time=round(start_t, 2),
                        end_time=round(end_t, 2),
                        reason="Low visual motion density (<2.0 mean frame delta)",
                    ))
                start_t = end_t
                bucket = []

        ranked_hooks = sorted(shots, key=lambda s: s.hook_score, reverse=True)
        ranked_climax = sorted(shots, key=lambda s: s.climax_score, reverse=True)
        return FootageAuditReport(
            video_summary=f"OpenCV audit of {path.name}: {duration}s across {len(shots)} detected shot(s).",
            top_hook_candidates=ranked_hooks[:2],
            top_climax_candidates=ranked_climax[:2],
            dead_zones=dead_zones,
            shots=shots,
        )
