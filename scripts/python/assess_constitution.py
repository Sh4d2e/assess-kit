#!/usr/bin/env python
"""assess-constitution: create/update .assess/memory/constitution.md"""
import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402

VERSION_RE = re.compile(r"\*\*Version\*\*: (\d+)\.(\d+)\.(\d+)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--principles")
    parser.add_argument("--principles-file")
    parser.add_argument("--bump", default="patch", choices=["major", "minor", "patch"])
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)

    if not c.is_initialized(project_root):
        c.emit_json({"result": "blocked", "reason": "not_initialized"})
        return c.EXIT_BLOCKED

    if not args.principles and not args.principles_file:
        c.emit_json({
            "result": "error",
            "reason": "missing_principles",
            "hint": "pass --principles or --principles-file",
        })
        return c.EXIT_ERROR

    if args.principles_file:
        principles_content = Path(args.principles_file).read_text(encoding="utf-8")
    else:
        principles_content = args.principles

    constitution_path = project_root / ".assess" / "memory" / "constitution.md"

    version = "1.0.0"
    if constitution_path.is_file():
        match = VERSION_RE.search(constitution_path.read_text(encoding="utf-8"))
        if match:
            major, minor, patch = (int(x) for x in match.groups())
            if args.bump == "major":
                major, minor, patch = major + 1, 0, 0
            elif args.bump == "minor":
                minor, patch = minor + 1, 0
            else:
                patch += 1
            version = f"{major}.{minor}.{patch}"

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    content = f"{principles_content}\n\n**Version**: {version} | **Last Amended**: {today}\n"
    c.atomic_write(constitution_path, content)

    assessment_dir = project_root / ".assess" / "assessment"
    downstream = [
        name
        for name in ("definition.md", "elements.md", "stride-table.md")
        if (assessment_dir / name).is_file()
    ]

    c.log_entry(project_root, "assess-constitution", "success", ".assess/memory/constitution.md")
    c.emit_json({
        "result": "success",
        "constitution_path": ".assess/memory/constitution.md",
        "version": version,
        "downstream_artifacts_warning": downstream,
    })
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
