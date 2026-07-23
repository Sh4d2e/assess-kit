# Cross-Runtime Parity Audit

Ran the full `tests/contract/` suite (all 6 commands × 3 runtimes, plus
per-command parity assertions) during implementation. All contract and
integration tests pass — 115 tests total across `tests/contract/`,
`tests/integration/`, and `tests/unit/python/`.

## Bugs found and fixed during this audit

Three genuine cross-runtime parity bugs were caught by actually running all
three runtimes against the same fixtures, rather than by code review alone.
Each is now covered by a regression-shaped assertion in the contract suite
(byte-for-byte artifact comparison) or documented here as a standing
constraint on future script changes:

1. **Bash `IFS=$'\t'` collapses empty fields.** `read -r ... <<< "$line"`
   with `IFS` set to a whitespace character (tab, space, newline) applies
   POSIX's "IFS whitespace" splitting rules: consecutive delimiters collapse
   into one, silently dropping empty middle fields and shifting every field
   after it. Found via `assess-diagram`'s `failure_reason` (an
   often-empty middle field). Fixed by switching every internal `*.state`
   file's field delimiter from tab to ASCII Unit Separator (`\x1f`), which is
   not classified as IFS whitespace. Applied uniformly across all three
   runtimes for file-format consistency, even though only Bash's `read` was
   actually buggy.

2. **PowerShell variable names are case-insensitive.** In
   `Assess-Define.ps1`, a `foreach ($qtext in $OpenQuestions)` loop variable
   silently aliased the existing `$QText` List variable (same name, different
   case), clobbering it with a plain string on every iteration and producing
   single-character-truncated output. Fixed by renaming the loop variable to
   `$newQuestionText`. **Standing constraint**: never name a PowerShell loop
   variable a case-insensitive match of an existing variable in scope.

3. **Windows PowerShell 5.1 writes a UTF-8 BOM by default.**
   `Set-Content -Encoding utf8` and `Add-Content -Encoding utf8` both prepend
   a BOM, which Bash and Python do not. This broke `json.loads()` on a
   PowerShell-generated `diagrams/index.json` (`Expecting value: line 1
   column 1`). Fixed by rewriting `Write-AtomicFile` and `Add-LogEntry` in
   `Common.psm1` to use `[System.IO.File]::WriteAllText`/`AppendAllText` with
   an explicit BOM-less `UTF8Encoding`.

## Environment constraints encountered (not code defects)

- Only Windows PowerShell **5.1** was available in the implementation
  environment, not PowerShell 7+. `Pester` on this machine is a very old
  bundled **3.4.0**, which does not support the `Should -BeTrue`/`-Throw`
  syntax used in `tests/unit/powershell/Common.Tests.ps1`. That test file's
  assertions were additionally verified by direct manual invocation of every
  `Common.psm1` function (documented in the implementation session), but
  automated `Invoke-Pester` execution of it was not possible here. Recommend
  installing Pester 5.x in any environment that needs to run
  `tests/unit/powershell/` directly.
- `bats-core` was not installed in this environment, so
  `tests/unit/bash/test_common.bats` was not run through the `bats` runner
  directly; its logic was verified by manual invocation of every `common.sh`
  function and is also exercised end-to-end through the Python-driven
  contract/integration suite (which requires no extra tooling).
- No `jq` (or any JSON library) is available to Bash by design (constitution
  Operational Constraints: zero required third-party runtime dependencies).
  All Bash JSON construction is done via `printf`-based manual escaping in
  `common.sh`'s `json_escape` — this is intentional, not a gap.

## Security hardening pass (T062)

