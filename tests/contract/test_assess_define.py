from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def _setup(project, runtime):
    run_command("assess-init", runtime, project)
    run_command("assess-provider-select", runtime, project, ["--provider", "claude-code"])


def test_blocked_when_not_initialized(scratch_project, runtime):
    result = run_command(
        "assess-define", runtime, scratch_project, ["--description", "A system"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "not_initialized"}


def test_blocked_when_provider_not_selected(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    result = run_command(
        "assess-define", runtime, scratch_project, ["--description", "A system"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "provider_not_selected"}


def test_open_question_is_flagged(scratch_project, runtime):
    _setup(scratch_project, runtime)
    result = run_command(
        "assess-define", runtime, scratch_project,
        ["--description", "Payment API", "--open-question", "What is the retention period?"],
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["open_questions"] == [
        {"id": "OQ-1", "status": "open", "question": "What is the retention period?"}
    ]
    definition_path = scratch_project / ".assess" / "assessment" / "definition.md"
    assert definition_path.is_file()
    assert "Payment API" in definition_path.read_text()


def test_answer_resolves_open_question(scratch_project, runtime):
    _setup(scratch_project, runtime)
    run_command(
        "assess-define", runtime, scratch_project,
        ["--description", "Payment API", "--open-question", "What is the retention period?"],
    )
    result = run_command(
        "assess-define", runtime, scratch_project, ["--answer", "OQ-1=7 years"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["open_questions"] == [
        {"id": "OQ-1", "status": "resolved", "question": "What is the retention period?"}
    ]
    assert "7 years" in (scratch_project / ".assess" / "assessment" / "definition.md").read_text()


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        _setup(project, rt)
        result = run_command(
            "assess-define", rt, project,
            ["--description", "Payment API", "--framework", "PCI-DSS", "--open-question", "Retention?"],
        )
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
