import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from conftest import RUNTIMES, parse_stdout_json, run_command  # noqa: E402
import pytest  # noqa: E402


@pytest.mark.parametrize("rt", RUNTIMES)
def test_diagram_accept_then_fail_end_to_end(tmp_path, rt):
    project = tmp_path / rt
    project.mkdir()
    run_command("assess-init", rt, project)
    run_command("assess-provider-select", rt, project, ["--provider", "claude-code"])

    good_file = tmp_path / f"net-{rt}.mmd"
    good_file.write_text("graph TD; A-->B")
    accepted = parse_stdout_json(
        run_command("assess-diagram", rt, project, ["--file", str(good_file), "--type", "network"])
    )
    assert accepted["status"] == "accepted"

    failed = parse_stdout_json(
        run_command("assess-diagram", rt, project, ["--file", str(tmp_path / "missing.mmd")])
    )
    assert failed["status"] == "failed"

    index = json.loads((project / ".assess" / "assessment" / "diagrams" / "index.json").read_text())
    assert len(index["diagrams"]) == 2
    assert (project / index["diagrams"][0]["stored_path"]).is_file()
