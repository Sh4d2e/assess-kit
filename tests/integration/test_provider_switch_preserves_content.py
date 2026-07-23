"""SC-005: switching or adding a new LLM provider requires no changes to
previously created assessment content. Since "claude-code" is currently the
only supported provider, this proves the property by re-running
assess-provider-select for the SAME provider (a config refresh/switch) and
asserting the assessment content is byte-identical -- the only realistic way
to exercise this without a second provider existing yet.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from conftest import RUNTIMES, parse_stdout_json, run_command  # noqa: E402
import pytest  # noqa: E402


@pytest.mark.parametrize("rt", RUNTIMES)
def test_provider_reselect_preserves_assessment_content(tmp_path, rt):
    project = tmp_path / rt
    project.mkdir()
    run_command("assess-init", rt, project)
    run_command("assess-provider-select", rt, project, ["--provider", "claude-code"])
    run_command(
        "assess-define", rt, project,
        ["--description", "Payment API", "--framework", "PCI-DSS", "--open-question", "Retention?"],
    )
    run_command(
        "assess-review", rt, project,
        ["--element", "Payment Gateway|Handles transactions|definition"],
    )
    run_command(
        "assess-stride", rt, project,
        ["--finding", "E-1|Spoofing|Attacker impersonates the gateway"],
    )

    assessment_dir = project / ".assess" / "assessment"
    tracked_files = [
        assessment_dir / "definition.md",
        assessment_dir / "definition.state",
        assessment_dir / "elements.md",
        assessment_dir / "elements.state",
        assessment_dir / "stride-table.md",
        assessment_dir / "stride.state",
    ]
    before = {f: f.read_bytes() for f in tracked_files}

    reselect_result = run_command(
        "assess-provider-select", rt, project, ["--provider", "claude-code"]
    )
    payload = parse_stdout_json(reselect_result)
    assert reselect_result.returncode == 0
    assert payload["provider_id"] == "claude-code"

    for f in tracked_files:
        assert f.read_bytes() == before[f], f"{f} changed after provider re-selection"
