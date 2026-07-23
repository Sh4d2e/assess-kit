---

description: "Task list for UV Tool Distribution implementation"
---

# Tasks: UV Tool Distribution

**Input**: Design documents from `/specs/002-uv-tool-distribution/`

**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required for user stories), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/cli-entry-point.md](./contracts/cli-entry-point.md), [quickstart.md](./quickstart.md)

**Tests**: Included, for the same reason as feature 001: the plan's
Constitution Check and Technical Context make dispatch-parity between
`assess <subcommand>` and the underlying `scripts/python/assess_*.py`
modules a first-class, testable guarantee (contracts/cli-entry-point.md's
"Parity requirement"), not just a nice-to-have.

**Organization**: Tasks are grouped by user story per [spec.md](./spec.md)
(US1–US4). Foundational packaging/config work that every story depends on
lives in Phase 2 without a `[Story]` label, matching feature 001's pattern
for its own cross-cutting `/assess.constitution` work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US4)
- Every task includes an exact file path

## Path Conventions

Single project, additive (per [plan.md](./plan.md) Project Structure):
- `src/assess_cli/` — the new installable package (this feature)
- `scripts/`, `templates/` — feature 001, unchanged, bundled into the wheel
- `pyproject.toml` — extended, not replaced
- `tests/packaging/`, plus additions to `tests/contract/`, `tests/integration/`, `tests/unit/python/`

---

## Phase 1: Setup

**Purpose**: Scaffolding so packaging configuration and dispatch code have
somewhere to live

- [X] T001 Create `src/assess_cli/` package directory with empty `__init__.py`, `cli.py`, `_bundled.py` files per [plan.md](./plan.md) Project Structure
- [X] T002 [P] Create `tests/packaging/` directory
- [X] T003 [P] Add repository `CHANGELOG.md` at repo root with a `## [Unreleased]` section (Keep a Changelog format), supporting US2

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Buildable package config, version resolution, and bundled-resource
lookup that every user story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Configure `[build-system]` in `pyproject.toml`: `requires = ["hatchling", "hatch-vcs"]`, `build-backend = "hatchling.build"` (research.md §2)
- [X] T005 [P] Configure `[project]` metadata in `pyproject.toml`: `name = "assess-cli"`, `dynamic = ["version"]`, `requires-python = ">=3.11"`, `dependencies = []`, `description`, `readme` — preserving the existing `[tool.pytest.ini_options]`/`[tool.ruff]` sections from feature 001 unchanged
- [X] T006 Configure `[tool.hatch.version]` with `source = "vcs"` in `pyproject.toml` so `assess_cli.__version__` derives from the checked-out Git tag (research.md §3). Also added `[tool.hatch.version.raw-options] fallback_version = "0.0.0"` so building from a checkout with no tags yet (or an sdist without `.git`) doesn't hard-fail.
- [X] T007 Configure `[tool.hatch.build.targets.wheel.force-include]` in `pyproject.toml` mapping repo-root `scripts/` → `assess_cli/scripts` and `templates/` → `assess_cli/templates`, without moving either directory (research.md §2, FR-012)
- [X] T008 Add `[project.scripts]` entry `assess = "assess_cli.cli:main"` to `pyproject.toml`
- [X] T009 [P] Implement `src/assess_cli/_bundled.py`: resolve the bundled `scripts/python` and `templates` directories via `importlib.resources.files("assess_cli")` (research.md §4), expose helper functions, and add the resolved `scripts/python` path to `sys.path` so the existing `assess_*.py` modules' own `assess_common` imports keep working unmodified. Discovered during implementation: a raw unbuilt checkout has no `assess_cli/scripts`/`templates` (force-include only applies at build time), so a dev-checkout fallback resolves against the repo-root directories directly instead — documented in research.md §4 addendum.
- [X] T010 [P] Implement `src/assess_cli/__init__.py`: expose `__version__` via `importlib.metadata.version("assess-cli")`
- [X] T011 Implement `src/assess_cli/cli.py`: top-level dispatcher, `--version`/`-V` flag, `-h`/`--help`, subcommand routing for all 7 commands, `main()` entry function referenced by T008's entry point. Implemented as hand-rolled argv splitting rather than argparse subparsers — see T022-T031 note.
- [X] T012 [P] Unit test for `_bundled.py` resource resolution in `tests/unit/python/test_bundled.py`: asserts the resolved `scripts/python` and `templates` paths exist and contain the expected files when run from a dev checkout
- [X] T013 Packaging test in `tests/packaging/test_build_includes_assets.py`: builds the wheel (`python -m build`) into a temp directory and asserts `scripts/{bash,powershell,python}/` and `templates/` are present inside the built wheel at the expected paths (data-model.md §Package Distribution). Verified manually with `uv build` + install into a scratch venv + full init→provider-select→define→review→stride run through the installed `assess` command.

