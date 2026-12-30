"""
Pydantic Models and Data Schemas for OpenGen Engine 6 (Social Media Studio).
Defines contracts for Tweet cards, staged reels, batch manifests, split screen specs,
safe zone tutorial specs, and 13-format story beat plans.
"""
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class SocialPlatform(str, Enum):
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    YOUTUBE_SHORTS = "youtube_shorts"


class ReelStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PUBLISHED = "PUBLISHED"


class TweetCardMetadata(BaseModel):
    display_name: str = Field(default="Ss chandra", description="Author display name")
    handle: str = Field(default="@sschandra1509", description="Twitter / X account handle")
    avatar_path: Optional[str] = Field(default=None, description="Path to author circular avatar image")
    hook_line_1: str = Field(default="The entry of", description="First line of viral aura hook")
    hook_line_2: str = Field(default="John smith was aura ♾️", description="Second line of viral aura hook")
    timestamp: str = Field(default="12:00 PM · May 1, 2025", description="Formatted tweet timestamp")
    retweets_count: str = Field(default="315", description="Social proof retweets metric")
    quote_tweets_count: str = Field(default="124", description="Social proof quote tweets metric")
    likes_count: str = Field(default="1.4K", description="Social proof likes count")


class StoryBeat(BaseModel):
    timestamp_start: float = Field(..., description="Beat start offset in seconds")
    timestamp_end: float = Field(..., description="Beat end offset in seconds")
    phase_name: str = Field(..., description="Narrative phase name (e.g., origin, struggle, epiphany)")
    spoken_hook: str = Field(..., description="Narration or hook text spoken in beat")
    visual_cue: str = Field(..., description="Visual scene directive or screen action")
    foley_cue: Optional[str] = Field(default=None, description="SFX cue name")
    overlay_directive: Optional[str] = Field(default=None, description="Overlay banner/pill/box directive")
    punch_in: bool = Field(default=False, description="Whether camera punches in for emphasis")


class ReelScriptIR(BaseModel):
    format_type: str = Field(..., description="One of the 13 short-form format identifiers")
    hero_bucket: str = Field(..., description="Storytelling, Application, or Tactical Education")
    topic: str = Field(..., description="Subject or character topic")
    target_duration: float = Field(default=29.7, description="Target duration in seconds")
    beats: List[StoryBeat] = Field(default_factory=list, description="Ordered timeline story beats")
    full_caption: str = Field(default="", description="Instagram / TikTok caption copy")
    hashtags: List[str] = Field(default_factory=list, description="Optimized hashtags")


class StagedReelIR(BaseModel):
    id: str = Field(..., description="Unique reel identifier (e.g., reel_01)")
    character_name: str = Field(..., description="Primary subject or anime character")
    format_type: str = Field(..., description="13-format identifier")
    stack_score: float = Field(..., description="Kane 2x2 Effort Era stack score (0.0 - 10.0)")
    video_path: str = Field(..., description="Absolute path to rendered 1080x1920 MP4 file")
    thumbnail_path: str = Field(..., description="Absolute path to 1-frame JPG preview thumbnail")
    music_used: str = Field(..., description="Filename or ID of audio track synced")
    duration_seconds: float = Field(default=29.7, description="Duration of rendered video in seconds")
    status: str = Field(default="PENDING_REVIEW", description="PENDING_REVIEW, APPROVED, REJECTED, PUBLISHED")
    caption: Optional[str] = Field(default=None, description="Full caption including hashtags")
    scheduled_time: Optional[str] = Field(default=None, description="Target scheduled upload timestamp")
    layout_type: str = Field(default="tweet_aura", description="tweet_aura, safezone_tutorial, split_screen_3tier")


class BatchManifest(BaseModel):
    batch_id: str = Field(..., description="Unique batch production ID")
    created_at: str = Field(..., description="ISO 8601 creation timestamp")
    total_reels: int = Field(..., description="Total count of staged reels in batch")
    staging_directory: str = Field(..., description="Path to folder containing staged media")
    reels: List[StagedReelIR] = Field(default_factory=list, description="Manifest of all staged reels")


class SplitScreenReelSpec(BaseModel):
    top_video_path: str = Field(..., description="Path to top ambient layer video")
    middle_video_path: str = Field(..., description="Path to middle focus/tweet climax clip")
    bottom_video_path: str = Field(..., description="Path to bottom b-roll/lo-fi loop clip")
    cta_banner_text: str = Field(default="Name in comment", description="High-contrast callout banner text")
    tweet_meta: Optional[TweetCardMetadata] = Field(default=None, description="Optional embedded tweet card")


