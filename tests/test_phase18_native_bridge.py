"""Tests for Phase 18: Optional Rust PyO3 native_bridge, HumanizerFilter & Shadercn fast paths."""
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image

from opengen.creative.humanizer import HumanizerFilter
from opengen.engines.image.shaders import ShadercnPostProcessor
from opengen.native_bridge import has_native_rust


def test_native_bridge_graceful_fallback_and_fast_path():
    # Pure Python path works identically without compiled Rust wheel
    with patch("opengen.native_bridge.load_native_module", return_value=None):
        assert has_native_rust() is False
        clean = HumanizerFilter.humanize_text("Delve into this tapestry — truly remarkable.")
        assert "delve" not in clean.lower() and "tapestry" not in clean.lower()
        audit = HumanizerFilter.audit_prose("Let us unleash synergy.")
        assert audit["tells_count"] >= 2

    # Simulated Rust _native PyO3 module dispatch
    fake_rust = SimpleNamespace(
        humanize_prose=lambda s: "Clean Rust output",
        scan_ai_tells=lambda s: (["delve"], 1),
        apply_grain_fast=lambda b, ch, inten: bytes(len(b)),
    )
    with patch("opengen.native_bridge.load_native_module", return_value=fake_rust):
        assert has_native_rust() is True
        assert HumanizerFilter.humanize_text("anything") == "Clean Rust output"
        assert HumanizerFilter.audit_prose("delve")["tells_count"] == 1
        img = Image.new("RGBA", (8, 8), (120, 120, 120, 255))
        out = ShadercnPostProcessor.apply_film_grain(img, intensity=0.05)
        assert out.size == (8, 8)
