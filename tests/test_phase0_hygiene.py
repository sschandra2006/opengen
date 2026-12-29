"""Task 3: Grounding heuristic, CLI doctor dedupe, canonical studio labels."""
from pathlib import Path

from opengen.cli.main import app
from opengen.engines.image.engine import should_auto_ground_image


def test_should_auto_ground_bare_lowercase_subject():
    assert should_auto_ground_image("generate me a image of ayanokoji", None, "png") is True
    assert should_auto_ground_image("draw a picture of gojo satoru", None, "png") is True


def test_should_not_auto_ground_privacy_or_common_nouns():
    assert should_auto_ground_image("generate a confidential image of our prototype", None, "png") is False
    assert should_auto_ground_image("generate an image of a red coffee mug on a wooden table", None, "png") is False
    assert should_auto_ground_image("minimalist mountain sunset", None, "svg") is False


def test_cli_has_single_doctor_and_no_duplicate_engine6():
    doctor_cmds = [c for c in app.registered_commands if c.name == "doctor"]
    assert len(doctor_cmds) == 1, f"Expected 1 doctor command, found {len(doctor_cmds)}"

    cli_src = Path("src/opengen/cli/main.py").read_text(encoding="utf-8")
    assert "Engine 6:" not in cli_src
    assert 'json_output' in cli_src or '--json' in cli_src
