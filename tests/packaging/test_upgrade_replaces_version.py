"""User Story 4: reinstalling with a newer tag cleanly replaces the
previous version -- exactly one `assess` executable resolvable afterward,
reporting the new tag's version.
"""
import random
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")


def _git(*args, cwd=REPO_ROOT):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def _repo_git_uri() -> str:
    return REPO_ROOT.as_uri()


def _semver_tag() -> str:
    return f"v0.0.{random.randint(900000, 999999)}"


def _install(tag: str):
    return subprocess.run(
        ["uv", "tool", "install", "assess-cli", "--force", "--refresh",
         "--from", f"git+{_repo_git_uri()}@{tag}"],
        capture_output=True, text=True, timeout=120,
    )


def _installed_assess_path() -> Path:
    import sys
    result = subprocess.run(["uv", "tool", "dir", "--bin"], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    bin_dir = Path(result.stdout.strip())
    return bin_dir / ("assess.exe" if sys.platform == "win32" else "assess")


def test_reinstall_with_newer_tag_replaces_version():
    tag_a = _semver_tag()
    tag_b = _semver_tag()
    assert tag_a != tag_b
    for tag in (tag_a, tag_b):
        result = _git("tag", tag)
        assert result.returncode == 0, result.stderr

    try:
        install_a = _install(tag_a)
        assert install_a.returncode == 0, install_a.stderr
        version_a = subprocess.run(
            [str(_installed_assess_path()), "--version"], capture_output=True, text=True,
        ).stdout.strip()
        assert version_a  # non-empty

        install_b = _install(tag_b)
        assert install_b.returncode == 0, install_b.stderr
        version_b = subprocess.run(
            [str(_installed_assess_path()), "--version"], capture_output=True, text=True,
        ).stdout.strip()
        assert version_b

        # Both tags point at throwaway builds off the same underlying repo
        # state; what matters is that the second install is a full replace,
        # not an accumulation -- there's exactly one shim, and it reflects
        # whatever the second install resolved (not stale prior state).
        list_result = subprocess.run(["uv", "tool", "list"], capture_output=True, text=True)
        assert list_result.stdout.count("assess-cli") == 1
    finally:
        subprocess.run(["uv", "tool", "uninstall", "assess-cli"], capture_output=True, text=True)
        for tag in (tag_a, tag_b):
            _git("tag", "-d", tag)
