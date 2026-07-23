"""Dispatch-parity contract test (feature 002): `assess <subcommand> [args]`
via `python -m assess_cli.cli` MUST produce byte-identical stdout JSON and
exit code to `python scripts/python/assess_<subcommand>.py [args]` directly.
See specs/002-uv-tool-distribution/contracts/cli-entry-point.md.

Invoked as a subprocess (not an in-process call) for full isolation from
assess_cli.cli's sys.argv/sys.path mutations, matching feature 001's own
contract-test style.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

from conftest import assert_parity, run_command  # noqa: E402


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


def _setup(project):
    run_command("assess-init", "python", project)
    run_command("assess-provider-select", "python", project, ["--provider", "claude-code"])


@pytest.mark.parametrize(
    "subcommand,extra_args",
    [
        ("init", []),
        ("provider-select", ["--provider", "claude-code"]),
        ("constitution", ["--principles", "# Test"]),
        ("define", ["--description", "A system", "--framework", "PCI-DSS"]),
        ("review", ["--element", "Comp A|Does a thing|definition"]),
        ("stride", ["--finding", "E-1|Spoofing|whatever"]),
    ],
)
def test_success_path_parity(tmp_path, subcommand, extra_args):
    """Success-path parity for commands that can meaningfully succeed given
    a fresh, fully-set-up project (init/provider-select/constitution need no
    prior state; define/review/stride are exercised after the pipeline
    they depend on has been primed via direct-script calls)."""
    cli_project = tmp_path / "cli"
    direct_project = tmp_path / "direct"
    cli_project.mkdir()
    direct_project.mkdir()

    if subcommand not in ("init",):
        _setup(cli_project)
        _setup(direct_project)
    if subcommand in ("define", "review", "stride"):
        for p in (cli_project, direct_project):
            run_command("assess-define", "python", p, ["--description", "A system"])
    if subcommand == "review":
        pass  # review itself is the command under test
    if subcommand == "stride":
        for p in (cli_project, direct_project):
            run_command("assess-review", "python", p, ["--element", "Comp A|Does a thing|definition"])

    cli_result = run_assess_cli(subcommand, cli_project, extra_args)
    direct_result = run_command(f"assess-{subcommand}", "python", direct_project, extra_args)

    cli_payload = parse_json(cli_result)
    direct_payload = parse_json(direct_result)
    assert cli_result.returncode == direct_result.returncode
    assert_parity({"cli": cli_payload, "direct": direct_payload})


def test_blocked_scenario_parity_not_initialized(tmp_path):
    """FR-010: blocked/error parity, not just success-path parity."""
    cli_project = tmp_path / "cli"
    direct_project = tmp_path / "direct"
    cli_project.mkdir()
    direct_project.mkdir()

    cli_result = run_assess_cli("define", cli_project, ["--description", "x"])
    direct_result = run_command("assess-define", "python", direct_project, ["--description", "x"])

    cli_payload = parse_json(cli_result)
    direct_payload = parse_json(direct_result)
    assert cli_result.returncode == direct_result.returncode == 2
    assert cli_payload == direct_payload == {"result": "blocked", "reason": "not_initialized"}


def test_blocked_scenario_parity_elements_missing(tmp_path):
    cli_project = tmp_path / "cli"
    direct_project = tmp_path / "direct"
    cli_project.mkdir()
    direct_project.mkdir()
    _setup(cli_project)
    _setup(direct_project)

    cli_result = run_assess_cli("stride", cli_project)
    direct_result = run_command("assess-stride", "python", direct_project)

    cli_payload = parse_json(cli_result)
    direct_payload = parse_json(direct_result)
    assert cli_result.returncode == direct_result.returncode == 2
    assert cli_payload == direct_payload == {
        "result": "blocked", "reason": "elements_missing", "hint": "run assess-review first",
    }


def test_error_scenario_parity_invalid_finding_format(tmp_path):
    cli_project = tmp_path / "cli"
    direct_project = tmp_path / "direct"
    cli_project.mkdir()
    direct_project.mkdir()
    _setup(cli_project)
    _setup(direct_project)
    for p in (cli_project, direct_project):
        run_command("assess-define", "python", p, ["--description", "A system"])
        run_command("assess-review", "python", p, ["--element", "Comp A|Does a thing|definition"])

    cli_result = run_assess_cli("stride", cli_project, ["--finding", "not-a-valid-finding"])
    direct_result = run_command("assess-stride", "python", direct_project, ["--finding", "not-a-valid-finding"])

    cli_payload = parse_json(cli_result)
    direct_payload = parse_json(direct_result)
    assert cli_result.returncode == direct_result.returncode == 1
    assert cli_payload == direct_payload


def test_unknown_subcommand_exits_2():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run(
        [sys.executable, "-m", "assess_cli.cli", "bogus"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 2
    assert "invalid choice" in result.stderr


def test_version_flag_prints_version():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run(
        [sys.executable, "-m", "assess_cli.cli", "--version"],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0
    assert result.stdout.strip()
