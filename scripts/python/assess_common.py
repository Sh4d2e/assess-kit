"""Shared helpers for assess-kit Python scripts."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

EXIT_SUCCESS = 0
EXIT_ERROR = 1
EXIT_BLOCKED = 2

# Field delimiter for internal *.state TSV-like files. Deliberately NOT a tab:
# Bash's `read -r ... <<< "$line"` with IFS set to a whitespace character
# (tab/space/newline) collapses consecutive delimiters and silently drops
# empty middle fields. ASCII Unit Separator avoids that class of bug in all
# three runtimes and is never expected to appear in user-entered text.
TSV_DELIM = "\x1f"


def resolve_root(path: str) -> Path:
    p = Path(path)
    if not p.exists() or not p.is_dir():
        print(f'ERROR: project root "{path}" does not exist', file=sys.stderr)
        sys.exit(EXIT_ERROR)
    return p.resolve()


def assert_within_project(project_root: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    resolved = target.parent.resolve() / target.name
    assess_root = (project_root / ".assess").resolve()
    claude_root = (project_root / ".claude").resolve()
    try:
        resolved.relative_to(assess_root)
        return
    except ValueError:
        pass
    try:
        resolved.relative_to(claude_root)
        return
    except ValueError:
        pass
    print(f"ERROR: refusing to write outside .assess/ or .claude/: {resolved}", file=sys.stderr)
    sys.exit(EXIT_ERROR)


def is_initialized(project_root: Path) -> bool:
    return (project_root / ".assess").is_dir()


def has_provider_selected(project_root: Path) -> bool:
    return (project_root / ".assess" / "integrations" / "provider.json").is_file()


def require_initialized_and_provider(project_root: Path, command: str) -> None:
    if not is_initialized(project_root):
        # No .assess/ exists yet, so there is nowhere safe to log to.
        emit_json({"result": "blocked", "reason": "not_initialized"})
        sys.exit(EXIT_BLOCKED)
    if not has_provider_selected(project_root):
        log_entry(project_root, command, "blocked", None)
        emit_json({"result": "blocked", "reason": "provider_not_selected"})
        sys.exit(EXIT_BLOCKED)


def atomic_write(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp_path, target)
    except BaseException:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def log_entry(project_root: Path, command: str, result: str, artifact_path: Optional[str]) -> None:
    memory_dir = project_root / ".assess" / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": command,
        "runtime": "python",
        "result": result,
        "artifact_path": artifact_path,
    }
    with (memory_dir / "log.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry) + "\n")


def emit_json(payload: dict) -> None:
    print(json.dumps(payload))


def tsv_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


def tsv_unescape(value: str) -> str:
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            if nxt == "n":
                out.append("\n")
                i += 2
                continue
            if nxt == "t":
                out.append("\t")
                i += 2
                continue
            if nxt == "\\":
                out.append("\\")
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)
