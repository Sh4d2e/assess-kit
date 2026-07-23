# Implementation Plan: UV Tool Distribution

**Branch**: `002-uv-tool-distribution` | **Date**: 2026-07-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/002-uv-tool-distribution/spec.md`

## Summary

Package Assess Kit as a `uv tool install`-able Python distribution: a new,
thin `assess_cli` package providing a single `assess` console-script entry
point (argparse-based, zero third-party runtime dependencies) that
dispatches to the *existing* Python command implementations
(`scripts/python/assess_*.py`) added in feature 001. The package bundles
copies of `scripts/{bash,powershell,python}/` and `templates/` as installed
package data so that `assess init`, run from anywhere after a global `uv
tool install`, can still copy that payload into the current project root's
`.assess/` — the same behavior it has today from a repository checkout,
just now sourced from the installed package instead of a sibling directory
on disk. Per the user's steering note, this "download to a project root
folder" behavior is confirmed to be `assess init`'s existing copy-on-init
behavior from feature 001, not a change to what `uv tool install` itself
does (which is inherently a global, isolated-venv install — `uv` has no
per-project tool-install mode).

## Technical Context

**Language/Version**: Python 3.11+ for the new `assess_cli` packaging
layer. The underlying Bash/PowerShell/Python command implementations from
feature 001 are unchanged and remain the actual behavior surface (FR-012).

**Primary Dependencies**: A PEP 517 build backend (Hatchling) plus its
`hatch-vcs` plugin (tag-derived versioning, research.md §3) to build the
installable wheel/sdist that `uv tool install --from git+...` resolves;
`argparse` (Python standard library — no third-party CLI framework) for the
`assess` dispatcher itself, keeping the installed package's own runtime as
dependency-free as the scripts it wraps. Both are build-time-only
dependencies — neither ships inside the installed tool's runtime.

**Storage**: N/A — no new persisted state. Continues to use the `.assess/`
project-root conventions defined in feature 001.

**Testing**: pytest (already established in feature 001). New coverage:
(1) a packaging test that builds the wheel/sdist and asserts
`scripts/`/`templates/` are present inside it at the expected paths, and
(2) a CLI-dispatch test that invokes each `assess <subcommand>` through the
new `assess_cli.cli` entry point and asserts it produces the same JSON
contract as calling the underlying `scripts/python/assess_*.py` file
directly (dispatch parity, not a second implementation to keep parity
with).

**Target Platform**: Same platforms feature 001 already supports (Linux,
macOS, Windows) — now specifically including wherever `uv tool install`
places its isolated tool environment and PATH shim on each of those
platforms (a `uv`-managed location this project does not control).

**Project Type**: Single project, additive — a new `src/assess_cli/`
package sits alongside the existing `scripts/`/`templates/`/`tests/` layout
without moving or modifying any feature-001 file (FR-012).

**Performance Goals**: Install-to-working-command in under SC-001's 1-minute
budget; dominated by `uv`'s own git-clone-and-build time, not custom logic
in this feature.

**Constraints**: MUST NOT alter existing `scripts/`/`templates/` file
locations or contracts (FR-012 — direct script invocation must keep working
unmodified); MUST install via `uv tool install <package> --from
git+<repository-url>.git@<tag>` exactly as specified; MUST NOT introduce a
mutable "latest" tag/alias (per spec Assumptions); relies on `uv`/git's own
error reporting for invalid tags or a missing `uv` installation rather than
building custom validation for those cases (an explicit simplicity choice
already scoped in spec Edge Cases, not a gap).

**Scale/Scope**: A single global CLI installation per user machine (`uv
tool install` is inherently a global, isolated-venv mechanism, not a
per-project one), which then operates against whichever project root
directory it's invoked from — consistent with feature 001's "single active
assessment per initialized project" scope.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Security by Default** — PASS. The `assess_cli` dispatcher introduces
  no new secret handling and no new untrusted-input surface of its own — it
  only routes parsed subcommand arguments into the already-hardened
  `scripts/python/assess_*.py` functions from feature 001. Package build
  metadata (`pyproject.toml`) contains no credentials. Tag/URL validation is
  intentionally deferred to `uv`/git's own trust model (spec Edge Cases),
  not reimplemented here.
- **II. Deterministic Execution Around Probabilistic Output** — PASS
  trivially: this feature has no LLM interaction at all. The `assess`
  dispatcher is a pure, deterministic argument-parsing → function-call
  routing layer.
- **III. Provider (LLM) Independence** — PASS / not directly applicable:
  this feature doesn't touch the skill/script boundary from feature 001.
  FR-012 extends the same *independence* principle to the distribution
  channel: adding a UV-installable path MUST NOT make direct script
  invocation a second-class or broken path.
- **IV. Transparent and Auditable Behavior** — PASS. Because `assess_cli`
  calls the *same* underlying functions (not reimplementations), every
  command invoked through the installed CLI produces the same
  `.assess/memory/log.jsonl` audit entries as direct script invocation —
  there is no separate, divergent logging path to keep in sync.
- **V. Fail Safe, Recover Gracefully** — PASS. `uv tool install` re-running
  with a new tag is a native `uv` operation (atomic replace of the isolated
  tool environment) — this feature does not implement its own upgrade/
  rollback logic that could get it wrong. Invalid tags and a missing `uv`
  binary fail loudly via `uv`/git's own error messages before this
  project's code ever runs (spec Edge Cases), which is a safe failure mode
  by construction.

No violations requiring Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/002-uv-tool-distribution/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md         # Phase 1 output (/speckit-plan command)
├── quickstart.md         # Phase 1 output (/speckit-plan command)
├── contracts/             # Phase 1 output (/speckit-plan command)
└── tasks.md              # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/assess_cli/                  # NEW (this feature): the installable package
├── __init__.py                   # exposes __version__, resolved at build time from the git tag
├── cli.py                        # argparse entry point: `assess <subcommand> [...args]`;
│                                  # subcommands: init, provider-select, constitution, define,
│                                  # diagram, review, stride, plus --version
└── _bundled.py                   # locates this feature's bundled scripts/ and templates/ payload,
                                   # whether running from an installed wheel or a repo checkout

scripts/{bash,powershell,python}/  # UNCHANGED (feature 001) -- bundled into the wheel as package
                                    # data via Hatchling force-include config; source of truth for
                                    # all command behavior stays here, not duplicated into assess_cli
templates/                         # UNCHANGED (feature 001) -- bundled the same way

pyproject.toml                    # EXTENDED (not replaced): adds [build-system], [project],
                                   # [project.scripts], and Hatchling package-data include config,
                                   # alongside the existing [tool.pytest.ini_options]/[tool.ruff]
                                   # sections from feature 001

tests/
├── packaging/                     # NEW
│   └── test_build_includes_assets.py   # builds the sdist/wheel, asserts scripts/ and templates/
│                                        # are present inside it at the expected paths
├── contract/
│   └── test_cli_dispatch.py       # NEW: invokes `assess <subcommand>` through assess_cli.cli and
│                                   # asserts identical JSON/exit-code contract to calling
│                                   # scripts/python/assess_*.py directly (dispatch parity)
└── (existing contract/integration/unit/ dirs from feature 001, unchanged)
```

**Structure Decision**: Single project, additive. `src/assess_cli/` is a new,
small packaging/dispatch layer; it does not move, duplicate, or modify any
file feature 001 already created. `scripts/` and `templates/` remain the
single source of truth for command behavior, included into the built wheel
by build-backend configuration rather than copied.

## Complexity Tracking

*No Constitution Check violations — this section intentionally left empty.*
