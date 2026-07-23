"""Runs the full init -> provider-select -> constitution -> define -> diagram
-> review -> stride sequence entirely through `python -m assess_cli.cli`
dispatch, asserting the same artifacts feature 001's test_stride_flow.py
asserts for direct script invocation.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_assess_cli(subcommand: str, project_root: Path, extra_args=None):
    extra_args = extra_args or []
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    cmd = [
        sys.executable, "-m", "assess_cli.cli", subcommand,
        "--project-root", str(project_root), *extra_args,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, env=env)


def parse_json(result):
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    assert len(lines) == 1, f"expected exactly one JSON line, got: {result.stdout!r}"
    return json.loads(lines[0])


def test_full_workflow_through_installed_cli(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    init_payload = parse_json(run_assess_cli("init", project))
    assert init_payload["result"] == "success"

    select_payload = parse_json(run_assess_cli("provider-select", project, ["--provider", "claude-code"]))
    assert select_payload["provider_id"] == "claude-code"

    const_payload = parse_json(run_assess_cli("constitution", project, ["--principles", "# Test Constitution"]))
    assert const_payload["result"] == "success"

    diagram_file = tmp_path / "net.mmd"
    diagram_file.write_text("graph TD; A-->B")
    diagram_payload = parse_json(run_assess_cli("diagram", project, ["--file", str(diagram_file), "--type", "network"]))
    assert diagram_payload["status"] == "accepted"

    define_payload = parse_json(run_assess_cli(
        "define", project,
        ["--description", "Payment API", "--framework", "PCI-DSS", "--open-question", "Retention period?"],
    ))
    assert define_payload["open_questions"][0]["status"] == "open"

    review_payload = parse_json(run_assess_cli(
        "review", project, ["--element", "Payment Gateway|Handles transactions|definition"],
    ))
    assert review_payload["element_count"] == 1
    assert review_payload["warnings"][0]["type"] == "unresolved_open_questions"

    stride_payload = parse_json(run_assess_cli(
        "stride", project, ["--finding", "E-1|Spoofing|Attacker impersonates the gateway"],
    ))
    assert stride_payload["finding_count"] == 1

    # Same artifacts feature 001's direct-script flow produces
    assessment_dir = project / ".assess" / "assessment"
    assert (assessment_dir / "definition.md").is_file()
    assert (assessment_dir / "elements.md").is_file()
    assert (assessment_dir / "stride-table.md").is_file()
    assert (project / ".assess" / "memory" / "constitution.md").is_file()
    assert (project / ".claude" / "skills" / "assess-constitution" / "SKILL.md").is_file()

    log_lines = (project / ".assess" / "memory" / "log.jsonl").read_text().strip().splitlines()
    assert len(log_lines) == 7  # init, provider-select, constitution, diagram, define, review, stride
    for line in log_lines:
        entry = json.loads(line)
        assert entry["runtime"] == "python"
