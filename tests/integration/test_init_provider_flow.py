import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contract"))
from conftest import RUNTIMES, parse_stdout_json, run_command  # noqa: E402
import pytest  # noqa: E402


@pytest.mark.parametrize("rt", RUNTIMES)
def test_init_then_provider_select_end_to_end(tmp_path, rt):
    project = tmp_path / rt
    project.mkdir()

    init_result = run_command("assess-init", rt, project)
    init_payload = parse_stdout_json(init_result)
    assert init_result.returncode == 0
    assert init_payload["result"] == "success"

    select_result = run_command(
        "assess-provider-select", rt, project, ["--provider", "claude-code"]
    )
    select_payload = parse_stdout_json(select_result)
    assert select_result.returncode == 0
    assert select_payload["provider_id"] == "claude-code"

    assert (project / ".assess").is_dir()
    assert (project / ".claude" / "skills").is_dir()
    log_lines = (project / ".assess" / "memory" / "log.jsonl").read_text().strip().splitlines()
    assert len(log_lines) == 2
