"""
Postiz Social Media Publishing Client for Engine 6.
Connects to Postiz REST API to schedule posts across Instagram Reels,
TikTok, and YouTube Shorts. Operates in simulated mode if credentials are unset.
"""
import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class PostizPublisher:
    """Publishes and schedules vertical reels across social platforms via Postiz API."""

    def __init__(
        self,
        api_url: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        self.api_url = api_url or os.environ.get("POSTIZ_API_URL")
        self.api_key = api_key or os.environ.get("POSTIZ_API_KEY")

    @property
    def is_configured(self) -> bool:
        return bool(self.api_url and self.api_key)

    def schedule_post(
        self,
        video_path: str,
        caption: str,
        platforms: Optional[List[str]] = None,
        scheduled_time: Optional[str] = None,
        allow_dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Schedules a video post via Postiz, returning simulated telemetry if credentials are unset."""
        target_platforms = platforms or ["instagram", "tiktok", "youtube_shorts"]
        vpath = Path(video_path).resolve()
        if not vpath.exists():
            raise FileNotFoundError(f"Video file to publish not found: {video_path}")

        if not self.is_configured:
            if not allow_dry_run:
                raise RuntimeError("Postiz credentials not configured (set POSTIZ_API_URL and POSTIZ_API_KEY).")
            logger.warning(f"[Postiz Dry-Run] Credentials unset; simulated schedule for {vpath.name} (NOT uploaded)")
            return {
                "success": True,
                "simulated": True,
                "warning": "Credentials not configured; post was NOT uploaded.",
                "mode": "simulated",
                "video": str(vpath),
                "platforms": target_platforms,
                "scheduled_time": scheduled_time or "immediate",
                "caption_preview": caption[:60] + "..." if len(caption) > 60 else caption,
                "post_id": f"sim_post_{vpath.stem}",
            }

        # Actual API call when configured
        import httpx
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "filePath": str(vpath),
            "caption": caption,
            "platforms": target_platforms,
            "scheduledAt": scheduled_time
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(f"{self.api_url}/api/v1/posts", json=payload, headers=headers)
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            logger.error(f"Postiz API publishing failed: {e}")
            raise
