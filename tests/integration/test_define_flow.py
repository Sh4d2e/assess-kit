import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from conftest import RUNTIMES, parse_stdout_json, run_command  # noqa: E402
import pytest  # noqa: E402


@pytest.mark.parametrize("rt", RUNTIMES)
def test_define_then_answer_end_to_end(tmp_path, rt):
    project = tmp_path / rt
    project.mkdir()
    run_command("assess-init", rt, project)
    run_command("assess-provider-select", rt, project, ["--provider", "claude-code"])

    define_result = run_command(
        "assess-define", rt, project,
        [
            "--description", "Customer payment API, PCI-DSS scoped.",
            "--framework", "PCI-DSS",
            "--open-question", "How long is transaction data retained?",
        ],
    )
    define_payload = parse_stdout_json(define_result)
    assert define_result.returncode == 0
    assert define_payload["open_questions"][0]["status"] == "open"

    answer_result = run_command(
        "assess-define", rt, project, ["--answer", "OQ-1=90 days"]
    )
    answer_payload = parse_stdout_json(answer_result)
    assert answer_result.returncode == 0
    assert answer_payload["open_questions"][0]["status"] == "resolved"

    definition_md = (project / ".assess" / "assessment" / "definition.md").read_text()
    assert "PCI-DSS" in definition_md
    assert "90 days" in definition_md
