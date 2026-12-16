"""
OpenGen Engine 6: Social Media Studio (opengen.engines.social).
Exposes data models, 13 Short-Form Formats director, Kane Effort-Era critic,
dual-stream FFmpeg video compositors, human review gate, and publishing clients.
"""
from opengen.engines.social.models import (
    SocialPlatform,
    ReelStatus,
    TweetCardMetadata,
    StoryBeat,
    ReelScriptIR,
    StagedReelIR,
    BatchManifest,
    SplitScreenReelSpec,
    SafeZoneReelSpec
)
from opengen.engines.social.format_director import (
    FormatDirector,
    FORMAT_SPECIFICATIONS,
    HERO_BUCKET_STORYTELLING,
    HERO_BUCKET_APPLICATION,
    HERO_BUCKET_TACTICAL_EDUCATION
)
from opengen.engines.social.effort_critic import (
    EffortEraCritic,
    QUADRANT_CROWDED_CORNER,
    QUADRANT_CARRIED_BY_EDIT,
    QUADRANT_CARRIED_BY_RESEARCH,
    QUADRANT_PREMIUM_STACK
)
from opengen.engines.social.tweet_reel_factory import (
    TweetReelCompositor,
    ViralTweetReelFactory,
    TweetReelConfig
)
from opengen.engines.social.safezone_tutorial_factory import (
    SafeZoneTutorialCompositor
)
from opengen.engines.social.review_gate import ReviewGate
from opengen.engines.social.publisher_postiz import PostizPublisher
from opengen.engines.social.publisher_instagram import InstagramPublisher
from opengen.engines.social.engine import SocialMediaEngine

__all__ = [
    "SocialPlatform",
    "ReelStatus",
    "TweetCardMetadata",
    "StoryBeat",
    "ReelScriptIR",
    "StagedReelIR",
    "BatchManifest",
    "SplitScreenReelSpec",
    "SafeZoneReelSpec",
    "FormatDirector",
    "FORMAT_SPECIFICATIONS",
    "HERO_BUCKET_STORYTELLING",
    "HERO_BUCKET_APPLICATION",
    "HERO_BUCKET_TACTICAL_EDUCATION",
    "EffortEraCritic",
    "QUADRANT_CROWDED_CORNER",
    "QUADRANT_CARRIED_BY_EDIT",
    "QUADRANT_CARRIED_BY_RESEARCH",
    "QUADRANT_PREMIUM_STACK",
    "TweetReelCompositor",
    "ViralTweetReelFactory",
    "TweetReelConfig",
    "SafeZoneTutorialCompositor",
    "ReviewGate",
    "PostizPublisher",
    "InstagramPublisher",
    "SocialMediaEngine"
]
