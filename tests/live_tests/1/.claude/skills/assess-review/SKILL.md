---
name: "assess-review"
description: "Consolidate the definition and any diagrams into a single traceable elements.md."
argument-hint: "(no arguments needed -- reads the existing definition and diagrams)"
compatibility: "Requires an assess-kit project with a completed system definition (run /assess.define first)"
user-invocable: true
disable-model-invocation: false
---

## User Input

```text
$ARGUMENTS
```

## What this skill does

Reads `.assess/assessment/definition.md` (and `diagrams/index.json` if any
diagrams were submitted) and produces `elements.md`: a consolidated list of
architectural components, data flows, and boundaries, each traceable back to
its source (FR-011, SC-004).

## Steps

1. Read `.assess/assessment/definition.md` and, if present,
   `.assess/assessment/diagrams/index.json` (only `status: "accepted"`
   diagrams).
2. Identify discrete elements: components, data flows, trust boundaries.
   For each one, record a short `name`, a one-sentence `description`, and a
   `source` — either the literal `definition`, or `diagram:<diagram_id>` for
   an accepted diagram it came from.
3. **Validate before persisting** (constitution Principle II): confirm your
   list matches `{"elements": [{"name": str, "description": str, "source": str}]}`
   per [`contracts/skill-output-schemas.md`](../../../../specs/001-assess-cli-workflow/contracts/skill-output-schemas.md)
   §assess-review — `source` must be `"definition"` or `"diagram:<id>"` for
   a diagram_id that actually exists in the index. Fix the list before
   calling the script if it doesn't hold.
4. Call the script for the host platform, one `--element` flag per element,
   each value formatted as `name|description|source` (avoid literal `|`
   characters inside name/description):
   - Bash: `scripts/bash/assess-review.sh --project-root . --element "Payment Gateway|Handles card transactions|definition" --element "..."`
   - PowerShell: `scripts/powershell/Assess-Review.ps1 --project-root . --element "..." --element "..."`
   - Python: `scripts/python/assess_review.py --project-root . --element "..." --element "..."`
5. If the script's `warnings` array includes `unresolved_open_questions`,
   tell the user how many flagged questions from `/assess.define` are still
   unanswered before they proceed to `/assess.stride`.
6. If the script returns `{"result": "blocked", "reason": "no_definition"}`,
   tell the user to run `/assess.define` first.
