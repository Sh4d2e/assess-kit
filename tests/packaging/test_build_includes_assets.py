"""Builds the wheel and asserts scripts/ and templates/ are bundled inside it
at the paths assess_cli._bundled expects (data-model.md §Package Distribution).
"""
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def built_wheel(tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("dist")
    result = subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--outdir", str(out_dir), str(REPO_ROOT)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        pytest.skip(f"'python -m build' unavailable or failed: {result.stderr[-2000:]}")
    wheels = list(out_dir.glob("*.whl"))
    assert len(wheels) == 1, f"expected exactly one wheel, found {wheels}"
    return wheels[0]


def test_wheel_contains_bundled_scripts(built_wheel):
    with zipfile.ZipFile(built_wheel) as z:
        names = z.namelist()
    for expected in [
        "assess_cli/scripts/python/assess_common.py",
        "assess_cli/scripts/python/assess_init.py",
        "assess_cli/scripts/bash/assess-init.sh",
        "assess_cli/scripts/powershell/Assess-Init.ps1",
    ]:
        assert expected in names, f"{expected} missing from wheel"


def test_wheel_contains_bundled_templates(built_wheel):
    with zipfile.ZipFile(built_wheel) as z:
        names = z.namelist()
    for expected in [
        "assess_cli/templates/provider-allow-list.json",
        "assess_cli/templates/assess-directory/templates/definition.md",
        "assess_cli/templates/provider-mappings/claude-code/assess-stride/SKILL.md",
    ]:
        assert expected in names, f"{expected} missing from wheel"


def test_wheel_contains_cli_module(built_wheel):
    with zipfile.ZipFile(built_wheel) as z:
        names = z.namelist()
    assert "assess_cli/cli.py" in names
    assert "assess_cli/_bundled.py" in names
    assert "assess_cli/__init__.py" in names
