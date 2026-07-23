---
name: "assess-diagram"
description: "Submit an existing network, dataflow, or architecture diagram to be included in the assessment."
argument-hint: "Path to a diagram file (Mermaid/PlantUML text, or an image)"
compatibility: "Requires an assess-kit project (.assess/ directory present) with an LLM provider already selected"
user-invocable: true
disable-model-invocation: false
---

## User Input

```text
$ARGUMENTS
```

## What this skill does

Stores a diagram file and associates it with the current assessment
(FR-010). No LLM interpretation of the diagram's content is required to call
the script — the script only stores/classifies the file; per
[research.md](../../../../specs/001-assess-cli-workflow/research.md) item 4
any visual interpretation happens separately if/when the diagram informs
`/assess.review`.

## Steps

1. If the user gave no input, ask for the path to the diagram file and
   which category it is: network, dataflow, architecture, or other.
2. Call the script for the host platform:
   - Bash: `scripts/bash/assess-diagram.sh --project-root . --file "<path>" --type <network|dataflow|architecture|other>`
   - PowerShell: `scripts/powershell/Assess-Diagram.ps1 --project-root . --file "<path>" --type <network|dataflow|architecture|other>`
   - Python: `scripts/python/assess_diagram.py --project-root . --file "<path>" --type <network|dataflow|architecture|other>`
3. If `status` is `"failed"`, tell the user the `failure_reason` and that
   prior diagrams are unaffected — offer to try a different file rather than
   retrying the same one blindly.
4. If `status` is `"accepted"`, confirm the `diagram_id` and `stored_path` to
   the user.
5. If the script returns `{"result": "blocked", ...}`, relay the exact
   `reason` and tell the user which command to run first.
