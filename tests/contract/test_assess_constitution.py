from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def test_blocked_when_not_initialized(scratch_project, runtime):
    result = run_command("assess-constitution", runtime, scratch_project, ["--principles", "test"])
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "not_initialized"}


def test_creates_constitution_on_success(scratch_project, runtime):
    (scratch_project / ".assess").mkdir()
    result = run_command(
        "assess-constitution", runtime, scratch_project, ["--principles", "# Test Constitution"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["result"] == "success"
    assert payload["version"] == "1.0.0"
    constitution_path = scratch_project / ".assess" / "memory" / "constitution.md"
    assert constitution_path.is_file()
    assert "Test Constitution" in constitution_path.read_text()


def test_second_run_bumps_patch_version(scratch_project, runtime):
    (scratch_project / ".assess").mkdir()
    run_command("assess-constitution", runtime, scratch_project, ["--principles", "# v1"])
    result = run_command("assess-constitution", runtime, scratch_project, ["--principles", "# v2"])
    payload = parse_stdout_json(result)
    assert payload["version"] == "1.0.1"


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        (project / ".assess").mkdir()
        result = run_command("assess-constitution", rt, project, ["--principles", "# Parity Test"])
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
