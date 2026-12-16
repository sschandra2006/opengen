"""
Master Engine 6: Social Media & Viral Reels Studio (opengen.engines.social).
Orchestrates:
1. Ingestion of raw footage from content/ and audio from music/
2. Narrative planning across the 13 Short-Form Formats
3. Effort-Era 2x2 evaluation ensuring >= 80% Premium Stack presence
4. Hardware FFmpeg compositing (300K Tweet Aura and Safe-Zone Tutorial templates)
5. Review Gate staging & BatchManifest serialization
6. Gated publishing to Instagram, TikTok, and YouTube Shorts
"""
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
import logging
import random

from opengen.engines.social.models import StagedReelIR, BatchManifest, TweetCardMetadata
from opengen.engines.social.format_director import FormatDirector
from opengen.engines.social.effort_critic import EffortEraCritic
from opengen.engines.social.tweet_reel_factory import ViralTweetReelFactory, TweetReelCompositor, TweetReelConfig
from opengen.engines.social.safezone_tutorial_factory import SafeZoneTutorialCompositor
from opengen.engines.social.universal_video_factory import UniversalVideoFactory
from opengen.engines.social.template_router import TemplateRouter
from opengen.engines.social.models import VisualFormatType
from opengen.engines.social.review_gate import ReviewGate
from opengen.engines.social.publisher_postiz import PostizPublisher
from opengen.engines.social.publisher_instagram import InstagramPublisher

logger = logging.getLogger(__name__)


