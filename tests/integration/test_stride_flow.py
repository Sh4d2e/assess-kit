import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from conftest import RUNTIMES, parse_stdout_json, run_command  # noqa: E402
import pytest  # noqa: E402


@pytest.mark.parametrize("rt", RUNTIMES)
def test_full_workflow_through_stride(tmp_path, rt):
    project = tmp_path / rt
    project.mkdir()
    run_command("assess-init", rt, project)
    run_command("assess-provider-select", rt, project, ["--provider", "claude-code"])
    run_command("assess-define", rt, project, ["--description", "Payment API"])

    # Running stride before review must be blocked even though init+provider are done.
    early = parse_stdout_json(run_command("assess-stride", rt, project))
    assert early["reason"] == "elements_missing"

    run_command(
        "assess-review", rt, project,
        ["--element", "Payment Gateway|Handles transactions|definition"],
    )
    stride_result = run_command(
        "assess-stride", rt, project,
        [
            "--finding", "E-1|Spoofing|Attacker impersonates the gateway",
            "--finding", "E-1|Tampering|Payload altered in transit",
        ],
    )
    payload = parse_stdout_json(stride_result)
    assert stride_result.returncode == 0
    assert payload["finding_count"] == 2

    table = (project / ".assess" / "assessment" / "stride-table.md").read_text()
    assert "Spoofing" in table
    assert "Tampering" in table

    log_lines = (project / ".assess" / "memory" / "log.jsonl").read_text().strip().splitlines()
    assert len(log_lines) == 6  # init, provider-select, define, stride(blocked), review, stride(success)
