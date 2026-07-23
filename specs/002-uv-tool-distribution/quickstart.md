# Quickstart: UV Tool Distribution

Validates User Stories 1–4 ([spec.md](./spec.md)). Requires `uv` installed
and, for the last two steps, a locally built/tagged copy of this
repository (since it isn't published under a real GitHub remote yet — see
spec.md Assumptions).

## Prerequisites

- `uv` installed (`uv --version` succeeds).
- This repository has at least one Git tag reachable from the ref you
  install (for local validation before a real GitHub remote exists, a
  local tag on a local clone is sufficient — `uv tool install` accepts any
  git-resolvable ref, including a local path with `--from git+file:///...`).

## 1. Install a specific release (User Story 1)

```bash
uv tool install assess-cli --from git+<repository-url>.git@v0.1.0
```

**Expected**: command completes successfully; `assess` is now on PATH
(`uv` will print a note to run `uv tool update-shell` if it isn't yet).

```bash
assess --version
```

**Expected**: prints `0.1.0` (matching the installed tag), exit code `0`.

Installing a tag that doesn't exist:

```bash
uv tool install assess-cli --from git+<repository-url>.git@v99.99.99
```

**Expected**: `uv`/git fail with an error identifying the missing ref;
`assess` is not left on PATH if this was a first-time install.

## 2. Find the most recent release (User Story 2)

Visit the repository's GitHub **Releases** page. Confirm:

- The most recent release is clearly the top/first entry.
- It has release notes describing what changed.
- Its tag (e.g. `v0.2.0`) is valid input to the step 1 install command.

## 3. Run the full workflow through the installed CLI (User Story 3)

In a scratch project directory:

```bash
cd /path/to/scratch-project
assess init --project-root .
assess provider-select --project-root . --provider claude-code
assess define --project-root . --description "Payment API" --framework PCI-DSS
assess review --project-root .
assess stride --project-root .
```

**Expected**: identical behavior to feature 001's
[quickstart.md](../001-base/quickstart.md) steps 1, 2, 3, 5, 6 — same JSON
shapes, same generated `.assess/` artifacts. Running `assess stride`
*before* `assess review` in a fresh project must still return
`{"result": "blocked", "reason": "elements_missing", ...}` — preconditions
are unchanged (FR-010).

## 4. Upgrade to a newer release (User Story 4)

```bash
uv tool install assess-cli --from git+<repository-url>.git@v0.2.0
assess --version
```

**Expected**: prints `0.2.0`; only one `assess` command is resolvable on
PATH (`which assess` / `where assess` shows a single path); no leftover
`v0.1.0` behavior is observable.

## 5. Confirm direct script invocation still works unmodified (FR-012)

From a checkout of the same tag (not the installed CLI):

```bash
python scripts/python/assess_init.py --project-root /path/to/another-scratch-project
```

**Expected**: works exactly as it did before this feature existed — this
feature must not have required any change to feature 001's scripts to
implement UV installability.
