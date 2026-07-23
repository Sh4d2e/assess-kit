#!/usr/bin/env python
"""assess-define: persist a system definition and its flagged open questions

Internal state is kept in a TSV state file (definition.state) rather than
JSON so that Bash, PowerShell, and Python can all read/write it without a
JSON library dependency in Bash. definition.md is the human-facing artifact,
regenerated from the state file on every run.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402


def load_state(path: Path) -> dict:
    data = {"description": "", "frameworks": [], "open_questions": []}
    if not path.is_file():
        return data
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        parts = line.split(c.TSV_DELIM)
        if parts[0] == "DESCRIPTION" and len(parts) >= 2:
            data["description"] = c.tsv_unescape(parts[1])
        elif parts[0] == "FRAMEWORK" and len(parts) >= 2:
            data["frameworks"].append(c.tsv_unescape(parts[1]))
        elif parts[0] == "QUESTION" and len(parts) >= 5:
            data["open_questions"].append({
                "id": parts[1],
                "status": parts[2],
                "question": c.tsv_unescape(parts[3]),
                "answer": c.tsv_unescape(parts[4]) if parts[4] else None,
            })
    return data


def save_state(path: Path, data: dict) -> None:
    d = c.TSV_DELIM
    lines = [f"DESCRIPTION{d}{c.tsv_escape(data['description'])}"]
    for fw in data["frameworks"]:
        lines.append(f"FRAMEWORK{d}{c.tsv_escape(fw)}")
    for q in data["open_questions"]:
        answer = c.tsv_escape(q["answer"]) if q.get("answer") else ""
        lines.append(f"QUESTION{d}{q['id']}{d}{q['status']}{d}{c.tsv_escape(q['question'])}{d}{answer}")
    c.atomic_write(path, "\n".join(lines) + "\n")


def render_markdown(data: dict) -> str:
    lines = ["# System Definition", "", data.get("description", ""), ""]
    frameworks = data.get("frameworks", [])
    if frameworks:
        lines.append("## Compliance Frameworks")
        lines.extend(f"- {fw}" for fw in frameworks)
        lines.append("")
    lines.append("## Open Questions")
    questions = data.get("open_questions", [])
    if not questions:
        lines.append("_None._")
    for q in questions:
        answer = f" — **Answer**: {q['answer']}" if q.get("answer") else ""
        lines.append(f"- **{q['id']}** [{q['status']}]: {q['question']}{answer}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--description")
    parser.add_argument("--framework", action="append", default=[])
    parser.add_argument("--open-question", action="append", default=[])
    parser.add_argument("--answer", action="append", default=[])
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)
    c.require_initialized_and_provider(project_root, "assess-define")

    assessment_dir = project_root / ".assess" / "assessment"
    state_path = assessment_dir / "definition.state"
    md_path = assessment_dir / "definition.md"

    data = load_state(state_path)

    if args.description is not None:
        data["description"] = args.description
    for fw in args.framework:
        if fw not in data["frameworks"]:
            data["frameworks"].append(fw)

    next_id = len(data["open_questions"]) + 1
    for question_text in args.open_question:
        data["open_questions"].append({
            "id": f"OQ-{next_id}",
            "question": question_text,
            "status": "open",
            "answer": None,
        })
        next_id += 1

    for answer_arg in args.answer:
        if "=" not in answer_arg:
            c.emit_json({"result": "error", "reason": "invalid_answer_format", "hint": "use OQ-1=text"})
            return c.EXIT_ERROR
        qid, answer_text = answer_arg.split("=", 1)
        match = next((q for q in data["open_questions"] if q["id"] == qid), None)
        if match is None:
            c.emit_json({"result": "error", "reason": "unknown_question_id", "question_id": qid})
            return c.EXIT_ERROR
        match["status"] = "resolved"
        match["answer"] = answer_text

    save_state(state_path, data)
    c.atomic_write(md_path, render_markdown(data))

    c.log_entry(project_root, "assess-define", "success", ".assess/assessment/definition.md")
    open_questions_json = [
        {"id": q["id"], "status": q["status"], "question": q["question"]}
        for q in data["open_questions"]
    ]
    c.emit_json({
        "result": "success",
        "definition_path": ".assess/assessment/definition.md",
        "open_questions": open_questions_json,
    })
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
