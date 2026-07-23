import json
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "python"))

import assess_common as c  # noqa: E402


@pytest.fixture
def project():
    tmp = Path(tempfile.mkdtemp())
    (tmp / ".assess" / "integrations").mkdir(parents=True)
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)


def test_resolve_root_returns_absolute_path(project):
    assert c.resolve_root(str(project)) == project.resolve()


def test_resolve_root_exits_on_missing_dir(project):
    with pytest.raises(SystemExit) as exc:
        c.resolve_root(str(project / "does-not-exist"))
    assert exc.value.code == c.EXIT_ERROR


def test_is_initialized(project):
    assert c.is_initialized(project) is True
    other = Path(tempfile.mkdtemp())
    assert c.is_initialized(other) is False
    shutil.rmtree(other, ignore_errors=True)


def test_has_provider_selected(project):
    assert c.has_provider_selected(project) is False
    (project / ".assess" / "integrations" / "provider.json").write_text("{}")
    assert c.has_provider_selected(project) is True


def test_assert_within_project_allows_assess(project):
    c.assert_within_project(project, project / ".assess" / "memory" / "log.jsonl")


def test_assert_within_project_rejects_outside(project):
    with pytest.raises(SystemExit) as exc:
        c.assert_within_project(project, project / "outside.txt")
    assert exc.value.code == c.EXIT_ERROR


def test_atomic_write_leaves_no_partial_file(project):
    target = project / ".assess" / "memory" / "foo.txt"
    c.atomic_write(target, "hello")
    assert target.read_text() == "hello"
    leftovers = list(target.parent.glob(".tmp.*"))
    assert leftovers == []


def test_atomic_write_overwrites(project):
    target = project / ".assess" / "memory" / "foo.txt"
    c.atomic_write(target, "v1")
    c.atomic_write(target, "v2")
    assert target.read_text() == "v2"


def test_log_entry_appends_one_json_line(project):
    c.log_entry(project, "assess-test", "success", "some/path.md")
    log_path = project / ".assess" / "memory" / "log.jsonl"
    lines = log_path.read_text().strip().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["command"] == "assess-test"
    assert entry["runtime"] == "python"
    assert entry["result"] == "success"
    assert entry["artifact_path"] == "some/path.md"
