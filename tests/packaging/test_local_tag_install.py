"""Integration tests (User Story 1): install this package from a local Git
tag via `uv tool install --from git+file://...@<tag>`, exactly the mechanism
spec.md documents, just pointed at a local repo instead of a real GitHub
remote (this repo does not have a public remote reachable from a test
sandbox). Requires `uv` and a real Git repository at REPO_ROOT with at least
one commit.

These tests create and delete their own throwaway tags on this repo's
actual HEAD, and always uninstall the tool again in a `finally` block, so
they don't leave global `uv tool` state or repo tags behind.
"""
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")


def _git(*args, cwd=REPO_ROOT):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


@pytest.fixture
def throwaway_tag():
    tag = f"vtest-{uuid.uuid4().hex[:8]}"
    result = _git("tag", tag)
    assert result.returncode == 0, result.stderr
    yield tag
    _git("tag", "-d", tag)


def _repo_git_uri() -> str:
    return REPO_ROOT.as_uri()


def _installed_assess_path() -> Path:
    result = subprocess.run(["uv", "tool", "dir", "--bin"], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    bin_dir = Path(result.stdout.strip())
    exe = bin_dir / ("assess.exe" if sys.platform == "win32" else "assess")
    assert exe.is_file(), f"expected installed shim at {exe}"
    return exe


def test_install_from_local_tag_and_report_version(throwaway_tag):
    start = time.monotonic()
    install = subprocess.run(
        ["uv", "tool", "install", "assess-cli", "--force",
         "--from", f"git+{_repo_git_uri()}@{throwaway_tag}"],
        capture_output=True, text=True, timeout=120,
    )
    elapsed = time.monotonic() - start
    try:
        assert install.returncode == 0, install.stderr
        # SC-001: install-to-working-CLI in under 1 minute for a local-tag
        # install (network clone time to a real remote is out of this budget).
        assert elapsed < 60, f"local-tag install took {elapsed:.1f}s, expected < 60s"

        assess_exe = _installed_assess_path()
        version_result = subprocess.run(
            [str(assess_exe), "--version"], capture_output=True, text=True, timeout=30,
        )
        assert version_result.returncode == 0
        assert version_result.stdout.strip()
    finally:
        subprocess.run(["uv", "tool", "uninstall", "assess-cli"], capture_output=True, text=True)


def test_install_from_nonexistent_tag_fails():
    install = subprocess.run(
        ["uv", "tool", "install", "assess-cli", "--force",
         "--from", f"git+{_repo_git_uri()}@v99.99.99-does-not-exist"],
        capture_output=True, text=True, timeout=60,
    )
    try:
        assert install.returncode != 0
    finally:
        # Should not have installed anything, but uninstall defensively in
        # case a partial/stale state was left by a prior failed run.
        subprocess.run(["uv", "tool", "uninstall", "assess-cli"], capture_output=True, text=True)