class SafeZoneReelSpec(BaseModel):
    speaker_video_path: str = Field(..., description="Path to central talking-head raw video")
    title_hook_text: str = Field(default="SAFE ZONE SECRET", description="Upper yellow rounded pill title text")
    word_segments: List[Dict[str, Any]] = Field(default_factory=list, description="Word-level timestamped transcript")
    duration_seconds: float = Field(default=29.7, description="Duration in seconds")


class VisualFormatType(str, Enum):
    HUMAN_EDUCATIONAL = "human_educational"       # Master Prompt: Yellow hooks, kinetic pills, safe overlays
    CODE_VELOCITY = "code_velocity"               # Monospace, code diffs, terminal typing
    METRIC_EXPLAINER = "metric_explainer"         # KPI rolling counters, charts, callouts
    SAAS_FEATURE_BLITZ = "saas_feature_blitz"     # Screen pans, isometric UI popouts
    DOCUMENTARY_BROLL = "documentary_broll"       # Paper tear, collage, archival zooms
    SPLIT_COMPARISON = "split_comparison"         # 50/50 vertical or top-bottom reaction
    TWEET_AURA = "tweet_aura"                     # 3-tier Twitter card with verified badge
    MAP_RECAP_3D = "map_recap_3d"                 # 3D real DEM/OSM map + upright photo field (music-only optional)


class PillStyleSpec(BaseModel):
    fill_color: str = Field(default="#FFDE00", description="Hex fill color for rounded pill")
    text_color: str = Field(default="#111827", description="Hex contrast font color")
    corner_radius: int = Field(default=40, description="Corner rounding radius in pixels")
    padding_x: int = Field(default=40, description="Horizontal text padding in pixels")
    padding_y: int = Field(default=16, description="Vertical text padding in pixels")
    font_size: int = Field(default=46, description="Font point size")
    font_family: str = Field(default="Inter", description="Font family name")
    drop_shadow: bool = Field(default=True, description="Whether to render subtle 12% ambient shadow")
    border_color: Optional[str] = Field(default=None, description="Optional stroke border color")
    border_width: int = Field(default=0, description="Stroke border width in pixels")


class OverlaySpec(BaseModel):
    type: str = Field(..., description="safe_zone_box, danger_zone, dashed_line, highlight_band, custom")
    color: str = Field(default="#22C55E", description="Hex color value")
    opacity: float = Field(default=0.22, description="Alpha transparency (0.0 to 1.0)")
    bounding_box: List[int] = Field(..., description="[x, y, width, height] in 1080x1920 space")
    start_time: float = Field(..., description="Start timestamp in seconds")
    end_time: float = Field(..., description="End timestamp in seconds")
    fade_duration: float = Field(default=0.25, description="Alpha crossfade in/out duration in seconds")
    style: str = Field(default="solid", description="solid, dashed, or pill")
    border_width: int = Field(default=0, description="Border outline width")
    border_color: Optional[str] = Field(default=None, description="Border outline color")


class KineticWordToken(BaseModel):
    word: str = Field(..., description="Spoken word token")
    start: float = Field(..., description="Start timestamp in seconds")
    end: float = Field(..., description="End timestamp in seconds")
    confidence: float = Field(default=1.0, description="ASR alignment confidence score")
    acoustic_stress: float = Field(default=0.5, description="Acoustic pitch/volume stress (0.0 - 1.0)")
    is_highlighted: bool = Field(default=False, description="Whether to render with rounded yellow pill")
    custom_pill: Optional[PillStyleSpec] = Field(default=None, description="Optional custom pill style override")


class VideoProjectIR(BaseModel):
    schema_version: str = Field(default="1.2.0", description="OpenGen Video Project IR version")
    project_id: str = Field(..., description="Unique video project identifier")
    format_type: VisualFormatType = Field(default=VisualFormatType.HUMAN_EDUCATIONAL, description="Visual format archetype")
    aspect_ratio: str = Field(default="9:16", description="Target aspect ratio")
    duration: float = Field(default=29.7, description="Target total duration in seconds")
    fps: int = Field(default=30, description="Frame rate")
    title_hook: Optional[str] = Field(default=None, description="Upper title hook text")
    title_pill_style: PillStyleSpec = Field(default_factory=PillStyleSpec, description="Styling for title hook pill")
    word_tokens: List[KineticWordToken] = Field(default_factory=list, description="Word-level aligned subtitle tokens")
    overlays: List[OverlaySpec] = Field(default_factory=list, description="Procedural visual overlays")
    face_exclusion_zone: Optional[List[int]] = Field(default=None, description="[x, y, w, h] protected speaker face box")
    punch_in_cues: List[Dict[str, Any]] = Field(default_factory=list, description="Timed digital punch-in cues")
    audio_mastering: Dict[str, Any] = Field(default_factory=lambda: {
        "target_lufs": -14.0,
        "true_peak": -1.0,
        "high_pass_hz": 80.0
    }, description="Broadcast EBU R128 audio mastering parameters")

