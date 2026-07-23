# Phase 1 Data Model: UV Tool Distribution

This feature introduces no new *runtime* data (no new files under
`.assess/`, no new database). Its "entities" are packaging/release
metadata — configuration and repository artifacts rather than records a
command reads and writes at runtime.

## Release

**Represented by**: A Git tag on the repository (`vMAJOR.MINOR.PATCH`) plus
its corresponding GitHub Release entry (title, notes, publish date).

| Field | Type | Notes |
|---|---|---|
| tag | string | e.g. `v0.1.0`; immutable once published (FR-004) |
| release_notes | text | Required (FR-011); describes changes since the previous release |
| published_at | timestamp | Set by GitHub when the release is published |

**Validation rules**: `tag` MUST follow semantic versioning and MUST NOT be
reused/moved once published (FR-004). No mutable "latest" alias tag is
maintained (spec Assumptions) — "most recent release" is determined by
publish order on the GitHub Releases listing (FR-006), not a dedicated tag.

## Package Distribution

**Represented by**: `pyproject.toml`'s `[project]`/`[build-system]`
metadata, resolved by `uv`/Hatchling at install time from a given Release's
tag checkout.

| Field | Type | Notes |
|---|---|---|
| name | string | Installable package name (e.g. `assess-cli`) |
| version | string | Resolved automatically from the checked-out tag via `hatch-vcs` (Research Item 3) — never hand-set |
| entry_point | string | `[project.scripts]` mapping (`assess = "assess_cli.cli:main"`) |
| bundled_paths | list[path] | `scripts/`, `templates/` — included into the wheel via Hatchling force-include (Research Item 2), unchanged from their feature-001 locations |

**Validation rules**: `version` MUST match the Release tag it was built
from (FR-007) — enforced structurally by deriving it from VCS metadata
rather than a hand-maintained field, so there is no "wrong value" state to
validate against.

## Installed CLI Entry Point

**Represented by**: The `assess` command placed on a user's PATH after
`uv tool install` completes, backed by the `assess_cli.cli:main` function.

| Field | Type | Notes |
|---|---|---|
| command_name | string | `assess` |
| subcommands | list[string] | `init`, `provider-select`, `constitution`, `define`, `diagram`, `review`, `stride` — one per feature-001 core command (FR-003) |
| version_flag | string | `--version` / `-V`, prints the resolved Package Distribution `version` |

**Validation rules**: Every subcommand's behavior (exit codes, JSON output
shape, blocked/error reasons) MUST match the corresponding
`scripts/python/assess_*.py` module's existing documented contract exactly
(FR-003, FR-010) — enforced by dispatching to that module's own `main()`
directly rather than reimplementing its logic (Research Item 5), so there
is a single source of behavior, not two to keep in sync.

## Relationships

```text
Release 1──1 Package Distribution   (a given tag, once built, yields exactly one distribution)
Package Distribution 1──1 Installed CLI Entry Point   (installing a distribution yields one entry point on PATH)
Installed CLI Entry Point *──1 scripts/python/assess_*.py modules (feature 001)  (dispatches to, does not reimplement)
```
