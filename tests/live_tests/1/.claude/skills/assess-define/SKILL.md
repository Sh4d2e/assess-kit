---
name: "assess-define"
description: "Define the software and/or system(s) being assessed in text form, including compliance frameworks in scope."
argument-hint: "Free-text description of the system(s) being assessed"
compatibility: "Requires an assess-kit project (.assess/ directory present) with an LLM provider already selected"
user-invocable: true
disable-model-invocation: false
---

## User Input

```text
$ARGUMENTS
```

## What this skill does

Captures a free-text system definition (FR-008), including any compliance
frameworks (PCI-DSS, ISO-27001, SOC2, etc.) the assessor names, and flags
any information gaps as open questions the assessor must answer before
`/assess.review` (FR-009).

## Steps

1. If the user gave no input, ask them to describe the system(s) being
   assessed as thoroughly as possible, including compliance frameworks.
2. Read the description and identify:
   - `frameworks`: any named compliance frameworks (exact names as given).
   - `open_questions`: concrete gaps that block a complete assessment (e.g.
     missing trust boundaries, undefined data classification, no stated
     hosting environment). Do not invent frameworks or gaps that were not
     implied by the input.
3. **Validate before persisting** (constitution Principle II): confirm your
   analysis matches `{"frameworks": [...strings], "open_questions": [...strings]}`
   per [`contracts/skill-output-schemas.md`](../../../../specs/001-assess-cli-workflow/contracts/skill-output-schemas.md)
   §assess-define — both fields must be arrays of strings (possibly empty).
   If the shape doesn't hold, redo the analysis before calling the script.
4. Call the script for the host platform, passing the full description and
   one `--framework`/`--open-question` flag per identified item:
   - Bash: `scripts/bash/assess-define.sh --project-root . --description "<text>" --framework "<fw>" --open-question "<gap>"`
   - PowerShell: `scripts/powershell/Assess-Define.ps1 --project-root . --description "<text>" --framework "<fw>" --open-question "<gap>"`
   - Python: `scripts/python/assess_define.py --project-root . --description "<text>" --framework "<fw>" --open-question "<gap>"`
5. Report the resulting `open_questions` list to the user, and tell them how
   to resolve one: `assess-define --answer OQ-1="<answer text>"`.
6. If the script returns `{"result": "blocked", ...}`, relay the exact
   `reason` to the user (`not_initialized` or `provider_not_selected`) and
   tell them which command to run first — do not retry or work around it.
