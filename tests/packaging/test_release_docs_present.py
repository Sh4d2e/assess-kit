"""User Story 2: structural proxy for FR-006/FR-011 (release discoverability
and release notes). Cannot assert against live GitHub Releases state from
this repo's own test suite -- see specs/002-uv-tool-distribution/tasks.md
U2 / packaging-audit.md for why this is a deliberate, documented limit.
"""
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

VERSION_HEADING_RE = re.compile(r"^## \[\d+\.\d+\.\d+\]", re.MULTILINE)


def test_changelog_exists_with_a_real_version_heading():
    changelog = REPO_ROOT / "CHANGELOG.md"
    assert changelog.is_file()
    content = changelog.read_text(encoding="utf-8")
    assert "[Unreleased]" in content
    assert VERSION_HEADING_RE.search(content), (
        "CHANGELOG.md has no version heading matching '## [MAJOR.MINOR.PATCH]'"
    )


def test_releasing_doc_exists_and_documents_release_notes_step():
    releasing = REPO_ROOT / "RELEASING.md"
    assert releasing.is_file()
    content = releasing.read_text(encoding="utf-8")
    assert "GitHub Release" in content
    assert "CHANGELOG.md" in content
    assert "tag" in content.lower()
