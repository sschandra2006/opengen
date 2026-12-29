"""Phase 29 tests: Distinct video compositors, Anime Framed + DM Funnel ports, Remotion, PySceneDetect, RetentionAuditor, NLE stems."""
import subprocess
from pathlib import Path

from opengen import OpenGenClient
from opengen.engines.motion.explainer_bridges import ExplainerBridges
from opengen.engines.motion.footage_auditor import FootageAuditor
from opengen.engines.social.effort_critic import RetentionAuditor
from opengen.engines.social.universal_video_factory import UniversalVideoFactory, VisualFormatType


def _make_sample_mp4(path: Path, color: str = "0x0f172a", duration: float = 2.0) -> str:
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"color=c={color}:s=320x240:d={duration}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path),
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    return str(path)


def test_distinct_video_formats_and_broll_selection(tmp_path):
    src_mp4 = _make_sample_mp4(tmp_path / "src.mp4")
    factory = UniversalVideoFactory()

    out_code = factory.render_reel(
        VisualFormatType.CODE_VELOCITY, src_mp4, str(tmp_path / "code.mp4"),
        title_hook="$ opengen bench", duration=1.5,
    )
    assert Path(out_code).exists() and (tmp_path / "code_code_card.png").exists()

    out_metric = factory.render_reel(
        VisualFormatType.METRIC_EXPLAINER, src_mp4, str(tmp_path / "metric.mp4"),
        title_hook="REVENUE", duration=1.5, data_payload={"metric_value": "+412%"},
    )
    assert Path(out_metric).exists() and (tmp_path / "metric_metric_card.png").exists()

    out_split = factory.render_reel(
        VisualFormatType.SPLIT_COMPARISON, src_mp4, str(tmp_path / "split.mp4"),
        duration=1.5,
    )
    assert Path(out_split).exists() and (tmp_path / "split_split_labels.png").exists()

    out_doc = factory.render_reel(
        VisualFormatType.DOCUMENTARY_BROLL, src_mp4, str(tmp_path / "doc.mp4"),
        title_hook="Server cluster latency", duration=1.5,
        data_payload={"broll_candidates": [{"path": src_mp4, "description": "Server rack latency visualization"}]},
    )
    assert Path(out_doc).exists() and (tmp_path / "doc_broll_title.png").exists()


def test_ported_anime_framed_and_dm_funnel_via_client(tmp_path):
    src_mp4 = _make_sample_mp4(tmp_path / "clip.mp4")
    client = OpenGenClient()

    anime = client.social.anime_framed_reel(
        source_clip_path=src_mp4,
        output_mp4_path=tmp_path / "anime.mp4",
        dialogue_subtitle="CLEAN PIPELINE",
        duration=1.5,
    )
    assert Path(anime["file_path"]).exists()
    assert Path(anime["overlay_png"]).exists()
    assert Path(anime["mask_png"]).exists()

    funnel = client.social.generate_dm_funnel("AI workflow checklist")
    assert funnel["keyword"] == "PROMPT"
    assert "PROMPT" in funnel["spoken_cta"]
    assert funnel["pill_overlay_box"]["y1"] == 1330
    assert funnel["manychat_trigger"]["trigger_type"] == "COMMENT_KEYWORD"


def test_remotion_pyscenedetect_retention_auditor_and_nle_bundle(tmp_path):
    tsx_p = ExplainerBridges.compile_remotion_scene(
        title="Model Agnostic Engine",
        subtitle="Runs everywhere",
        output_tsx_path=str(tmp_path / "Scene.tsx"),
        allow_remotion=True,
    )
    tsx_txt = Path(tsx_p).read_text(encoding="utf-8")
    assert "AbsoluteFill" in tsx_txt and "useCurrentFrame" in tsx_txt
    rem_res = ExplainerBridges.render_remotion_if_available(tsx_p, str(tmp_path / "rem.mp4"))
    assert rem_res["backend"] in ("remotion_cli", "script_ready_fallback")

    src_mp4 = _make_sample_mp4(tmp_path / "scenes.mp4", duration=2.0)
    scenes = FootageAuditor.detect_scenes_pyscenedetect(src_mp4)
    assert len(scenes) >= 1 and scenes[0][1] > scenes[0][0]

    bad_ir = {"scenes": [{"start": 0.0, "end": 5.2}]}
    audit_bad = RetentionAuditor.audit_timeline(bad_ir)
    assert audit_bad["passed"] is False
    assert any("RETENTION_FLATLINE" in v for v in audit_bad["violations"])

    good_ir = {
        "settings": {"duration": 3.0, "fps": 30},
        "scenes": [{"start": 0.0, "end": 3.0, "zoom_punch": True}],
    }
    assert RetentionAuditor.audit_timeline(good_ir)["passed"] is True

    vo = tmp_path / "vo.wav"
    vo.write_bytes(b"RIFF0000WAVEfmt ")
    bundle = OpenGenClient().motion.export_editable_bundle(
        project_ir=good_ir,
        output_dir=tmp_path / "nle_bundle",
        video_path=src_mp4,
        voiceover_path=vo,
    )
    assert Path(bundle["edl_path"]).exists()
    assert Path(bundle["fcpxml_path"]).exists()
    assert Path(bundle["manifest_path"]).exists()
    assert Path(bundle["stems"]["voiceover"]).exists()
