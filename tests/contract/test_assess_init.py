from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def test_init_creates_assess_dir(scratch_project, runtime):
    result = run_command("assess-init", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["result"] == "success"
    assert sorted(payload["created"]) == sorted(
        ["integrations", "memory", "scripts", "templates", "workflows"]
    )
    for sub in ("integrations", "memory", "scripts", "templates", "workflows"):
        assert (scratch_project / ".assess" / sub).is_dir(), sub


def test_reinit_is_blocked_without_data_loss(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    marker = scratch_project / ".assess" / "memory" / "marker.txt"
    marker.write_text("do not delete me")

    result = run_command("assess-init", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "already_initialized", "assess_dir": ".assess"}
    assert marker.is_file()
    assert marker.read_text() == "do not delete me"


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        result = run_command("assess-init", rt, project)
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
