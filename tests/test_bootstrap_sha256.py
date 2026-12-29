"""Task 2b: ToolchainBootstrapper must carry pinned SHA-256 digests and fail closed."""
import hashlib
from unittest.mock import MagicMock, patch

import pytest

from opengen.hardware.bootstrap import TOOL_CATALOG, ToolchainBootstrapper


def test_tool_catalog_has_license_and_sha256_metadata():
    for name, spec in TOOL_CATALOG.items():
        assert "license" in spec, f"{name} missing license metadata"
        assert isinstance(spec.get("commercial_safe"), bool), f"{name} missing commercial_safe flag"
        if spec["kind"] == "binary":
            assert "sha256" in spec and spec["sha256"], f"{name} missing binary sha256 map"
            for pkey in spec["urls"]:
                digest = spec["sha256"].get(pkey, "")
                assert len(digest) == 64, f"{name} ({pkey}) missing 64-hex sha256 digest"
        else:
            assert "sha256" in spec and spec["sha256"], f"{name} missing files sha256 map"
            for fname in spec.get("files", {}):
                digest = spec["sha256"].get(fname, "")
                assert len(digest) == 64, f"{name}/{fname} missing 64-hex sha256 digest"


def test_download_verified_refuses_unpinned_when_required(tmp_path):
    dest = tmp_path / "tool.bin"
    with pytest.raises(ValueError, match="SHA-256"):
        ToolchainBootstrapper.download_verified(
            "https://example.invalid/tool.bin",
            dest,
            expected_sha256=None,
            require_sha256=True,
        )
    assert not dest.exists()


def test_download_verified_deletes_part_on_sha256_mismatch(tmp_path):
    dest = tmp_path / "tool.bin"
    fake_resp = MagicMock()
    fake_resp.content = b"tampered-payload"
    fake_resp.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.return_value = fake_resp

    good_hash = hashlib.sha256(b"expected-payload").hexdigest()
    with patch("opengen.hardware.bootstrap.httpx.Client", return_value=mock_client):
        with pytest.raises(ValueError, match="SHA-256 mismatch"):
            ToolchainBootstrapper.download_verified(
                "https://example.invalid/tool.bin",
                dest,
                expected_sha256=good_hash,
                require_sha256=True,
            )

    assert not dest.exists()
    assert not dest.with_suffix(".bin.part").exists()
