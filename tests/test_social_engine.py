"""
Comprehensive Test Suite for OpenGen Engine 6 (Social Media Studio).
Verifies:
1. Pydantic schemas (TweetCardMetadata, StagedReelIR, BatchManifest, SplitScreenReelSpec)
2. 13 Short-Form Formats Engine (Storytelling, Application, Tactical Education)
3. Effort-Era 2x2 Critic (Format Effort, Layout Polish, Stack Score, Quadrants, Next 5)
4. Dual-Stream FFmpeg Compositor & Safe-Zone Tutorial Compositor
5. Human-in-the-Loop Review Gate & Publishing Invariants
6. Master SocialMediaEngine Facade & Batch Generation
7. Typer CLI commands (opengen social batch, review, approve, publish)
"""
import json
import os
import subprocess
from pathlib import Path
import pytest
from typer.testing import CliRunner

from opengen.engines.social.models import (
    SocialPlatform, ReelStatus, TweetCardMetadata, StagedReelIR, BatchManifest
)
from opengen.engines.social.format_director import (
    FormatDirector, FORMAT_SPECIFICATIONS,
    HERO_BUCKET_STORYTELLING, HERO_BUCKET_APPLICATION, HERO_BUCKET_TACTICAL_EDUCATION
)
from opengen.engines.social.effort_critic import (
    EffortEraCritic, QUADRANT_PREMIUM_STACK, QUADRANT_CROWDED_CORNER,
    QUADRANT_CARRIED_BY_EDIT, QUADRANT_CARRIED_BY_RESEARCH
)
from opengen.engines.social.tweet_reel_factory import (
    TweetReelCompositor, ViralTweetReelFactory, TweetReelConfig
)
from opengen.engines.social.safezone_tutorial_factory import SafeZoneTutorialCompositor
from opengen.engines.social.review_gate import ReviewGate
from opengen.engines.social.engine import SocialMediaEngine
from opengen.cli.main import app

runner = CliRunner()


@pytest.fixture
def sample_video(tmp_path) -> str:
    """Generates a synthetic 2-second 1280x720 MP4 clip for video rendering tests."""
    out_file = tmp_path / "sample_clip.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "testsrc=duration=2:size=1280x720:rate=30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(out_file)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return str(out_file)


@pytest.fixture
def sample_audio(tmp_path) -> str:
    """Generates a synthetic 2-second audio track."""
    out_file = tmp_path / "sample_music.mp3"
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-c:a", "libmp3lame",
        str(out_file)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return str(out_file)


# =========================================================================
# 1. Data Contracts & Schemas Tests
# =========================================================================

def test_social_models():
    meta = TweetCardMetadata()
    assert meta.display_name == "Ss chandra"
    assert meta.handle == "@sschandra1509"
    assert "John smith" in meta.hook_line_2
    assert meta.likes_count == "1.4K"

    reel = StagedReelIR(
        id="reel_01",
        character_name="John smith",
        format_type="breakdown",
        stack_score=7.0,
        video_path="output/reel_01.mp4",
        thumbnail_path="output/reel_01_thumb.jpg",
        music_used="track_01.mp3",
        status=ReelStatus.PENDING_REVIEW.value
    )
    assert reel.status == "PENDING_REVIEW"
    assert reel.duration_seconds == 29.7

    manifest = BatchManifest(
        batch_id="batch_001",
        created_at="2026-11-23",
        total_reels=1,
        staging_directory="output/staged_reels",
        reels=[reel]
    )
    assert manifest.total_reels == 1
    dump = manifest.model_dump()
    assert dump["reels"][0]["id"] == "reel_01"


# =========================================================================
# 2. 13 Short-Form Formats Engine Tests
# =========================================================================

def test_format_director_13_formats():
    all_formats = FormatDirector.get_all_formats()
    assert len(all_formats) == 13

    # Check 3 Hero Buckets
    story_formats = FormatDirector.get_formats_by_bucket(HERO_BUCKET_STORYTELLING)
    assert len(story_formats) == 5
    assert "heros_journey" in story_formats
    assert "day_in_the_life" in story_formats

    app_formats = FormatDirector.get_formats_by_bucket(HERO_BUCKET_APPLICATION)
    assert len(app_formats) == 4
    assert "case_study" in app_formats
    assert "challenge" in app_formats

    edu_formats = FormatDirector.get_formats_by_bucket(HERO_BUCKET_TACTICAL_EDUCATION)
    assert len(edu_formats) == 4
    assert "breakdown" in edu_formats
    assert "tutorial" in edu_formats
    assert "listicle" in edu_formats
    assert "ranking" in edu_formats

    # Invariant: Listicle vs Tutorial (OR vs THEN)
    listicle_plan = FormatDirector.generate_script_plan("listicle", topic="Power Ranking", character_names=["Shadow"])
    tutorial_plan = FormatDirector.generate_script_plan("tutorial", topic="Sword Stance", character_names=["Shadow"])
    assert any("Option" in b.spoken_hook or "choices" in b.spoken_hook.lower() for b in listicle_plan.beats)
    assert any("Step" in b.spoken_hook for b in tutorial_plan.beats)

    # Invariant: Case Study Formula: [X Subject] achieved [Y Outcome] via [Z Mechanism]
    case_plan = FormatDirector.generate_script_plan("case_study", topic="Viral Growth", character_names=["John Smith"])
    assert "achieved" in case_plan.beats[0].spoken_hook.lower()
    assert "via" in case_plan.beats[0].spoken_hook.lower()

    # Invariant: Breakdown Formula: Impossible Claim Hook
    breakdown_plan = FormatDirector.generate_script_plan("breakdown", topic="Wire Attack", character_names=["John Smith"])
    assert "impossible" in breakdown_plan.beats[0].spoken_hook.lower()


