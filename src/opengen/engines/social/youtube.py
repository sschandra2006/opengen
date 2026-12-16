"""
YouTube Shorts Publisher & Preflight Quality Gate for Engine 6 (Social Studio).
Validates rendered MP4 bitrate/resolution/FPS via ffprobe and optionally publishes
to YouTube Data API v3 using lazy Google OAuth dependencies.
"""
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any, Dict, Optional
from pydantic import BaseModel


class YouTubeCredentials(BaseModel):
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    handle: str = "@opengen"


class YouTubeShortsPublisher:
    """Validates and publishes vertical 9:16 videos to YouTube Shorts."""

    UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
    TOKEN_URI = "https://oauth2.googleapis.com/token"

    @staticmethod
    def probe_video_quality(video_path: str) -> Dict[str, Any]:
        v_path = Path(video_path).resolve()
        if not v_path.exists():
            raise FileNotFoundError(f"Video file not found: {v_path}")
        ffprobe_bin = shutil.which("ffprobe") or "ffprobe"
        res = subprocess.run(
            [ffprobe_bin, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(v_path)],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
        )
        data = json.loads(res.stdout or "{}")
        streams = data.get("streams", [])
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if not v_stream:
            raise ValueError(f"No video stream found in {v_path.name}")

        r_fps = v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0/1"
        num, _, den = str(r_fps).partition("/")
        fps = float(num) / max(1.0, float(den or 1.0)) if den else float(num or 0.0)
        return {
            "width": int(v_stream.get("width") or 0),
            "height": int(v_stream.get("height") or 0),
            "fps": round(fps, 2),
            "codec": v_stream.get("codec_name"),
            "video_bitrate_bps": int(v_stream.get("bit_rate") or (data.get("format") or {}).get("bit_rate") or 0),
            "has_audio": a_stream is not None,
            "duration_sec": float((data.get("format") or {}).get("duration") or 0.0),
        }

    @classmethod
    def validate_video_quality(
        cls,
        video_path: str,
        min_width: int = 720,
        min_height: int = 1280,
        min_fps: float = 24.0,
        min_video_bitrate_bps: int = 1_000_000,
    ) -> Dict[str, Any]:
        info = cls.probe_video_quality(video_path)
        errors = []
        if info["width"] < min_width or info["height"] < min_height:
            errors.append(f"resolution {info['width']}x{info['height']} < {min_width}x{min_height}")
        if info["fps"] < min_fps:
            errors.append(f"fps {info['fps']} < {min_fps}")
        if info["video_bitrate_bps"] < min_video_bitrate_bps:
            errors.append(f"bitrate {info['video_bitrate_bps']} < {min_video_bitrate_bps}")
        if not info["has_audio"]:
            errors.append("missing audio stream")
        if errors:
            raise ValueError(f"Low-quality video blocked ({Path(video_path).name}): {'; '.join(errors)}")
        return info

    def publish(
        self,
        video_path: str,
        caption: str,
        credentials: YouTubeCredentials,
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        v_path = Path(video_path).resolve()
        if not v_path.exists():
            raise FileNotFoundError(f"Video file not found: {v_path}")
        if not (credentials.access_token or credentials.refresh_token):
            raise ValueError(f"YouTube account {credentials.handle} is missing OAuth tokens.")

        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        creds = Credentials(
            token=credentials.access_token,
            refresh_token=credentials.refresh_token,
            token_uri=self.TOKEN_URI,
            client_id=credentials.client_id,
            client_secret=credentials.client_secret,
            scopes=[self.UPLOAD_SCOPE],
        )
        if not creds.valid and creds.refresh_token and creds.client_id and creds.client_secret:
            creds.refresh(Request())

        opts = options or {}
        youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
        is_short = bool(opts.get("is_short", True))
        title = (opts.get("title") or caption.splitlines()[0] or v_path.stem).strip()
        if is_short and "#shorts" not in title.lower():
            title = f"{title[:92]} #Shorts".strip()
        body = {
            "snippet": {"title": title[:100], "description": caption[:5000], "categoryId": str(opts.get("category_id", "22"))},
            "status": {"privacyStatus": opts.get("privacy_status", "private"), "containsSyntheticMedia": True},
        }
        media = MediaFileUpload(str(v_path), mimetype="video/mp4", chunksize=5 * 1024 * 1024, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        while response is None:
            _, response = request.next_chunk()
        return {"status": "SUCCESS", "video_id": response["id"], "account_handle": credentials.handle, "video_path": str(v_path)}
