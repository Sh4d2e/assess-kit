#!/usr/bin/env python
"""assess-stride: map elements.md rows to the STRIDE methodology"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402

STRIDE_CATEGORIES = {
    "Spoofing", "Tampering", "Repudiation",
    "Information Disclosure", "Denial of Service", "Elevation of Privilege",
}


def load_element_ids(elements_state_path: Path) -> set:
    ids = set()
    if not elements_state_path.is_file():
        return ids
    for line in elements_state_path.read_text(encoding="utf-8").splitlines():
        parts = line.split(c.TSV_DELIM)
        if parts[0] == "ELEMENT" and len(parts) >= 2:
            ids.add(parts[1])
    return ids


def render_markdown(findings: list) -> str:
    lines = [
        "# STRIDE Findings", "",
        "| STRIDE Category | Element | Potential Risk | Notes |",
        "|---|---|---|---|",
    ]
    for f in findings:
        notes = f.get("notes") or ""
        lines.append(f"| {f['stride_category']} | {f['element_id']} | {f['potential_risk']} | {notes} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--finding", action="append", default=[])
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)
    c.require_initialized_and_provider(project_root, "assess-stride")

    assessment_dir = project_root / ".assess" / "assessment"
    elements_state_path = assessment_dir / "elements.state"

    if not elements_state_path.is_file():
        c.log_entry(project_root, "assess-stride", "blocked", None)
        c.emit_json({"result": "blocked", "reason": "elements_missing", "hint": "run assess-review first"})
        return c.EXIT_BLOCKED

    valid_element_ids = load_element_ids(elements_state_path)

    findings = []
    for raw in args.finding:
        parts = raw.split("|", 2)
        if len(parts) != 3:
            c.emit_json({
                "result": "error",
                "reason": "invalid_finding_format",
                "hint": "use element_id|stride_category|potential_risk",
            })
            return c.EXIT_ERROR
        element_id, stride_category, potential_risk = parts
        if element_id not in valid_element_ids:
            c.emit_json({"result": "error", "reason": "unknown_element_id", "element_id": element_id})
            return c.EXIT_ERROR
        if stride_category not in STRIDE_CATEGORIES:
            c.emit_json({
                "result": "error",
                "reason": "invalid_stride_category",
                "stride_category": stride_category,
                "allowed": sorted(STRIDE_CATEGORIES),
            })
            return c.EXIT_ERROR
        findings.append({
            "element_id": element_id,
            "stride_category": stride_category,
            "potential_risk": potential_risk,
            "notes": None,
        })

    stride_state_path = assessment_dir / "stride.state"
    stride_md_path = assessment_dir / "stride-table.md"

    state_lines = [
        c.TSV_DELIM.join([
            "FINDING", f["element_id"], f["stride_category"],
            c.tsv_escape(f["potential_risk"]), c.tsv_escape(f["notes"] or ""),
        ])
        for f in findings
    ]
    c.atomic_write(stride_state_path, "\n".join(state_lines) + ("\n" if state_lines else ""))
    c.atomic_write(stride_md_path, render_markdown(findings))

    c.log_entry(project_root, "assess-stride", "success", ".assess/assessment/stride-table.md")
    c.emit_json({
        "result": "success",
        "stride_table_path": ".assess/assessment/stride-table.md",
        "finding_count": len(findings),
    })
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
