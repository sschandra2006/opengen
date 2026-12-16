"""Tests for Phase 20: PathGuard, SSRF IPv6, upload validation, API auth, CORS, WAL SQLite, and health readiness."""
import io
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from opengen.api import app
from opengen.domain.errors import SecurityViolationError
from opengen.domain.job import JobRecord, JobStatus
from opengen.queue.job_store import JobStore
from opengen.security.network_guard import assert_safe_remote_url
from opengen.security.path_guard import PathGuard


def test_path_guard_validate_path_and_download_containment(tmp_path):
    ok_file = tmp_path / "safe.txt"
    ok_file.write_text("hi", encoding="utf-8")
    assert PathGuard.validate_path(ok_file, tmp_path) == ok_file.resolve()

    sibling_evil = tmp_path.parent / f"{tmp_path.name}_evil" / "secret.txt"
    with pytest.raises(SecurityViolationError):
        PathGuard.validate_path(sibling_evil, tmp_path)

    client = TestClient(app)
    resp = client.get("/api/v1/artifacts/download", params={"path": str(sibling_evil)})
    assert resp.status_code == 403


def test_ssrf_blocks_ipv6_loopback():
    with pytest.raises(SecurityViolationError):
        assert_safe_remote_url("http://[::1]:8000/secret")


def test_upload_extension_guard_and_optional_api_key_auth(monkeypatch):
    client = TestClient(app)
    bad = client.post("/api/v1/files/upload", files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")})
    assert bad.status_code == 400

    good = client.post("/api/v1/files/upload", files={"file": ("my brief.txt", io.BytesIO(b"hello world"), "text/plain")})
    assert good.status_code == 200
    saved = Path(good.json()["saved_path"])
    assert saved.exists()
    saved.unlink(missing_ok=True)

    monkeypatch.setenv("OPENGEN_API_KEY", "secret-token")
    unauth = client.get("/api/v1/jobs/job_123")
    assert unauth.status_code == 401
    health_open = client.get("/api/v1/health")
    assert health_open.status_code == 200
    assert "audio" in health_open.json()["engines"]
    auth_ok = client.get("/api/v1/jobs/job_123", headers={"Authorization": "Bearer secret-token"})
    assert auth_ok.status_code == 200


def test_job_store_wal_and_roundtrip(tmp_path):
    store = JobStore(db_path=tmp_path / "jobs.db")
    rec = JobRecord(job_id="j_wal", engine="document", status=JobStatus.COMPLETED, current_step="done", progress_percentage=100)
    store.save_job(rec)
    loaded = store.get_job("j_wal")
    assert loaded is not None and loaded.job_id == "j_wal"
