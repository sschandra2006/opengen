"""Task 13b: L1 Property-Based Fuzzing (stdlib + optional Hypothesis) & L2 Pairwise Matrix."""
from __future__ import annotations

import itertools
import os
import random
import string
from pathlib import Path

import pytest

from opengen.domain.dense_dsl import decode_toon_table, encode_toon_table, parse_motion_l1_dsl
from opengen.engines.code.engine import CodeEngine
from opengen.engines.code.verifier import verify_syntax
from opengen.engines.image.diagram_engine import DiagramEngine
from opengen.engines.image.engine import should_auto_ground_image
from opengen.engines.ui.engine import UIEngine
from opengen.hardware.budget import compute_resource_budget
from opengen.hardware.models import AcceleratorType, HardwareProfile
from opengen.providers.catalog import ProviderCatalog

FUZZ_EXAMPLES = int(os.environ.get("OPENGEN_FUZZ_EXAMPLES", "1000"))


def _rand_token(rng: random.Random, lo: int = 1, hi: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits + "_- "
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(lo, hi))).strip() or "x"


def test_l1_fuzz_resource_budget_invariants():
    rng = random.Random(2026)
    accels = list(AcceleratorType)
    for _ in range(FUZZ_EXAMPLES):
        total_ram = rng.uniform(0.5, 256.0)
        avail_ram = rng.uniform(0.1, total_ram)
        accel = rng.choice(accels)
        total_vram = 0.0 if accel in (AcceleratorType.CPU_ONLY, AcceleratorType.MPS) else rng.uniform(1.0, 128.0)
        free_vram = rng.uniform(0.0, total_vram) if total_vram > 0 else 0.0
        battery = rng.choice((False, True))
        free_disk = rng.uniform(0.0, 2000.0)
        prof = HardwareProfile(
            total_ram_gb=total_ram,
            available_ram_gb=avail_ram,
            accelerator=accel,
            total_vram_gb=total_vram,
            free_vram_gb=free_vram,
            is_battery_powered=battery,
        )
        b = compute_resource_budget(prof, free_disk_gb=free_disk)
        assert b.usable_mem_gb >= 0.0
        assert b.usable_ram_gb >= 0.0
        assert b.max_disk_gb == pytest.approx(round(free_disk * 0.65, 2), abs=0.02)
        if total_vram > 0 and accel in (AcceleratorType.CUDA, AcceleratorType.ROCM, AcceleratorType.DIRECTML):
            assert b.usable_mem_gb <= round(total_vram * 0.85, 2) + 0.02


def test_l1_fuzz_toon_and_motion_dsl_and_grounding():
    rng = random.Random(42)
    n_cases = max(50, min(FUZZ_EXAMPLES, 5000))
    for _ in range(n_cases):
        rows = [
            {"id": f"r{j}", "label": _rand_token(rng, 2, 12).replace(",", ";"), "val": str(rng.randint(0, 9999))}
            for j in range(rng.randint(1, 10))
        ]
        encoded = encode_toon_table(rows, table_name="t")
        decoded = decode_toon_table(encoded)
        assert len(decoded) == len(rows)
        assert decoded[0]["id"] == rows[0]["id"]

        t0 = round(rng.uniform(0.0, 10.0), 2)
        t1 = round(t0 + rng.uniform(0.5, 5.0), 2)
        scenes = parse_motion_l1_dsl(f"hook | {t0}-{t1} | {_rand_token(rng)} | punch_in")
        assert len(scenes) == 1
        assert scenes[0]["end"] > scenes[0]["start"]

        _ = should_auto_ground_image(_rand_token(rng, 1, 30), None, rng.choice(("png", "svg")))
        _ = verify_syntax(_rand_token(rng, 0, 20), language="python")


def test_l1_fuzz_code_engine_traversal_and_diagram_svg(tmp_path):
    engine = CodeEngine(allowed_root=tmp_path)
    for evil in ("../outside.py", "..\\..\\etc\\passwd", "/tmp/evil.py", "a/../../b.py"):
        with pytest.raises(ValueError):
            engine.write_file(evil, "x = 1\n")

    svg = DiagramEngine.render_svg(
        nodes=[{"id": "a", "label": "<script>alert(1)</script>", "connect_to": ["b"]}, {"id": "b", "label": "Safe & Sound"}],
        title="XSS <test>",
    )
    assert "<script>" not in svg
    assert "&lt;script&gt;" in svg


def test_l2_pairwise_matrix_catalog_and_offline_ui(monkeypatch):
    catalog = ProviderCatalog(load_plugins=False)
    for accel, privacy, comm_safe in itertools.product(
        (AcceleratorType.CPU_ONLY, AcceleratorType.CUDA, AcceleratorType.MPS),
        ("offline_only", "local_default"),
        (False, True),
    ):
        monkeypatch.setenv("OPENGEN_PRIVACY_MODE", privacy)
        entries = catalog.filter(
            commercial_safe_only=comm_safe,
            offline_only=(privacy == "offline_only"),
        )
        assert entries, f"Empty catalog for {(accel, privacy, comm_safe)}"
        if privacy == "offline_only":
            html_out = UIEngine.generate_bento_dashboard(cards=[{"title": "M", "value": "1"}], title="Matrix")
            assert "cdn.tailwindcss.com" not in html_out
