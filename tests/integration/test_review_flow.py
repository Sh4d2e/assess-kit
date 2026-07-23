import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from conftest import RUNTIMES, parse_stdout_json, run_command  # noqa: E402
import pytest  # noqa: E402


@pytest.mark.parametrize("rt", RUNTIMES)
def test_define_then_review_end_to_end(tmp_path, rt):
    project = tmp_path / rt
    project.mkdir()
    run_command("assess-init", rt, project)
    run_command("assess-provider-select", rt, project, ["--provider", "claude-code"])
    run_command(
        "assess-define", rt, project,
        ["--description", "Payment API", "--open-question", "Retention period?"],
    )

    review_result = run_command(
        "assess-review", rt, project,
        [
            "--element", "Payment Gateway|Handles transactions|definition",
            "--element", "Database|Stores records|definition",
        ],
    )
    payload = parse_stdout_json(review_result)
    assert review_result.returncode == 0
    assert payload["element_count"] == 2
    assert payload["warnings"][0]["type"] == "unresolved_open_questions"

    elements_md = (project / ".assess" / "assessment" / "elements.md").read_text()
    assert "Payment Gateway" in elements_md
    assert "Database" in elements_md