# =========================================================================
# 3. Effort-Era 2x2 Critic Tests
# =========================================================================

def test_effort_critic_scoring_and_quadrants():
    # Crowded Corner: Low Effort + Low Polish
    res_crowded = EffortEraCritic.score_video("yap", "car_yap")
    assert res_crowded["format_effort"] == 1.0
    assert res_crowded["layout_polish"] == 1.0
    assert res_crowded["stack_score"] == 1.0
    assert res_crowded["quadrant"] == QUADRANT_CROWDED_CORNER
    assert res_crowded["is_premium_stack"] is False

    # Carried by the Edit: Low Effort + High Polish
    res_edit = EffortEraCritic.score_video("listicle", "tweet_aura")
    assert res_edit["format_effort"] == 2.0
    assert res_edit["layout_polish"] == 7.5
    assert res_edit["stack_score"] == 4.75
    assert res_edit["quadrant"] == QUADRANT_CARRIED_BY_EDIT

    # Premium Stack: High Effort + High Polish
    res_prem = EffortEraCritic.score_video("breakdown", "tweet_aura")
    assert res_prem["format_effort"] == 6.5
    assert res_prem["layout_polish"] == 7.5
    assert res_prem["stack_score"] == 7.0
    assert res_prem["quadrant"] == QUADRANT_PREMIUM_STACK
    assert res_prem["is_premium_stack"] is True

    # Batch Audit
    reels = [
        StagedReelIR(id=f"r_{i}", character_name="Cid", format_type="case_study" if i < 9 else "listicle",
                     stack_score=8.0, video_path="v.mp4", thumbnail_path="t.jpg", music_used="m.mp3",
                     status="PENDING_REVIEW", layout_type="tweet_aura")
        for i in range(10)
    ]
    audit = EffortEraCritic.audit_batch(reels)
    assert audit["total_reels"] == 10
    assert audit["premium_percentage"] >= 80.0
    assert audit["passed_gate"] is True

    # Next 5 recommendations
    recs = EffortEraCritic.recommend_next_5({"format": "listicle", "layout": "car_yap"})
    assert len(recs) == 5
    assert recs[0]["format"] == "ranking"
    assert recs[-1]["format"] == "challenge"


# =========================================================================
# 4. Video Compositors Tests (FFmpeg NVENC / libx264 Fallback)
# =========================================================================

def test_tweet_reel_compositor(sample_video, sample_audio, tmp_path):
    compositor = TweetReelCompositor(use_nvenc=False)  # Test with CPU libx264 for deterministic CI
    out_mp4 = tmp_path / "test_tweet_reel.mp4"
    meta = TweetCardMetadata(
        display_name="Ss chandra",
        handle="@sschandra1509",
        hook_line_1="The entry of",
        hook_line_2="John smith was aura ♾️"
    )

    result_path = compositor.render_reel(
        video_clip_path=sample_video,
        music_track_path=sample_audio,
        tweet_meta=meta,
        output_mp4_path=str(out_mp4),
        duration=2.0
    )

    assert Path(result_path).exists()
    assert Path(result_path).stat().st_size > 1000

    # Probe resolution: must be exactly 1080x1920
    probe_cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0",
        str(result_path)
    ]
    res = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
    assert "1080,1920" in res.stdout.strip()


def test_safezone_tutorial_compositor(sample_video, tmp_path):
    compositor = SafeZoneTutorialCompositor(use_nvenc=False)
    out_mp4 = tmp_path / "test_safezone_reel.mp4"

    res_path = compositor.render_safezone_reel(
        speaker_video_path=sample_video,
        output_mp4_path=str(out_mp4),
        title_hook="SAFE ZONE SECRET",
        duration=2.0
    )

    assert Path(res_path).exists()
    assert Path(res_path).stat().st_size > 1000


# =========================================================================
# 5. Review Gate Invariant & Lifecycle Tests
# =========================================================================

