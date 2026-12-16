"""
Human-in-the-Loop Review Gate for Engine 6 (Social Media Studio).
Enforces the Review Invariant:
No video may be uploaded or scheduled until explicitly marked as APPROVED.
Provides review listing, selective approval, single-reel regeneration,
and gated publishing dispatch.
"""
from pathlib import Path
from typing import List, Dict, Any, Optional
import json
import logging

from opengen.engines.social.models import StagedReelIR, BatchManifest, TweetCardMetadata

logger = logging.getLogger(__name__)


class ReviewGate:
    """Manages human review lifecycle and enforces zero-upload policy for unapproved reels."""

    def __init__(self, manifest_path: str):
        self.manifest_file = Path(manifest_path).resolve()
        if not self.manifest_file.exists():
            raise FileNotFoundError(f"Manifest file not found: {manifest_path}")

        raw_data = json.loads(self.manifest_file.read_text(encoding="utf-8"))
        if isinstance(raw_data, list):
            self.manifest_obj = BatchManifest(
                batch_id=f"batch_{self.manifest_file.parent.name}",
                created_at="now",
                total_reels=len(raw_data),
                staging_directory=str(self.manifest_file.parent),
                reels=[StagedReelIR(**item) for item in raw_data]
            )
        else:
            self.manifest_obj = BatchManifest(**raw_data)

    def get_summary(self) -> List[Dict[str, Any]]:
        """Returns structured summaries of all staged reels with clickable file:/// URLs."""
        summaries = []
        for r in self.manifest_obj.reels:
            clean_video_url = f"file:///{Path(r.video_path).resolve()}".replace("\\", "/")
            clean_thumb_url = f"file:///{Path(r.thumbnail_path).resolve()}".replace("\\", "/")
            summaries.append({
                "id": r.id,
                "character": r.character_name,
                "format": r.format_type,
                "stack_score": r.stack_score,
                "duration": r.duration_seconds,
                "status": r.status,
                "video_url": clean_video_url,
                "thumbnail_url": clean_thumb_url,
                "caption": r.caption
            })
        return summaries

    def approve(self, reel_ids: Optional[List[str]] = None) -> List[str]:
        """Marks specified or all reels as APPROVED."""
        target_ids = set(reel_ids) if reel_ids else {r.id for r in self.manifest_obj.reels}
        approved = []

        for r in self.manifest_obj.reels:
            if r.id in target_ids:
                r.status = "APPROVED"
                approved.append(r.id)

        self._save()
        logger.info(f"Approved {len(approved)} reel(s): {approved}")
        return approved

    def reject(self, reel_ids: List[str]) -> List[str]:
        """Marks specified reels as REJECTED."""
        target_ids = set(reel_ids)
        rejected = []

        for r in self.manifest_obj.reels:
            if r.id in target_ids:
                r.status = "REJECTED"
                rejected.append(r.id)

        self._save()
        logger.info(f"Rejected {len(rejected)} reel(s): {rejected}")
        return rejected

    def regenerate(self, reel_id: str, new_hook_1: str, new_hook_2: str) -> Optional[StagedReelIR]:
        """
        Re-compiles a single reel with updated copy and resets status to PENDING_REVIEW.
        """
        target_reel = next((r for r in self.manifest_obj.reels if r.id == reel_id), None)
        if not target_reel:
            raise KeyError(f"Reel '{reel_id}' not found in manifest.")

        from opengen.engines.social.tweet_reel_factory import TweetReelCompositor
        compositor = TweetReelCompositor()

        tweet_meta = TweetCardMetadata(
            hook_line_1=new_hook_1,
            hook_line_2=new_hook_2
        )

        # Re-render reel
        compositor.render_reel(
            video_clip_path=target_reel.video_path,
            music_track_path=None,
            tweet_meta=tweet_meta,
            output_mp4_path=target_reel.video_path,
            duration=target_reel.duration_seconds
        )

        target_reel.status = "PENDING_REVIEW"
        target_reel.caption = f"{new_hook_1} {new_hook_2}\n\nRate this entrance 1-10 in comments! 👇\n#anime #aura #viral"
        self._save()

        logger.info(f"Regenerated reel {reel_id} with new hooks: '{new_hook_1}' / '{new_hook_2}'. Status reset to PENDING_REVIEW.")
        return target_reel

    def publish_approved(self, publisher_client=None) -> Dict[str, Any]:
        """
        Publishes only reels that are explicitly marked as APPROVED.
        Enforces Review Invariant: zero action on PENDING_REVIEW or REJECTED reels.
        """
        approved_reels = [r for r in self.manifest_obj.reels if r.status == "APPROVED"]
        pending_reels = [r for r in self.manifest_obj.reels if r.status == "PENDING_REVIEW"]

        if not approved_reels:
            logger.warning(f"Publish blocked: 0 reels approved. {len(pending_reels)} reels are PENDING_REVIEW.")
            return {
                "status": "BLOCKED_PENDING_REVIEW",
                "published_count": 0,
                "pending_count": len(pending_reels),
                "message": "Review Invariant Enforced: No reels may be published while in PENDING_REVIEW status."
            }

        published_results = {}
        for r in approved_reels:
            caption = r.caption or f"{r.character_name} Aura Entrance #anime #aura #viral"
            if publisher_client:
                res = publisher_client.schedule_post(
                    video_path=r.video_path,
                    caption=caption,
                    platforms=["instagram", "tiktok", "youtube_shorts"]
                )
                r.status = "PUBLISHED"
                published_results[r.id] = res
            else:
                r.status = "PUBLISHED"
                published_results[r.id] = {
                    "simulated": True,
                    "platforms": ["instagram", "tiktok", "youtube_shorts"],
                    "status": "SCHEDULED_LIVE"
                }

        self._save()
        return {
            "status": "SUCCESS",
            "published_count": len(approved_reels),
            "pending_count": len(pending_reels),
            "details": published_results
        }

    def _save(self):
        """Persists updated manifest back to disk."""
        self.manifest_file.write_text(self.manifest_obj.model_dump_json(indent=2), encoding="utf-8")
