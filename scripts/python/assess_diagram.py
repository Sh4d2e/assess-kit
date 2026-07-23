#!/usr/bin/env python
"""assess-diagram: store and associate a diagram with the current assessment

Internal state lives in diagrams.state (TSV, same pattern as definition.state);
diagrams/index.json is regenerated from it as the human/tool-facing artifact.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402

TEXT_EXTENSIONS = {".mmd", ".puml", ".plantuml", ".txt", ".md"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".svg", ".gif"}
ALLOWED_EXTENSIONS = TEXT_EXTENSIONS | IMAGE_EXTENSIONS


def load_state(path: Path) -> list:
    entries = []
    if not path.is_file():
        return entries
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        parts = line.split(c.TSV_DELIM)
        if parts[0] != "DIAGRAM" or len(parts) < 8:
            continue
        entries.append({
            "diagram_id": parts[1],
            "status": parts[2],
            "diagram_type": parts[3],
            "format": parts[4],
            "stored_path": c.tsv_unescape(parts[5]) or None,
            "source_filename": c.tsv_unescape(parts[6]),
            "failure_reason": c.tsv_unescape(parts[7]) if len(parts) > 7 and parts[7] else None,
            "added_at": parts[8] if len(parts) > 8 else "",
        })
    return entries


def save_state(path: Path, entries: list) -> None:
    lines = []
    for e in entries:
        lines.append(c.TSV_DELIM.join([
            "DIAGRAM",
            e["diagram_id"],
            e["status"],
            e["diagram_type"],
            e["format"],
            c.tsv_escape(e["stored_path"] or ""),
            c.tsv_escape(e["source_filename"]),
            c.tsv_escape(e["failure_reason"] or ""),
            e["added_at"],
        ]))
    c.atomic_write(path, "\n".join(lines) + ("\n" if lines else ""))


def render_index_json(entries: list) -> str:
    return json.dumps({"diagrams": entries}, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--file", required=True)
    parser.add_argument("--type", default="other", choices=["network", "dataflow", "architecture", "other"])
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)
    c.require_initialized_and_provider(project_root, "assess-diagram")

    assessment_dir = project_root / ".assess" / "assessment"
    diagrams_dir = assessment_dir / "diagrams"
    state_path = assessment_dir / "diagrams.state"
    index_path = diagrams_dir / "index.json"

    entries = load_state(state_path)
    next_id = len(entries) + 1
    diagram_id = f"D-{next_id}"
    added_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    source_path = Path(args.file)
    source_filename = source_path.name
    ext = source_path.suffix.lower()

    if not source_path.is_file():
        entry = {
            "diagram_id": diagram_id, "status": "failed", "diagram_type": args.type,
            "format": "unknown", "stored_path": None, "source_filename": source_filename,
            "failure_reason": "source file not found", "added_at": added_at,
        }
    elif ext not in ALLOWED_EXTENSIONS:
        entry = {
            "diagram_id": diagram_id, "status": "failed", "diagram_type": args.type,
            "format": "unknown", "stored_path": None, "source_filename": source_filename,
            "failure_reason": "unsupported file format", "added_at": added_at,
        }
    else:
        fmt = "text" if ext in TEXT_EXTENSIONS else "image"
        dest_name = f"{diagram_id}{ext}"
        diagrams_dir.mkdir(parents=True, exist_ok=True)
        dest_path = diagrams_dir / dest_name
        dest_path.write_bytes(source_path.read_bytes())
        entry = {
            "diagram_id": diagram_id, "status": "accepted", "diagram_type": args.type,
            "format": fmt, "stored_path": f".assess/assessment/diagrams/{dest_name}",
            "source_filename": source_filename, "failure_reason": None, "added_at": added_at,
        }

    entries.append(entry)
    save_state(state_path, entries)
    diagrams_dir.mkdir(parents=True, exist_ok=True)
    c.atomic_write(index_path, render_index_json(entries))

    c.log_entry(project_root, "assess-diagram", "success", entry.get("stored_path"))

    result = {"result": "success", "diagram_id": diagram_id, "status": entry["status"]}
    if entry["status"] == "accepted":
        result["stored_path"] = entry["stored_path"]
    else:
        result["failure_reason"] = entry["failure_reason"]
    c.emit_json(result)
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
