from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def _setup_with_elements(project, runtime):
    run_command("assess-init", runtime, project)
    run_command("assess-provider-select", runtime, project, ["--provider", "claude-code"])
    run_command("assess-define", runtime, project, ["--description", "A system"])
    run_command(
        "assess-review", runtime, project,
        ["--element", "Payment Gateway|Handles transactions|definition"],
    )


def test_blocked_when_not_initialized(scratch_project, runtime):
    result = run_command("assess-stride", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "not_initialized"}


def test_blocked_when_provider_not_selected(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    result = run_command("assess-stride", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "provider_not_selected"}


def test_blocked_without_elements(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    run_command("assess-provider-select", runtime, scratch_project, ["--provider", "claude-code"])
    result = run_command("assess-stride", runtime, scratch_project)
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "elements_missing", "hint": "run assess-review first"}


def test_valid_finding_produces_table_row(scratch_project, runtime):
    _setup_with_elements(scratch_project, runtime)
    result = run_command(
        "assess-stride", runtime, scratch_project,
        ["--finding", "E-1|Spoofing|Attacker impersonates the gateway"],
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["finding_count"] == 1
    table = (scratch_project / ".assess" / "assessment" / "stride-table.md").read_text()
    assert "Spoofing" in table
    assert "E-1" in table


def test_unknown_element_id_is_rejected(scratch_project, runtime):
    _setup_with_elements(scratch_project, runtime)
    result = run_command(
        "assess-stride", runtime, scratch_project,
        ["--finding", "E-99|Spoofing|whatever"],
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 1
    assert payload == {"result": "error", "reason": "unknown_element_id", "element_id": "E-99"}


def test_invalid_stride_category_is_rejected(scratch_project, runtime):
    _setup_with_elements(scratch_project, runtime)
    result = run_command(
        "assess-stride", runtime, scratch_project,
        ["--finding", "E-1|NotACategory|whatever"],
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 1
    assert payload["result"] == "error"
    assert payload["reason"] == "invalid_stride_category"


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        _setup_with_elements(project, rt)
        result = run_command(
            "assess-stride", rt, project,
            ["--finding", "E-1|Spoofing|Attacker impersonates the gateway"],
        )
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
