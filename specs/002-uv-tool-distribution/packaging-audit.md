# Packaging Audit: UV Tool Distribution

Consolidates findings from T033 (upgrade-state verification), T037
(security/logging audit), and T038 (dependency vulnerability scan).

## T033: Upgrade-state verification (User Story 4)

Reviewed `src/assess_cli/cli.py` and `_bundled.py` for any state written
outside `.assess/`-scoped project directories that could persist across an
`uv tool install` upgrade in a way that breaks the new version.

**Finding**: None. `assess_cli` itself is stateless — `cli.py` only
dispatches to feature-001 modules, and `_bundled.py` only resolves
read-only paths inside the installed package. All actual persisted state
(`.assess/`, `.claude/skills/`) lives in whichever *target project*
directory the user points `--project-root` at, entirely outside the `uv`
tool installation's own isolated environment. `uv tool install --force`
fully replaces the previous isolated venv, so there is no shared mutable
state between versions to corrupt.

Verified empirically by `tests/packaging/test_upgrade_replaces_version.py`:
installing tag A, then tag B, leaves exactly one `assess-cli` entry in `uv
tool list` and a working `--version` reporting the newer install.

## T037: Security/audit-log pass

Reviewed `src/assess_cli/cli.py` and `_bundled.py` for new logging or
credential-handling code paths beyond what feature 001 already established.

**Finding**: None introduced. `cli.py` never writes to
`.assess/memory/log.jsonl` directly — every subcommand's audit-log entry is
written by the dispatched feature-001 module itself (`assess_common.log_entry`),
identically whether called via `assess <subcommand>` or
`python scripts/python/assess_<subcommand>.py` directly. This was directly
verified by `tests/integration/test_cli_full_workflow.py`, which asserts
7 log lines are produced (one per command run) each with `"runtime": "python"`,
matching feature-001's own log-entry contract exactly — there is no separate,
divergent logging path for the installed-CLI distribution channel to drift
out of sync with (constitution Principle IV).

No new secret/credential handling exists in `assess_cli` — `pyproject.toml`
contains no credentials, and the package has no dependency on any
credential store.

## T038: Dependency vulnerability scan

Ran `pip-audit` against this feature's new build-time dependencies:

```text
$ pip-audit --requirement <(echo hatchling; echo hatch-vcs)
No known vulnerabilities found
```

Scanned: `hatchling`, `hatch-vcs` (2026-07-23). Both are build-time-only
dependencies (constitution justification: research.md §2 addendum) — they
never ship inside the installed `assess` tool's own runtime, so a
vulnerability in either would affect the build/release process, not an end
user's installed CLI. Re-run this scan before cutting each release per
`RELEASING.md`.
