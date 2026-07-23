---
name: "assess-constitution"
description: "Create or update the governing principles for the current security assessment."
argument-hint: "Free-text guidance on scope, frameworks, or standards to govern this assessment"
compatibility: "Requires an assess-kit project (.assess/ directory present)"
user-invocable: true
disable-model-invocation: false
---

## User Input

```text
$ARGUMENTS
```

## What this skill does

Creates or updates `.assess/memory/constitution.md`: the non-negotiable rules
for this assessment (scope boundaries, required compliance frameworks,
evidence standards, what "done" means for a finding).

## Steps

1. If the user gave no input, ask them what governing principles/frameworks
   should apply to this assessment (e.g. "PCI-DSS scope only", "no
   third-party findings without a CVE reference").
2. Draft the principles as Markdown, organized under `## Principles` with one
   `### <Name>` subsection per principle plus a one-line rationale.
3. **Validate before persisting** (constitution Principle II — deterministic
   execution around probabilistic output): confirm the drafted content forms
   the shape `{"principles_markdown": "<non-empty string>"}` per
   [`contracts/skill-output-schemas.md`](../../../../specs/001-assess-cli-workflow/contracts/skill-output-schemas.md)
   §assess-constitution. If `principles_markdown` would be empty, ask the user
   for content instead of calling the script.
4. Write the validated Markdown to a temp file and call the script for the
   host platform:
   - Bash: `scripts/bash/assess-constitution.sh --project-root . --principles-file <tmpfile>`
   - PowerShell: `scripts/powershell/Assess-Constitution.ps1 --project-root . --principles-file <tmpfile>`
   - Python: `scripts/python/assess_constitution.py --project-root . --principles-file <tmpfile>`
5. Report the resulting `version` to the user. If the script's
   `downstream_artifacts_warning` array is non-empty, tell the user which
   existing artifacts (definition/elements/STRIDE table) may need re-review
   given the updated principles — do not regenerate them automatically.
6. If the script returns `{"result": "blocked", "reason": "not_initialized"}`,
   tell the user to run project init first; do not attempt to work around it.
