"""Phase 2 tests: Ported Content-AI creative/motion/SFX modules + Chatterbox gating."""
from pathlib import Path
from opengen.engines.motion.spring_physics import SpringMotionEngine
from opengen.creative.loop_synthesizer import SeamlessLoopSynthesizer
from opengen.creative.retake_scrubber import RetakeScrubber
from opengen.engines.social.hook_scorer import ViralHookScorer
from opengen.engines.audio.sfx_engine.pipeline import UniversalSoundEngine
from opengen.engines.audio.chatterbox_adapter import ChatterboxAdapter, _map_paralinguistic_cues
from opengen.engines.motion.adapter import MotionSubprocessAdapter


def test_spring_physics_and_loop_and_retake():
    traj = SpringMotionEngine().generate_punch_in_trajectory(fps=30, duration_sec=0.3, target_scale=1.2)
    assert len(traj) == 9 and traj[0] == 1.0 and traj[-1] > 1.1

    loop = SeamlessLoopSynthesizer().generate_infinite_loop_script("Ship faster today.", "STOP wasting time")
    assert "reason why" in loop["infinite_ending"]
    audit = SeamlessLoopSynthesizer().audit_loop("STOP wasting time", loop["infinite_ending"])
    assert audit.is_seamless is True

    rep = RetakeScrubber().scrub_transcript([
        {"text": "The secret to", "start": 0.0, "end": 0.8},
        {"text": "The secret to shipping faster", "start": 1.0, "end": 2.4},
    ])
    assert rep.discarded_takes == 1 and rep.retained_takes == 1


def test_viral_hook_scorer_and_sfx_engine(tmp_path):
    res = ViralHookScorer().score_hook("STOP wasting 50% of your tokens")
    assert res["passed_gauntlet"] is True
    assert res["retention_score"] >= 8.0

    sfx = UniversalSoundEngine(assets_root=tmp_path / "sfx")
    count = sfx.bootstrap_library()
    assert count >= 6


def test_chatterbox_cue_mapping_and_motion_ffmpeg_render(tmp_path):
    assert _map_paralinguistic_cues("Wait [pause] what? [gasp]") == "Wait ... what? [gasp]"
    assert isinstance(ChatterboxAdapter.is_available(), bool)

    out_mp4 = tmp_path / "ad.mp4"
    ir = {
        "schemaVersion": "1.1.0",
        "title": "Ad: Ship 3x Faster",
        "settings": {"width": 540, "height": 960, "fps": 24, "duration": 2.0, "backgroundColor": "#090d16"},
        "scenes": [{"id": "s1", "start": 0.0, "duration": 2.0, "layers": [{"type": "text", "content": {"text": "Ship 3x Faster"}}]}],
    }
    res_path = MotionSubprocessAdapter()._generate_synthetic_video(ir, str(out_mp4), fps=24)
    assert Path(res_path).exists() and Path(res_path).stat().st_size > 1000