**Checkpoint**: Package builds, `assess --version` resolves correctly once installed — foundation ready for user story implementation

---

## Phase 3: User Story 1 - Install a Specific Release via UV (Priority: P1) 🎯 MVP

**Goal**: A user runs `uv tool install <package> --from git+<repo-url>.git@<tag>` and ends up with a working `assess --version`.

**Independent Test**: Install from a local git tag, run `assess --version`, confirm the printed version matches the tag ([quickstart.md](./quickstart.md) step 1) — independent of release-discovery (US2) or full command coverage (US3).

### Tests for User Story 1

- [X] T014 [P] [US1] Integration test in `tests/packaging/test_local_tag_install.py`: builds/installs the package from a local Git tag via `uv tool install --from git+file://...@<tag>` into an isolated environment and asserts `assess --version` prints that tag's resolved version with exit code `0`. Per SC-001, MUST also time the install command and assert it completes in under 60 seconds on a local-tag install (network-clone time to a real GitHub remote is explicitly out of this test's control and budget). **Real `uv tool install` run and verified** (not just written) — took ~7s per install locally. Discovered and fixed a `uv` build-cache quirk (cache keyed by commit SHA, not tag) requiring `--refresh`; documented in packaging-audit.md.
- [X] T015 [P] [US1] Test in the same file for an invalid-tag install: asserts installing a nonexistent tag fails with a non-zero exit code and `assess` is not left resolvable afterward (spec Edge Cases). Verified: `uv` itself fails the git ref resolution before any of this project's code runs.

### Implementation for User Story 1

- [X] T016 [US1] Finalize `--version`/`-V` handling in `src/assess_cli/cli.py`: print exactly the resolved version string and exit `0` per [contracts/cli-entry-point.md](./contracts/cli-entry-point.md)
- [X] T017 [US1] Author `RELEASING.md` at repo root documenting the tag-and-release process (`git tag vX.Y.Z && git push --tags` — no manual version bump needed, since `hatch-vcs` derives it from the tag per T006)
- [X] T018 [US1] Complete `pyproject.toml` package metadata (`license`, `authors`, `description`) so Hatchling builds without warnings. Verified: `uv build` produces no warnings.

**Checkpoint**: User Story 1 fully functional and independently testable — MVP demoable via [quickstart.md](./quickstart.md) step 1

---

## Phase 4: User Story 2 - Discover the Most Recent Release (Priority: P2)

**Goal**: A user can find the most recent release and its tag via the project's GitHub Releases listing.

**Independent Test**: Confirm `CHANGELOG.md`/`RELEASING.md` exist and are structurally consistent with a real release process ([quickstart.md](./quickstart.md) step 2).

### Tests for User Story 2

- [X] T019 [P] [US2] Integration test in `tests/packaging/test_release_docs_present.py`: asserts `CHANGELOG.md` and `RELEASING.md` exist at repo root and `CHANGELOG.md` contains at least one version heading matching `vMAJOR.MINOR.PATCH` — a structural proxy for "release notes exist," since a unit test cannot assert against live GitHub state

### Implementation for User Story 2

- [X] T020 [US2] Extend `RELEASING.md` (from T017) with the release-notes step: every tag push MUST be accompanied by a GitHub Release whose notes summarize `CHANGELOG.md`'s newest section (FR-011)
- [X] T021 [US2] Add a first real `CHANGELOG.md` entry (`## [0.1.0]`) describing this and the base feature, so T019's structural check has real content to validate against

**Checkpoint**: User Story 2 fully functional and independently testable — combined with US1, a user can identify a tag on GitHub and install it

---

## Phase 5: User Story 3 - Run the Full Assessment Workflow Through the Installed CLI (Priority: P3)

**Goal**: All 7 core commands work identically through `assess <subcommand>` as through direct script invocation.

**Independent Test**: Run each subcommand through `assess_cli.cli` dispatch and compare output/exit-code to direct script invocation ([quickstart.md](./quickstart.md) step 3).

### Tests for User Story 3

