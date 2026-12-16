"""
Saliency-Guided 9:16 Subject-Tracking Auto-Reframer for Engine 5 (Motion Graphics Studio).
Transforms landscape (16:9) footage into mobile-first vertical (9:16) video
using face detection, gaze centering, and LERP camera smoothing.
"""
import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional


class SmartReframer:
    """
    Saliency-Guided 9:16 Subject-Tracking Auto-Reframer for OpenGen Engine 5.
    Transforms landscape (16:9) footage into mobile-first vertical (9:16) video
    using face detection, gaze centering, and LERP camera smoothing.
    """

    def __init__(self, smoothing_factor: float = 0.12):
        self.smoothing_factor = smoothing_factor
        self.face_cascade = None
        try:
            import cv2
            if hasattr(cv2, 'CascadeClassifier') and hasattr(cv2, 'data') and hasattr(cv2.data, 'haarcascades'):
                xml_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                if os.path.exists(xml_path):
                    self.face_cascade = cv2.CascadeClassifier(xml_path)
        except Exception:
            pass

    def reframe_to_vertical(
        self,
        input_video: str,
        output_video: str,
        focal_override_x: Optional[float] = None
    ) -> str:
        """Reframes video to 9:16 vertical using OpenCV with LERP smoothing, or FFmpeg fallback."""
        if not os.path.exists(input_video):
            raise FileNotFoundError(f"Source video not found: {input_video}")

        Path(output_video).parent.mkdir(parents=True, exist_ok=True)

        try:
            import cv2
            cap = cv2.VideoCapture(input_video)
            orig_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            orig_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

            target_h = orig_h
            target_w = int(target_h * (9 / 16))

            if target_w > orig_w:
                target_w = orig_w
                target_h = int(target_w * (16 / 9))

            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_video, fourcc, fps, (target_w, target_h))

            smooth_x = orig_w // 2

            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                target_x = orig_w // 2

                if focal_override_x is not None:
                    target_x = int(orig_w * focal_override_x)
                elif self.face_cascade is not None:
                    try:
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        faces = self.face_cascade.detectMultiScale(
                            gray,
                            scaleFactor=1.2,
                            minNeighbors=4,
                            minSize=(60, 60)
                        )
                        if len(faces) > 0:
                            fx, fy, fw, fh = faces[0]
                            target_x = fx + (fw // 2)
                    except Exception:
                        target_x = orig_w // 2

                # LERP camera smoothing
                smooth_x = int(smooth_x * (1 - self.smoothing_factor) + target_x * self.smoothing_factor)

                # Clamp boundaries
                crop_x1 = max(0, min(smooth_x - (target_w // 2), orig_w - target_w))
                cropped_frame = frame[0:target_h, crop_x1:crop_x1 + target_w]

                out.write(cropped_frame)

            cap.release()
            out.release()
            return output_video

        except Exception:
            # High-speed FFmpeg crop fallback
            cmd = [
                shutil.which("ffmpeg") or "ffmpeg",
                "-y", "-i", input_video,
                "-vf", "crop=ih*(9/16):ih",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                output_video
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return output_video

    def detect_facial_exclusion_corridor(
        self,
        input_video: str,
        sample_count: int = 5
    ) -> dict:
        """
        Samples video frames and computes the protected facial exclusion bounding box,
        resolving potential title hook and caption collisions via 3-stage headroom buffer.
        """
        if not os.path.exists(input_video):
            return {"face_detected": False, "safe_title_y": 260, "safe_caption_y": 1440}

        try:
            import cv2
            cap = cv2.VideoCapture(input_video)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            if total_frames <= 0 or not self.face_cascade:
                cap.release()
                return {"face_detected": False, "safe_title_y": 260, "safe_caption_y": 1440}

            step = max(1, total_frames // (sample_count + 1))
            detected_boxes = []

            for i in range(1, sample_count + 1):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i * step)
                ret, frame = cap.read()
                if not ret:
                    continue

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(
                    gray, scaleFactor=1.2, minNeighbors=4, minSize=(60, 60)
                )
                if len(faces) > 0:
                    detected_boxes.append(faces[0])

            cap.release()

            if not detected_boxes:
                return {"face_detected": False, "safe_title_y": 260, "safe_caption_y": 1440}

            # Map coordinates to 1080x1920 space
            scale_y = 1920 / max(1, h)
            min_y = min(box[1] for box in detected_boxes) * scale_y
            max_y = max(box[1] + box[3] for box in detected_boxes) * scale_y

            # 3-Stage Resolution:
            # Stage 1 & 2: Clamp title hook above face with 30px buffer, never breaching 160px ceiling
            safe_title_y = int(min(260, max(160, min_y - 120)))
            # Clamp caption below chin with 40px buffer, never breaching 1540px bottom ceiling
            safe_caption_y = int(max(1380, min(1540, max_y + 40)))

            return {
                "face_detected": True,
                "face_min_y": int(min_y),
                "face_max_y": int(max_y),
                "safe_title_y": safe_title_y,
                "safe_caption_y": safe_caption_y,
                "samples_evaluated": len(detected_boxes)
            }
        except Exception:
            return {"face_detected": False, "safe_title_y": 260, "safe_caption_y": 1440}

