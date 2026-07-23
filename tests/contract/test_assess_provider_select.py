from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def test_blocked_when_not_initialized(scratch_project, runtime):
    result = run_command(
        "assess-provider-select", runtime, scratch_project, ["--provider", "claude-code"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "not_initialized"}


def test_unsupported_provider_is_blocked(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    result = run_command(
        "assess-provider-select", runtime, scratch_project, ["--provider", "some-other-llm"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload["result"] == "blocked"
    assert payload["reason"] == "unsupported_provider"
    assert "claude-code" in payload["supported_providers"]
    assert not (scratch_project / ".claude").exists()


def test_supported_provider_creates_claude_dir(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    result = run_command(
        "assess-provider-select", runtime, scratch_project, ["--provider", "claude-code"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload == {
        "result": "success",
        "provider_id": "claude-code",
        "skill_mapping_path": ".claude",
    }
    assert (scratch_project / ".claude" / "skills" / "assess-constitution" / "SKILL.md").is_file()
    assert (scratch_project / ".assess" / "integrations" / "provider.json").is_file()


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        run_command("assess-init", rt, project)
        result = run_command(
            "assess-provider-select", rt, project, ["--provider", "claude-code"]
        )
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