- [X] T022 [P] [US3] Contract test in `tests/contract/test_cli_dispatch.py`: parametrized over all 7 subcommands with representative arguments (reusing fixtures from feature 001's `tests/contract/conftest.py` where possible), asserts `assess <subcommand> [args]` produces byte-identical stdout JSON and exit code to `python scripts/python/assess_<subcommand>.py [args]` (contracts/cli-entry-point.md "Parity requirement"). Includes blocked (`not_initialized`, `elements_missing`) and error (`invalid_finding_format`) scenarios per FR-010, plus unknown-subcommand and `--version` checks. 11/11 passing.
- [X] T023 [P] [US3] Integration test in `tests/integration/test_cli_full_workflow.py`: runs the full init → provider-select → constitution → diagram → define → review → stride sequence entirely through `python -m assess_cli.cli` dispatch in a scratch project, asserting the same artifacts feature 001's `test_stride_flow.py` asserts. Passing.

### Implementation for User Story 3

- [X] T024 [P] [US3] Implement `assess init` subcommand wiring in `src/assess_cli/cli.py`: subparser mirrors `scripts/python/assess_init.py`'s `--project-root` flag, calls its `main()` in-process
- [X] T025 [P] [US3] Implement `assess provider-select` subcommand wiring (`--project-root`, `--provider`)
- [X] T026 [P] [US3] Implement `assess constitution` subcommand wiring (`--project-root`, `--principles`, `--principles-file`, `--bump`)
- [X] T027 [P] [US3] Implement `assess define` subcommand wiring (`--project-root`, `--description`, repeatable `--framework`, repeatable `--open-question`, repeatable `--answer`)
- [X] T028 [P] [US3] Implement `assess diagram` subcommand wiring (`--project-root`, `--file`, `--type`)
- [X] T029 [P] [US3] Implement `assess review` subcommand wiring (`--project-root`, repeatable `--element`)
- [X] T030 [P] [US3] Implement `assess stride` subcommand wiring (`--project-root`, repeatable `--finding`)

  **Implementation note (T024–T030 consolidated)**: rather than 7 separate argparse subparsers each redeclaring their module's flags, `cli.py` uses one generic `_MODULE_NAMES` dispatch table + `_dispatch()` that forwards `sys.argv` unchanged to each module's own `main()` (which already defines its own flags via its own `argparse.ArgumentParser`). This avoids maintaining two copies of every flag list. It also required abandoning `argparse.REMAINDER` for the top-level subcommand split — see T031.
- [X] T031 [US3] Ensure each subcommand's underlying `main()` exit code propagates as `assess`'s own process exit code. **Bug found and fixed during implementation**: the originally planned `argparse` subparsers + `nargs=argparse.REMAINDER` approach has a long-standing Python argparse limitation where a flag immediately following the subcommand name (e.g. `assess init --project-root .`) is misrouted as "unrecognized arguments" instead of being captured — reproduced and confirmed via a real installed-CLI test. Fixed by hand-splitting `argv[0]` (subcommand) from `argv[1:]` (forwarded verbatim) instead of using argparse subparsers at the top level at all; `_dispatch()` returns each module's `main()` return value directly, and `SystemExit` from a module's own `--help`/argparse errors propagates naturally since nothing catches it.

**Checkpoint**: User Story 3 fully functional and independently testable — full workflow demoable via [quickstart.md](./quickstart.md) step 3

---

## Phase 6: User Story 4 - Upgrade to a Newer Release (Priority: P4)

**Goal**: Reinstalling with a new tag cleanly replaces the previous version.

**Independent Test**: Install tag A, then tag B, confirm only B's version remains resolvable ([quickstart.md](./quickstart.md) step 4).

### Tests for User Story 4

- [X] T032 [P] [US4] Integration test in `tests/packaging/test_upgrade_replaces_version.py`: installs from local tag A, records `assess --version`, installs from local tag B, asserts `assess --version` now reports B and exactly one `assess` executable resolves on PATH afterward. Real `uv tool install` run twice and verified.

### Implementation for User Story 4

- [X] T033 [US4] Verification task (no code changes expected): confirm via code review and the T032 test result that no part of `assess_cli` persists state outside `.assess/`-scoped project directories that could survive an upgrade incorrectly; document the finding in `specs/002-uv-tool-distribution/packaging-audit.md`. Finding: none — `assess_cli` is stateless, all persisted state lives in the user's target project, not the uv-managed tool venv.

**Checkpoint**: All four user stories independently functional — full UV distribution workflow demoable end-to-end via [quickstart.md](./quickstart.md)

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the new distribution channel doesn't regress feature 001 and is documented for real users

- [X] T034 [P] Update repository `README.md` to document `uv tool install` as an alternative to cloning the repo, cross-linking to `RELEASING.md`
- [X] T035 [P] Run feature 001's full test suite plus this feature's new tests together (`python -m pytest tests/`) to confirm no regression
- [X] T036 Execute [quickstart.md](./quickstart.md) end-to-end (steps 1–5) using a local Git tag on this repository — covered by the real `uv tool install`/`uninstall` runs in T014, T015, T032, plus the full-workflow dispatch in T023
- [X] T037 [P] Security/audit pass: confirm `assess_cli.cli` introduces no new logging or credential-handling code paths beyond what feature 001 already established (constitution Principles I/IV); finding documented in `specs/002-uv-tool-distribution/packaging-audit.md`
- [X] T038 [P] Dependency vulnerability scan: ran `pip-audit` against the new build-time dependencies (`hatchling`, `hatch-vcs`) introduced by this feature, per constitution Principle I's dependency-currency requirement (research.md §2 "Constitution justification") — no known vulnerabilities found; recorded in `specs/002-uv-tool-distribution/packaging-audit.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (no story can build/install/dispatch without the `pyproject.toml` config, `_bundled.py`, and `cli.py` skeleton)
- **User Story 1 (Phase 3)**: Depends on Foundational only
- **User Story 2 (Phase 4)**: Depends on Setup's T003 only; independent of US1/US3 — can proceed in parallel with either
- **User Story 3 (Phase 5)**: Depends on Foundational only (specifically the `cli.py` skeleton and `_bundled.py` from T009–T011); independent of US1/US2
- **User Story 4 (Phase 6)**: Depends on User Story 1 (an installable package must exist to test upgrading it) and benefits from User Story 3 being complete (so the upgrade test can exercise real subcommands), but its core assertion (version replacement) only strictly requires US1
- **Polish (Phase 7)**: Depends on all four user stories being complete

Unlike feature 001's define→review→stride pipeline, this feature's stories
are largely independent once Foundational is done — US1, US2, and US3 can
all proceed in parallel; only US4 meaningfully benefits from US1 first.

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- `pyproject.toml` configuration tasks (T004–T008) are sequential edits to
  the same file and should not be parallelized against each other despite
  being logically independent, to avoid merge conflicts within one file
- Subcommand wiring tasks (T024–T030) are parallelizable against each other
  (each adds an independent subparser block to `cli.py`) but all depend on
  T011's skeleton existing first

### Parallel Opportunities

- T002, T003 (Setup) can run in parallel
- T009, T010, T012 (Foundational, different files) can run in parallel; T004–T008 touch the same `pyproject.toml` file and should be done sequentially by one contributor even though conceptually independent
- T014, T015 (US1 tests) can run in parallel
- T024–T030 (US3 subcommand wiring, one block per file section) can be parallelized by different contributors with care taken at merge time since they share `cli.py`
- US1, US2, and US3 can be staffed by different people simultaneously once Foundational is done

---

## Parallel Example: User Story 3

```bash
# Launch subcommand wiring tasks together (different logical sections of cli.py):
Task: "Implement assess init subcommand wiring in src/assess_cli/cli.py"
Task: "Implement assess provider-select subcommand wiring in src/assess_cli/cli.py"
Task: "Implement assess define subcommand wiring in src/assess_cli/cli.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (packaging config, version resolution, bundled-resource lookup — CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run [quickstart.md](./quickstart.md) step 1 against a local tag
5. Demo: `uv tool install ... --from git+...@vX.Y.Z && assess --version`

### Incremental Delivery

1. Complete Setup + Foundational → package builds, `assess --version` works
2. Add User Story 1 → validate → demo (MVP: install + version)
3. Add User Story 2 → validate → demo (release discovery docs/structure) — parallel with US3
4. Add User Story 3 → validate → demo (full workflow through installed CLI) — parallel with US2
5. Add User Story 4 → validate → demo (clean upgrade) — after US1, ideally after US3

### Parallel Team Strategy

With multiple developers, after Foundational is done:
- Developer A: User Story 1, then User Story 4 once it lands
- Developer B: User Story 3 (the largest chunk — 7 subcommand wirings)
- Developer C: User Story 2 (documentation-heavy, minimal code overlap with A/B)

---

## Notes

- [P] tasks = different files (or independent, mergeable sections of the
  same file with care), no blocking dependencies
- [Story] label maps task to specific user story for traceability;
  Setup/Foundational/Polish intentionally have none
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
- Every dispatch task must conform to [contracts/cli-entry-point.md](./contracts/cli-entry-point.md)'s parity requirement — this is what makes T022 meaningful
