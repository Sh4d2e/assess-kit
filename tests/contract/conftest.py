"""Shared contract-test harness: invokes a command across all three runtimes
against a scratch project directory and exposes parity-assertion helpers.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

RUNTIMES = ["bash", "powershell", "python"]


def _resolve_bash_exe() -> str:
    """Prefer Git Bash over any WSL bash.exe shim on PATH (WSL's bash cannot
    resolve Windows-style/forward-slash drive paths the way Git Bash can)."""
    for candidate in (
        "C:/Program Files/Git/usr/bin/bash.exe",
        "C:/Program Files/Git/bin/bash.exe",
    ):
        if Path(candidate).is_file():
            return candidate
    return "bash"


BASH_EXE = _resolve_bash_exe()

# command -> per-runtime script filename (relative to scripts/<runtime>/)
COMMANDS = {
    "assess-init": {
        "bash": "assess-init.sh",
        "powershell": "Assess-Init.ps1",
        "python": "assess_init.py",
    },
    "assess-provider-select": {
        "bash": "assess-provider-select.sh",
        "powershell": "Assess-ProviderSelect.ps1",
        "python": "assess_provider_select.py",
    },
    "assess-constitution": {
        "bash": "assess-constitution.sh",
        "powershell": "Assess-Constitution.ps1",
        "python": "assess_constitution.py",
    },
    "assess-define": {
        "bash": "assess-define.sh",
        "powershell": "Assess-Define.ps1",
        "python": "assess_define.py",
    },
    "assess-diagram": {
        "bash": "assess-diagram.sh",
        "powershell": "Assess-Diagram.ps1",
        "python": "assess_diagram.py",
    },
    "assess-review": {
        "bash": "assess-review.sh",
        "powershell": "Assess-Review.ps1",
        "python": "assess_review.py",
    },
    "assess-stride": {
        "bash": "assess-stride.sh",
        "powershell": "Assess-Stride.ps1",
        "python": "assess_stride.py",
    },
}


def script_path(command: str, runtime: str) -> Path:
    return REPO_ROOT / "scripts" / runtime / COMMANDS[command][runtime]


def run_command(command: str, runtime: str, project_root: Path, extra_args: Optional[list] = None):
    """Invoke COMMAND under RUNTIME against PROJECT_ROOT; returns CompletedProcess."""
    extra_args = extra_args or []
    script = script_path(command, runtime)
    if runtime == "bash":
        # Forward slashes avoid ambiguity between Windows backslashes and
        # shell escape sequences when bash.exe is invoked as a raw subprocess.
        cmd = [
            BASH_EXE, str(script).replace("\\", "/"),
            "--project-root", str(project_root).replace("\\", "/"),
            *extra_args,
        ]
    elif runtime == "powershell":
        cmd = [
            "powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", str(script), "--project-root", str(project_root), *extra_args,
        ]
    elif runtime == "python":
        cmd = [sys.executable, str(script), "--project-root", str(project_root), *extra_args]
    else:
        raise ValueError(f"unknown runtime: {runtime}")
    return subprocess.run(cmd, capture_output=True, text=True)


def parse_stdout_json(result) -> dict:
    """The CLI contract requires exactly one JSON object on stdout."""
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    assert len(lines) == 1, f"expected exactly one JSON line on stdout, got: {result.stdout!r}"
    return json.loads(lines[0])


@pytest.fixture
def scratch_project():
    tmp = Path(tempfile.mkdtemp(prefix="assess-contract-"))
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture(params=RUNTIMES)
def runtime(request):
    return request.param


def assert_parity(results: dict, ignore_keys: tuple = ()) -> None:
    """Assert every runtime in RESULTS (dict runtime -> parsed JSON) agrees on
    every key except ones known to legitimately vary (e.g. incidental IDs)."""
    baseline_runtime, baseline = next(iter(results.items()))
    for runtime_name, payload in results.items():
        for key, value in baseline.items():
            if key in ignore_keys:
                continue
            assert payload.get(key) == value, (
                f"parity mismatch on '{key}': {baseline_runtime}={value!r} vs {runtime_name}={payload.get(key)!r}"
            )