- **No script writes outside `.assess/`/`.claude/`.** Verified by
  inspection: every artifact path in every script (`assess-init`,
  `assess-provider-select`, `assess-constitution`, `assess-define`,
  `assess-diagram`, `assess-review`, `assess-stride`) is built by
  concatenating `$PROJECT_ROOT` with a **hardcoded** relative path literal
  (`.assess/assessment/definition.md`, `.claude/skills/<name>`, etc.) — none
  of them accept an arbitrary output path from the caller. `assess-diagram`
  is the one command where a caller-supplied value (the source file's
  extension) contributes to the destination filename; that extension is
  validated against a fixed allow-list (`TEXT_EXTENSIONS`/`IMAGE_EXTENSIONS`
  in Python, mirrored in Bash/PowerShell) *before* it's used, so path
  traversal via a crafted extension isn't possible.
- **Finding**: `assert_within_project` / `Assert-WithinProject` (the
  path-containment helper in `common.sh`/`Common.psm1`/`assess_common.py`)
  is defined but never called by any command script, because every command
  currently derives its own output paths from safe literals as described
  above. It remains available as the enforcement point a *future* command
  should call if it ever accepts a user-specified output path. Not wired in
  now to avoid dead-code-adjacent complexity for a check that's currently
  always true by construction.
- **No secret/credential value is ever written to `log.jsonl`.** Verified by
  inspection: every `log_entry`/`Add-LogEntry` call passes only a command
  name, a fixed result string, and a fixed artifact-path literal — never the
  free-text `--description`, `--principles`, or `--answer` values a caller
  supplies. `.assess/integrations/provider.json` stores only `provider_id`,
  `selected_at`, and `skill_mapping_path` — no credentials, consistent with
  Research Item 5 (credentials are expected to come from the environment/OS
  credential store at call time, never persisted into `.assess/`).

## Audit-log completeness pass (T063)

Every command, across all three runtimes, appends exactly one `log.jsonl`
entry per invocation for both its `success` outcomes and its *initialized*
blocked/error outcomes:

| Command | Logs on success | Logs on blocked (project initialized) | Does not log |
|---|---|---|---|
| assess-init | yes | n/a (blocked = already_initialized, still logs) | — |
| assess-provider-select | yes | yes (`unsupported_provider`) | `not_initialized` (no `.assess/` to log into yet) |
| assess-constitution | yes | n/a | `not_initialized` |
| assess-define | yes | yes (`provider_not_selected`, via `require_initialized_and_provider`) | `not_initialized` |
| assess-diagram | yes (both `accepted` and per-diagram `failed` are logged as command-level `success`) | yes (`provider_not_selected`) | `not_initialized` |
| assess-review | yes | yes (`no_definition`, `provider_not_selected`) | `not_initialized` |
| assess-stride | yes | yes (`elements_missing`, `provider_not_selected`) | `not_initialized` |

The one deliberate exception is `reason: "not_initialized"`: since `.assess/`
doesn't exist yet, there is nowhere safe to append a log entry, so those
paths intentionally skip logging rather than create `.assess/` as a
side-effect of a command that's supposed to report the project as
uninitialized. `tests/integration/test_stride_flow.py` includes an explicit
assertion on total log-line count through a full init→...→stride flow
(6 entries, including one intentional `elements_missing` block) as a
regression guard for this table.

One documented deviation from `data-model.md`'s Audit Log Entry `inputs_summary`
field: log entries in this implementation carry `timestamp`, `command`,
`runtime`, `result`, and `artifact_path` only — `inputs_summary` was omitted
to avoid ever needing to redact free-text fields (descriptions, principles,
answers) from the log, which is a stronger security posture than summarizing
them. If per-invocation input tracing is needed later, add it as a redacted/
allow-listed summary rather than raw argument capture.

## Parity guarantee going forward

`tests/contract/conftest.py`'s `assert_parity()` helper is the mechanism
that would catch a future regression of any of the above: it runs the same
scenario across all three runtimes and asserts the parsed JSON payloads
match on every key. Any new command should add a `test_parity_across_runtimes`
case following the existing pattern (see `test_assess_constitution.py`, the
first one written) before being considered done.
