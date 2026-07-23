---
name: "assess-stride"
description: "Map assessment elements to the STRIDE threat modeling methodology, producing a table of potential risks."
argument-hint: "(no arguments needed -- reads the existing elements.md)"
compatibility: "Requires an assess-kit project with a completed elements.md (run /assess.review first)"
user-invocable: true
disable-model-invocation: false
---

## User Input

```text
$ARGUMENTS
```

## What this skill does

Reads `.assess/assessment/elements.md` and maps each element to one or more
STRIDE categories, producing `stride-table.md`: a table of STRIDE category,
element, and potential risk per row (FR-013).

## Steps

1. Read `.assess/assessment/elements.md`. If it doesn't exist, tell the user
   to run `/assess.review` first (the script will also block this, but check
   first to avoid a wasted round-trip).
2. For each element, consider which STRIDE categories plausibly apply —
   **Spoofing**, **Tampering**, **Repudiation**, **Information Disclosure**,
   **Denial of Service**, **Elevation of Privilege** — and write a concise
   `potential_risk` for each one that applies. Not every element needs all
   six categories; skip categories that don't meaningfully apply.
3. **Validate before persisting** (constitution Principle II): confirm your
   findings match `{"findings": [{"element_id": str, "stride_category": <one of the six exact names above>, "potential_risk": str}]}`
   per [`contracts/skill-output-schemas.md`](../../../../specs/001-assess-cli-workflow/contracts/skill-output-schemas.md)
   §assess-stride — every `element_id` must be one that actually appears in
   `elements.md`, and `stride_category` must be spelled exactly as above.
4. Call the script for the host platform, one `--finding` flag per row,
   each value formatted as `element_id|stride_category|potential_risk`:
   - Bash: `scripts/bash/assess-stride.sh --project-root . --finding "E-1|Spoofing|..." --finding "..."`
   - PowerShell: `scripts/powershell/Assess-Stride.ps1 --project-root . --finding "..." --finding "..."`
   - Python: `scripts/python/assess_stride.py --project-root . --finding "..." --finding "..."`
5. If the script returns an `"error"` result (`unknown_element_id` or
   `invalid_stride_category`), fix the offending finding and retry — do not
   silently drop it.
6. If the script returns `{"result": "blocked", "reason": "elements_missing"}`,
   tell the user to run `/assess.review` first.
