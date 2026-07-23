import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "src"))

from assess_cli import _bundled  # noqa: E402


def test_bundled_scripts_python_dir_exists_and_has_expected_files():
    scripts_dir = _bundled.bundled_scripts_python_dir()
    assert scripts_dir.is_dir()
    expected = {
        "assess_common.py", "assess_init.py", "assess_provider_select.py",
        "assess_constitution.py", "assess_define.py", "assess_diagram.py",
        "assess_review.py", "assess_stride.py",
    }
    actual = {p.name for p in scripts_dir.iterdir()}
    assert expected.issubset(actual)


def test_bundled_templates_dir_exists_and_has_expected_content():
    templates_dir = _bundled.bundled_templates_dir()
    assert templates_dir.is_dir()
    assert (templates_dir / "provider-allow-list.json").is_file()
    assert (templates_dir / "assess-directory" / "templates" / "definition.md").is_file()
    assert (templates_dir / "provider-mappings" / "claude-code" / "assess-define" / "SKILL.md").is_file()


def test_ensure_scripts_on_path_adds_directory_once():
    # Deliberately does not assume a clean sys.path: when this test runs as
    # part of the full suite, an earlier test may have already triggered
    # ensure_scripts_on_path() for this exact directory, and that mutation
    # is process-global and persists across tests in the same pytest run.
    # The actual invariant is idempotency -- exactly one occurrence after
    # any number of calls -- not a delta relative to an unknown prior state.
    scripts_dir = str(_bundled.bundled_scripts_python_dir())
    _bundled.ensure_scripts_on_path()
    _bundled.ensure_scripts_on_path()
    assert sys.path.count(scripts_dir) == 1

    import assess_common  # noqa: F401  (proves the path insert actually works)
