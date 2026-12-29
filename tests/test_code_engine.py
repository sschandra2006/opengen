"""Task 11: Dedicated sandboxed CodeEngine (11th studio, udiff patching, syntax verification)."""
from pathlib import Path

import pytest

from opengen.engines.code.engine import CodeEngine
from opengen.engines.code.patcher import apply_unified_diff
from opengen.engines.code.sandbox import run_sandboxed
from opengen.engines.code.verifier import verify_syntax


def test_sandbox_blocks_unapproved_execution_and_enforces_timeout(tmp_path):
    with pytest.raises(PermissionError, match="allow_execution=True"):
        run_sandboxed(["python", "-c", "print(1)"], cwd=tmp_path, allow_execution=False)

    res = run_sandboxed(
        ["python", "-c", "import time; time.sleep(5)"],
        cwd=tmp_path,
        allow_execution=True,
        timeout_sec=0.5,
    )
    assert res["timed_out"] is True
    assert res["returncode"] != 0


def test_code_engine_blocks_path_traversal(tmp_path):
    engine = CodeEngine(allowed_root=tmp_path)
    with pytest.raises(ValueError, match="outside allowed_root"):
        engine.write_file("../escape.py", "print('nope')")


def test_apply_unified_diff_patches_and_rejects_mismatch():
    original = "def add(a, b):\n    return a - b\n"
    good_diff = "@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a - b\n+    return a + b\n"
    patched = apply_unified_diff(original, good_diff)
    assert "return a + b" in patched

    bad_diff = "@@ -1,2 +1,2 @@\n def sub(a, b):\n-    return a * b\n+    return a - b\n"
    with pytest.raises(ValueError, match="mismatch"):
        apply_unified_diff(original, bad_diff)


def test_verify_syntax_catches_python_errors():
    ok = verify_syntax("def f(x):\n    return x + 1\n", language="python")
    assert ok["valid"] is True

    bad = verify_syntax("def f(x):\n    return (\n", language="python")
    assert bad["valid"] is False
    assert bad["error"]


def test_code_engine_registered_in_tools_harness_and_skillopt():
    from opengen.creative.universal_harness import ALL_ENGINES
    from opengen.orchestrator.tools import ENGINE_TOOLS
    from opengen.skillopt.optimizer import DEFAULT_SKILLS

    assert "code" in ALL_ENGINES
    assert "code" in DEFAULT_SKILLS
    tool_names = {t["function"]["name"] for t in ENGINE_TOOLS}
    assert "generate_code" in tool_names
