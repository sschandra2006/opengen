"""Task 10: CharacterProfileStore, Open-Higgsfield Comfy presets, CFG fix, Remotion opt-in, lazy open adapters."""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from opengen.engines.audio.acestep_adapter import ACEStepAdapter
from opengen.engines.audio.qwen3_tts_adapter import Qwen3TTSAdapter
from opengen.engines.document.reference.mineru_adapter import MinerUAdapter
from opengen.engines.image.character_store import CharacterProfile, CharacterProfileStore
from opengen.engines.image.comfy_presets import build_cinema_workflow, list_camera_presets
from opengen.engines.image.providers.local_diffusers import LocalDiffusersAdapter
from opengen.engines.model3d.neural_mesh_adapter import NeuralMeshAdapter
from opengen.engines.motion.explainer_bridges import ExplainerBridges


def test_character_profile_store_roundtrip(tmp_path):
    store = CharacterProfileStore(store_dir=tmp_path)
    prof = CharacterProfile(
        id="hero_01",
        name="Ayanokoji",
        trigger_tokens="brown hair, sharp amber eyes, crimson blazer",
        lora_name="anime_hero.safetensors",
        lora_strength=0.75,
        reference_images=["ref1.png"],
    )
    store.save(prof)
    loaded = store.get("hero_01")
    assert loaded is not None
    assert loaded.name == "Ayanokoji"
    assert loaded.lora_strength == 0.75
    assert "hero_01" in [p.id for p in store.list_all()]


def test_comfy_cinema_presets_scale_to_vram():
    presets = list_camera_presets()
    assert "anamorphic_35mm" in presets
    assert "dolly_macro" in presets

    wf_low = build_cinema_workflow(
        prompt="rainy neon street",
        preset_name="anamorphic_35mm",
        usable_mem_gb=4.0,
        checkpoint="sd15.safetensors",
    )
    assert wf_low["5"]["inputs"]["width"] <= 768
    assert "10" not in wf_low  # no upscaler pass on <=4GB

    wf_high = build_cinema_workflow(
        prompt="rainy neon street",
        preset_name="anamorphic_35mm",
        usable_mem_gb=16.0,
        checkpoint="sdxl.safetensors",
        lora_name="film_grain.safetensors",
        lora_strength=0.6,
        upscaler_name="4x-UltraSharp.pth",
    )
    assert wf_high["5"]["inputs"]["width"] >= 1024
    assert any(n["class_type"] == "LoraLoader" for n in wf_high.values())
    assert any(n["class_type"] == "ImageUpscaleWithModel" for n in wf_high.values())


def test_local_diffusers_cfg_not_zero_for_non_turbo_anime():
    adapter = LocalDiffusersAdapter(model_id="OnomaAIResearch/Illustrious-xl-early-release-v0")
    fake_img = MagicMock()
    fake_img.save = lambda buf, format="PNG": buf.write(b"\x89PNG\r\n\x1a\n")
    fake_out = MagicMock(images=[fake_img])
    captured = {}

    def fake_pipe(**kw):
        captured.update(kw)
        return fake_out

    with patch.object(adapter, "_load_pipeline", return_value=fake_pipe):
        from opengen.domain.image import ImageRequest
        adapter.generate(ImageRequest(prompt="anime school portrait", aspect_ratio="1:1"))

    assert 5.5 <= captured["guidance_scale"] <= 7.0


def test_remotion_requires_explicit_opt_in(tmp_path):
    tsx = tmp_path / "Scene.tsx"
    with pytest.raises(PermissionError, match="allow_remotion=True"):
        ExplainerBridges.compile_remotion_scene("Demo", output_tsx_path=str(tsx))

    out = ExplainerBridges.compile_remotion_scene("Demo", output_tsx_path=str(tsx), allow_remotion=True)
    assert Path(out).exists()
    assert ExplainerBridges.default_explainer_backend() in {"motion_canvas", "manim"}


def test_new_lazy_open_source_adapters_metadata_and_graceful_unavailable():
    for cls, expect_safe in (
        (Qwen3TTSAdapter, True),
        (ACEStepAdapter, True),
        (MinerUAdapter, True),
    ):
        assert isinstance(cls.is_available(), bool)
        assert cls.commercial_safe is expect_safe
        assert cls.license

    assert isinstance(NeuralMeshAdapter.is_available("trellis2"), bool)
    assert NeuralMeshAdapter.metadata("trellis2")["commercial_safe"] is True
    assert NeuralMeshAdapter.metadata("hunyuan3d")["commercial_safe"] is False
    assert NeuralMeshAdapter.metadata("hunyuan3d")["region_notes"]
