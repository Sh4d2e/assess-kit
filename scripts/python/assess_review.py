#!/usr/bin/env python
"""assess-review: consolidate the definition and diagrams into elements.md

Elements themselves are identified by the calling skill's LLM (per
constitution Principle II, the script never performs that judgment) and
passed in via repeated --element "name|description|source" flags.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402


def count_open_questions(definition_state_path: Path) -> int:
    if not definition_state_path.is_file():
        return 0
    count = 0
    for line in definition_state_path.read_text(encoding="utf-8").splitlines():
        parts = line.split(c.TSV_DELIM)
        if parts[0] == "QUESTION" and len(parts) >= 3 and parts[2] == "open":
            count += 1
    return count


def render_markdown(elements: list) -> str:
    lines = ["# Elements", ""]
    if not elements:
        lines.append("_No elements identified yet._")
    for e in elements:
        lines.append(f"## {e['element_id']}: {e['name']}")
        lines.append(e["description"])
        lines.append(f"**Source**: {e['source']}")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--element", action="append", default=[])
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)
    c.require_initialized_and_provider(project_root, "assess-review")

    assessment_dir = project_root / ".assess" / "assessment"
    definition_state_path = assessment_dir / "definition.state"

    if not definition_state_path.is_file():
        c.log_entry(project_root, "assess-review", "blocked", None)
        c.emit_json({"result": "blocked", "reason": "no_definition"})
        return c.EXIT_BLOCKED

    elements = []
    for i, raw in enumerate(args.element, start=1):
        parts = raw.split("|", 2)
        if len(parts) != 3:
            c.emit_json({
                "result": "error",
                "reason": "invalid_element_format",
                "hint": "use name|description|source",
            })
            return c.EXIT_ERROR
        name, description, source = parts
        elements.append({
            "element_id": f"E-{i}",
            "name": name,
            "description": description,
            "source": source,
        })

    elements_state_path = assessment_dir / "elements.state"
    elements_md_path = assessment_dir / "elements.md"

    state_lines = [
        c.TSV_DELIM.join([
            "ELEMENT", e["element_id"], c.tsv_escape(e["name"]),
            c.tsv_escape(e["description"]), c.tsv_escape(e["source"]),
        ])
        for e in elements
    ]
    c.atomic_write(elements_state_path, "\n".join(state_lines) + ("\n" if state_lines else ""))
    c.atomic_write(elements_md_path, render_markdown(elements))

    open_count = count_open_questions(definition_state_path)
    warnings = []
    if open_count > 0:
        warnings.append({"type": "unresolved_open_questions", "count": open_count})

    c.log_entry(project_root, "assess-review", "success", ".assess/assessment/elements.md")
    c.emit_json({
        "result": "success",
        "elements_path": ".assess/assessment/elements.md",
        "element_count": len(elements),
        "warnings": warnings,
    })
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
