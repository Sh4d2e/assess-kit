from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def _setup(project, runtime):
    run_command("assess-init", runtime, project)
    run_command("assess-provider-select", runtime, project, ["--provider", "claude-code"])


def test_blocked_when_not_initialized(scratch_project, runtime):
    result = run_command("assess-review", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "not_initialized"}


def test_blocked_when_provider_not_selected(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    result = run_command("assess-review", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "provider_not_selected"}


def test_blocked_without_definition(scratch_project, runtime):
    _setup(scratch_project, runtime)
    result = run_command("assess-review", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "no_definition"}


def test_review_with_no_open_questions_has_no_warnings(scratch_project, runtime):
    _setup(scratch_project, runtime)
    run_command("assess-define", runtime, scratch_project, ["--description", "A system"])
    result = run_command(
        "assess-review", runtime, scratch_project,
        ["--element", "Component A|Does a thing|definition"],
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["element_count"] == 1
    assert payload["warnings"] == []


def test_review_warns_about_unresolved_open_questions(scratch_project, runtime):
    _setup(scratch_project, runtime)
    run_command(
        "assess-define", runtime, scratch_project,
        ["--description", "A system", "--open-question", "What is X?"],
    )
    result = run_command(
        "assess-review", runtime, scratch_project,
        ["--element", "Component A|Does a thing|definition"],
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["warnings"] == [{"type": "unresolved_open_questions", "count": 1}]
    elements_md = (scratch_project / ".assess" / "assessment" / "elements.md").read_text()
    assert "Component A" in elements_md


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        _setup(project, rt)
        run_command("assess-define", rt, project, ["--description", "A system"])
        result = run_command(
            "assess-review", rt, project,
            ["--element", "Component A|Does a thing|definition"],
        )
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