def test_review_gate_lifecycle(tmp_path):
    manifest_file = tmp_path / "batch_manifest.json"
    dummy_video = tmp_path / "sample.mp4"
    dummy_video.touch()
    dummy_thumb = tmp_path / "sample.jpg"
    dummy_thumb.touch()

    initial_reels = [
        StagedReelIR(
            id=f"reel_{i:02d}",
            character_name="John smith",
            format_type="breakdown",
            stack_score=7.0,
            video_path=str(dummy_video),
            thumbnail_path=str(dummy_thumb),
            music_used="phonk.mp3",
            status="PENDING_REVIEW"
        ).model_dump()
        for i in range(1, 4)
    ]

    manifest_obj = BatchManifest(
        batch_id="batch_test",
        created_at="2026-11-23",
        total_reels=3,
        staging_directory=str(tmp_path),
        reels=[StagedReelIR(**r) for r in initial_reels]
    )
    manifest_file.write_text(manifest_obj.model_dump_json(indent=2), encoding="utf-8")

    gate = ReviewGate(str(manifest_file))

    # 1. Summary check: All reels are PENDING_REVIEW
    summary = gate.get_summary()
    assert len(summary) == 3
    assert all(s["status"] == "PENDING_REVIEW" for s in summary)

    # 2. INVARIANT TEST: Publish must be BLOCKED when status is PENDING_REVIEW
    pub_attempt = gate.publish_approved()
    assert pub_attempt["status"] == "BLOCKED_PENDING_REVIEW"
    assert pub_attempt["published_count"] == 0

    # 3. Selective Approval: Approve reel_01 and reel_03
    approved = gate.approve(["reel_01", "reel_03"])
    assert approved == ["reel_01", "reel_03"]

    # 4. Publish only approved reels
    pub_res = gate.publish_approved()
    assert pub_res["status"] == "SUCCESS"
    assert pub_res["published_count"] == 2
    assert pub_res["pending_count"] == 1  # reel_02 remains pending

    # Check state on disk
    updated_gate = ReviewGate(str(manifest_file))
    r1 = next(r for r in updated_gate.manifest_obj.reels if r.id == "reel_01")
    r2 = next(r for r in updated_gate.manifest_obj.reels if r.id == "reel_02")
    assert r1.status == "PUBLISHED"
    assert r2.status == "PENDING_REVIEW"


# =========================================================================
# 6. SocialMediaEngine Master Facade Tests
# =========================================================================

def test_social_media_engine_batch_generation(sample_video, sample_audio, tmp_path):
    content_dir = tmp_path / "content"
    content_dir.mkdir()
    music_dir = tmp_path / "music"
    music_dir.mkdir()
    staging_dir = tmp_path / "staged"

    import shutil
    shutil.copy2(sample_video, content_dir / "clip_01.mp4")
    shutil.copy2(sample_audio, music_dir / "track_01.mp3")

    engine = SocialMediaEngine(use_nvenc=False)
    res = engine.generate_batch(
        content_dir=str(content_dir),
        music_dir=str(music_dir),
        staging_dir=str(staging_dir),
        count=3,
        template="tweet_aura",
        duration=2.0
    )

    assert res["total_reels"] == 3
    assert Path(res["manifest_file"]).exists()
    assert Path(res["effort_map_html"]).exists()
    assert Path(res["effort_map_json"]).exists()


# =========================================================================
# 7. Typer CLI Social Commands Tests
# =========================================================================

def test_cli_social_commands(tmp_path):
    manifest_file = tmp_path / "batch_manifest.json"
    dummy_v = tmp_path / "v.mp4"
    dummy_v.touch()
    dummy_t = tmp_path / "t.jpg"
    dummy_t.touch()

    reels = [
        StagedReelIR(id="reel_01", character_name="Gojo", format_type="ranking", stack_score=6.5,
                     video_path=str(dummy_v), thumbnail_path=str(dummy_t), music_used="m.mp3",
                     status="PENDING_REVIEW")
    ]
    b = BatchManifest(batch_id="b1", created_at="now", total_reels=1, staging_directory=str(tmp_path), reels=reels)
    manifest_file.write_text(b.model_dump_json(indent=2), encoding="utf-8")

    # opengen social review --manifest ...
    res_review = runner.invoke(app, ["social", "review", "--manifest", str(manifest_file)])
    assert res_review.exit_code == 0
    assert "reel_01" in res_review.stdout

    # opengen social approve --all --manifest ...
    res_app = runner.invoke(app, ["social", "approve", "--all", "--manifest", str(manifest_file)])
    assert res_app.exit_code == 0
    assert "Approved 1 reel(s)" in res_app.stdout

    # opengen social publish --approved --manifest ...
    res_pub = runner.invoke(app, ["social", "publish", "--approved", "--manifest", str(manifest_file)])
    assert res_pub.exit_code == 0
    assert "Successfully published" in res_pub.stdout