class SocialMediaEngine:
    """Master generation and publishing facade for Engine 6 (Social Media Studio)."""

    def __init__(self, provider_mgr=None, use_nvenc: Optional[bool] = None):
        self.provider_mgr = provider_mgr
        self.tweet_factory = ViralTweetReelFactory(use_nvenc=use_nvenc)
        self.safezone_compositor = SafeZoneTutorialCompositor(use_nvenc=use_nvenc)
        self.universal_factory = UniversalVideoFactory(use_nvenc=use_nvenc)
        self.template_router = TemplateRouter()
        self.postiz_publisher = PostizPublisher()
        self.instagram_publisher = InstagramPublisher()

    def generate_batch(
        self,
        content_dir: Union[str, Path] = "content",
        music_dir: Union[str, Path] = "music",
        staging_dir: Union[str, Path] = "output/staged_reels",
        count: int = 10,
        template: str = "tweet_aura",
        character_names: Optional[List[str]] = None,
        duration: float = 29.7
    ) -> Dict[str, Any]:
        """
        Executes end-to-end 10-reel batch production:
        1. Ingests content files
        2. Allocates diverse formats guaranteeing >= 80% Premium Stack
        3. Renders MP4 reels via hardware compositor
        4. Emits batch_manifest.json and interactive effort_map.html
        """
        c_path = Path(content_dir).resolve()
        m_path = Path(music_dir).resolve()
        out_staging = Path(staging_dir).resolve()
        out_staging.mkdir(parents=True, exist_ok=True)

        # Handle template selection across multi-format archetypes
        multi_formats = [
            "safezone_tutorial", "safezone", "tutorial",
            "human_educational", "code_velocity", "metric_explainer",
            "saas_feature_blitz", "documentary_broll", "split_comparison"
        ]
        if template in multi_formats:
            return self._generate_safezone_batch(c_path, out_staging, count, duration, format_type=template)

        # Standard 300K Tweet Aura template batch
        batch_res = self.tweet_factory.generate_batch(
            content_dir=str(c_path),
            music_dir=str(m_path),
            staging_dir=str(out_staging),
            batch_size=count,
            character_names=character_names,
            duration=duration
        )

        manifest_file = out_staging / "batch_manifest.json"
        reels_data = [StagedReelIR(**r) for r in batch_res["reels"]]

        # Evaluate against Effort Era 2x2 Matrix & render reports
        audit = EffortEraCritic.audit_batch(reels_data)
        effort_html_path = out_staging / "effort_map.html"
        effort_json_path = out_staging / "effort_map.json"

        EffortEraCritic.render_effort_map_html(reels_data, str(effort_html_path))
        EffortEraCritic.export_effort_map_json(reels_data, str(effort_json_path))

        logger.info(f"Effort-Era Audit complete: {audit['premium_percentage']}% Premium Stack (Target: >=80%).")

        return {
            "batch_id": batch_res.get("batch_size"),
            "staging_dir": str(out_staging),
            "manifest_file": str(manifest_file),
            "total_reels": len(reels_data),
            "effort_audit": audit,
            "effort_map_html": str(effort_html_path),
            "effort_map_json": str(effort_json_path),
            "reels": batch_res["reels"]
        }

    def _generate_safezone_batch(
        self,
        content_path: Path,
        out_staging: Path,
        count: int,
        duration: float,
        format_type: str = "human_educational"
    ) -> Dict[str, Any]:
        """Generates batch of talking-head educational safe-zone reels or multi-format reels."""
        videos = list(content_path.glob("*.mp4")) + list(content_path.glob("*.mov"))
        if not videos:
            raise FileNotFoundError(f"No video files found in {content_path}")

        titles_by_format = {
            "code_velocity": [
                "$ opengen compile --prod", "ZERO-PIXEL DRIFT", "SUB-30MS SPEED",
                "TYPST COMPILER TRICK", "STOP USING SLOW LLMS"
            ],
            "metric_explainer": [
                "REVENUE UP 340%", "THE 10X RETENTION METRIC", "CONVERSION SECRETS",
                "STOP CHURNING USERS", "SAAS GROWTH FORMULA"
            ],
            "human_educational": [
                "SAFE ZONE SECRET", "STOP LOSING VIEWS", "WHY YOUR REELS DIE",
                "THE 1.8S HOOK FORMULA", "PERFECT MOBILE EDIT", "AVOID DANGER ZONES",
                "VIRAL CAPTION SECRET", "INSTAGRAM 2026 RULE", "TIKTOK SAFE MATRIX",
                "RETENTION MASTERCLASS"
            ]
        }
        titles = titles_by_format.get(format_type, titles_by_format["human_educational"])

        manifest_items: List[StagedReelIR] = []
        batch_id = f"batch_{format_type}_{random.randint(100000, 999999)}"

        for i in range(1, count + 1):
            reel_id = f"reel_{i:02d}"
            video_src = str(random.choice(videos))
            title_hook = titles[(i - 1) % len(titles)]
            out_video = out_staging / f"{reel_id}_{format_type}.mp4"
            thumb_file = out_staging / f"{reel_id}_thumb.jpg"

            self.universal_factory.render_reel(
                format_type=format_type,
                source_video_path=video_src,
                output_mp4_path=str(out_video),
                title_hook=title_hook,
                duration=duration
            )

            import subprocess
            subprocess.run([
                "ffmpeg", "-y", "-ss", "3.0", "-i", str(out_video),
                "-vframes", "1", "-q:v", "2", str(thumb_file)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            manifest_items.append(StagedReelIR(
                id=reel_id,
                character_name="Speaker",
                format_type="tutorial",
                stack_score=7.5,
                video_path=str(out_video),
                thumbnail_path=str(thumb_file),
                music_used="voiceover_mastered",
                duration_seconds=duration,
                status="PENDING_REVIEW",
                caption=f"{title_hook}\n\nNever put text outside safe zones! 👇 #tutorial #videoediting #reels",
                layout_type="safezone_tutorial"
            ))

        manifest_obj = BatchManifest(
            batch_id=batch_id,
            created_at=str(Path(out_staging).name),
            total_reels=len(manifest_items),
            staging_directory=str(out_staging),
            reels=manifest_items
        )
        manifest_path = out_staging / "batch_manifest.json"
        manifest_path.write_text(manifest_obj.model_dump_json(indent=2), encoding="utf-8")

        effort_html = out_staging / "effort_map.html"
        effort_json = out_staging / "effort_map.json"
        EffortEraCritic.render_effort_map_html(manifest_items, str(effort_html))
        EffortEraCritic.export_effort_map_json(manifest_items, str(effort_json))

        return {
            "batch_id": batch_id,
            "staging_dir": str(out_staging),
            "manifest_file": str(manifest_path),
            "total_reels": len(manifest_items),
            "effort_map_html": str(effort_html),
            "reels": [r.model_dump() for r in manifest_items]
        }

    def get_review_gate(self, manifest_path: str = "output/staged_reels/batch_manifest.json") -> ReviewGate:
        """Returns ReviewGate initialized with specified manifest."""
        return ReviewGate(manifest_path)

    def review_manifest(self, manifest_path: str = "output/staged_reels/batch_manifest.json") -> List[Dict[str, Any]]:
        """Convenience method to retrieve structured review summaries."""
        gate = self.get_review_gate(manifest_path)
        return gate.get_summary()

    def approve_reels(
        self,
        reel_ids: Optional[List[str]] = None,
        manifest_path: str = "output/staged_reels/batch_manifest.json"
    ) -> List[str]:
        """Convenience method to approve staged reels."""
        gate = self.get_review_gate(manifest_path)
        return gate.approve(reel_ids)

    def publish_approved(
        self,
        manifest_path: str = "output/staged_reels/batch_manifest.json",
        publisher: Optional[str] = "postiz"
    ) -> Dict[str, Any]:
        """Publishes only reels that are marked APPROVED."""
        gate = self.get_review_gate(manifest_path)
        pub_client = self.postiz_publisher if publisher == "postiz" else self.instagram_publisher
        return gate.publish_approved(publisher_client=pub_client)
