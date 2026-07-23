from conftest import RUNTIMES, assert_parity, parse_stdout_json, run_command


def _setup(project, runtime):
    run_command("assess-init", runtime, project)
    run_command("assess-provider-select", runtime, project, ["--provider", "claude-code"])


def test_blocked_when_not_initialized(scratch_project, runtime):
    diagram_file = scratch_project.parent / "net.mmd"
    diagram_file.write_text("graph TD; A-->B")
    result = run_command(
        "assess-diagram", runtime, scratch_project, ["--file", str(diagram_file)]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "not_initialized"}


def test_blocked_when_provider_not_selected(scratch_project, runtime):
    run_command("assess-init", runtime, scratch_project)
    diagram_file = scratch_project.parent / "net.mmd"
    diagram_file.write_text("graph TD; A-->B")
    result = run_command(
        "assess-diagram", runtime, scratch_project, ["--file", str(diagram_file)]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 2
    assert payload == {"result": "blocked", "reason": "provider_not_selected"}


def test_accepted_diagram_is_stored(scratch_project, runtime):
    _setup(scratch_project, runtime)
    diagram_file = scratch_project.parent / "net.mmd"
    diagram_file.write_text("graph TD; A-->B")
    result = run_command(
        "assess-diagram", runtime, scratch_project, ["--file", str(diagram_file), "--type", "network"]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["status"] == "accepted"
    assert payload["diagram_id"] == "D-1"
    stored = scratch_project / payload["stored_path"]
    assert stored.is_file()


def test_failed_diagram_does_not_discard_prior_ones(scratch_project, runtime):
    _setup(scratch_project, runtime)
    good_file = scratch_project.parent / "net.mmd"
    good_file.write_text("graph TD; A-->B")
    run_command("assess-diagram", runtime, scratch_project, ["--file", str(good_file)])

    bad_result = run_command(
        "assess-diagram", runtime, scratch_project, ["--file", str(scratch_project.parent / "missing.mmd")]
    )
    bad_payload = parse_stdout_json(bad_result)
    assert bad_result.returncode == 0
    assert bad_payload["status"] == "failed"
    assert bad_payload["failure_reason"] == "source file not found"

    index_path = scratch_project / ".assess" / "assessment" / "diagrams" / "index.json"
    import json
    index = json.loads(index_path.read_text())
    assert len(index["diagrams"]) == 2
    assert index["diagrams"][0]["status"] == "accepted"
    assert index["diagrams"][1]["status"] == "failed"


def test_unsupported_extension_is_failed(scratch_project, runtime):
    _setup(scratch_project, runtime)
    bad_file = scratch_project.parent / "diagram.exe"
    bad_file.write_bytes(b"not a diagram")
    result = run_command(
        "assess-diagram", runtime, scratch_project, ["--file", str(bad_file)]
    )
    payload = parse_stdout_json(result)
    assert result.returncode == 0
    assert payload["status"] == "failed"
    assert payload["failure_reason"] == "unsupported file format"


def test_parity_across_runtimes(scratch_project):
    results = {}
    for rt in RUNTIMES:
        project = scratch_project / rt
        project.mkdir()
        _setup(project, rt)
        diagram_file = scratch_project / f"net-{rt}.mmd"
        diagram_file.write_text("graph TD; A-->B")
        result = run_command(
            "assess-diagram", rt, project, ["--file", str(diagram_file), "--type", "network"]
        )
        results[rt] = parse_stdout_json(result)
    assert_parity(results)
