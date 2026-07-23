# Feature Specification: UV Tool Distribution

**Feature Branch**: `002-uv-tool-distribution`

**Created**: 2026-07-23

**Status**: Draft

**Input**: User description: "UV Tool Install - This application should be made available to potential users via the UV Tool. Releases of this tool will be listed on GitHub, and when installing with the UV Tool, a user will point that tool at the most recent release. example: uv tool install specify-cli --from git+https://github.com/github/spec-kit.git@vX.Y.Z"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Install a Specific Release via UV (Priority: P1)

A prospective user, pointed at a specific tagged release of Assess Kit, runs
a single `uv tool install` command and ends up with a working command-line
tool on their machine — without cloning the repository or manually wiring up
any of the underlying scripts.

**Why this priority**: This is the entire point of the feature. Nothing
else here has value if a user cannot go from "I found this project" to "I
have a working CLI" in one command.

**Independent Test**: Can be fully tested by running the documented
`uv tool install ... --from git+<repo-url>.git@<tag>` command against a
known published tag in a clean environment and verifying the resulting CLI
command runs successfully — independent of any release-discovery workflow.

**Acceptance Scenarios**:

1. **Given** a user has `uv` installed and knows a valid release tag,
   **When** they run `uv tool install <package> --from git+<repo-url>.git@<tag>`,
   **Then** installation completes successfully and a CLI command is
   available on their PATH.
2. **Given** the CLI has just been installed, **When** the user runs its
   version command, **Then** the reported version matches the tag they
   installed.
3. **Given** a user points the install command at a tag that does not
   exist, **When** installation runs, **Then** it fails with an error
   identifying the invalid reference, and no CLI command is left on PATH.

---

### User Story 2 - Discover the Most Recent Release (Priority: P2)

A prospective user who does not yet know which version to install visits
the project's GitHub Releases listing, identifies the most recent published
release and its tag, and uses that tag in the install command from User
Story 1.

**Why this priority**: Installation (US1) only has practical value if users
can actually find out what to install. This is the discovery step that
feeds US1, but a user who is handed a tag directly (e.g. by a colleague or
documentation) can already succeed without this step, so it is not blocking.

**Independent Test**: Can be fully tested by confirming the GitHub
repository has a Releases listing, that the most recent entry is clearly
identifiable, and that its tag is valid input to the US1 install command.

**Acceptance Scenarios**:

1. **Given** the project has published one or more releases, **When** a
   user visits the repository's Releases page, **Then** the most recent
   release is clearly indicated along with its version tag and release
   notes describing what changed.
2. **Given** a user copies the tag from the most recent release, **When**
   they use it in the install command, **Then** installation succeeds and
   installs that exact version.

---

### User Story 3 - Run the Full Assessment Workflow Through the Installed CLI (Priority: P3)

An assessor who installed Assess Kit via UV uses the installed CLI command
to run the complete workflow — init, provider selection, constitution,
define, diagram, review, stride — exactly as they would if they had cloned
the repository and invoked the underlying scripts directly.

**Why this priority**: An installable CLI that only exposes a subset of the
tool's functionality would be a broken promise to the user. This confirms
the packaged distribution is a full front door, not a partial one — but it
depends on US1 (something must be installed first) and doesn't block the
value delivered by US1/US2 on its own.

**Independent Test**: Can be fully tested by installing the tool per US1,
then running each core command through the installed CLI in a scratch
project directory and verifying behavior matches the documented contract
for that command (including blocked/error responses).

**Acceptance Scenarios**:

1. **Given** the CLI is installed, **When** the user runs each of init,
   provider-select, constitution, define, diagram, review, and stride
   through it in sequence, **Then** each behaves identically (same
   preconditions, same blocked/success responses, same generated artifacts)
   to running the equivalent script directly from a repository checkout.
2. **Given** the user runs a command that requires a precondition that
   hasn't been met (e.g. `stride` before `review`), **When** the command
   runs through the installed CLI, **Then** it is blocked with the same
   reason as the underlying script would report.

---

### User Story 4 - Upgrade to a Newer Release (Priority: P4)

A user who already installed Assess Kit re-runs the install command with a
newer release tag to upgrade, ending up with exactly one, current version
of the tool on their machine.

**Why this priority**: Necessary for the tool to stay usable over time, but
not required for the initial install-and-use value delivered by US1–US3, so
it is the lowest priority increment.

**Independent Test**: Can be fully tested by installing one tagged version,
then re-running the install command with a different tag, and verifying the
CLI's reported version updates with no leftover artifacts from the prior
install.

**Acceptance Scenarios**:

1. **Given** a version of the CLI is already installed, **When** the user
   runs the install command again with a newer tag, **Then** the previous
   version is fully replaced and the version command reports the new tag.

---

### Edge Cases

- What happens when a user runs the install command without `uv` installed
  on their machine? Installation fails at the shell level (`uv: command not
  found`) before this feature's own logic is ever reached — the project is
  not responsible for detecting or working around a missing `uv`.
- What happens when a user installs a tag that was later deleted/moved on
  GitHub? Installation fails with the underlying git/uv error identifying
  the missing reference; the project relies on git/uv's own error reporting
  rather than building custom handling for this case.
- What happens if the installed CLI is invoked in a directory that hasn't
  been initialized (no `.assess/`)? It MUST behave identically to the
  underlying scripts' documented `not_initialized`/`provider_not_selected`
  blocked responses — installation as a UV tool changes *how* the CLI is
  invoked, not *what* it does once invoked.
- What happens if a user installs the same tag they already have installed?
  Installation succeeds (a no-op reinstall) and leaves exactly one working
  version on PATH.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST be packaged as a distribution installable via
  `uv tool install <package> --from git+<repository-url>.git@<tag>`.
- **FR-002**: Installation MUST expose a single CLI command on the user's
  PATH once complete.
- **FR-003**: The installed CLI MUST provide access to every core assess
  command (init, provider-select, constitution, define, diagram, review,
  stride) with behavior consistent with each command's existing documented
  contract (exit codes, JSON output shape, blocked/error reasons).
- **FR-004**: Each published version MUST correspond to a distinct,
  immutable Git tag following semantic versioning (`vMAJOR.MINOR.PATCH`).
- **FR-005**: Each tagged version MUST be installable directly from that
  tag via the git-based install command, without requiring a separate
  publish step to a package index.
- **FR-006**: The project MUST maintain a GitHub Releases listing so a user
  can identify the most recently published version, its tag, and what
  changed in it.
- **FR-007**: The installed CLI MUST report its own version via a
  version command/flag, and that version MUST match the git tag it was
  installed from.
- **FR-008**: Installing a new version over an existing installation MUST
  fully replace the previous version — no mixed-version state or duplicate
  commands left on PATH.
- **FR-009**: Installation MUST succeed on every platform the underlying
  assess commands already support (Linux, macOS, Windows), consistent with
  the project's existing cross-platform commitment.
- **FR-010**: The installed CLI's blocked/error behavior for
  uninitialized projects or missing preconditions MUST be identical to the
  equivalent direct-script invocation's documented behavior.
- **FR-011**: Each GitHub Release MUST include release notes describing
  what changed since the previous release.
- **FR-012**: Packaging this distribution channel MUST NOT alter or
  replace the existing Bash/PowerShell/Python script contracts — direct
  script invocation from a repository checkout MUST remain fully
  supported, so users without a UV/Python environment retain a working
  path to the tool.

### Key Entities

- **Release**: A published, immutable version of Assess Kit identified by a
  semantic-version Git tag, with accompanying release notes, listed on
  GitHub.
- **Package Distribution**: The installable artifact definition (metadata,
  entry point) that `uv tool install` resolves from a given Git tag.
- **Installed CLI**: The single command placed on a user's PATH after
  installation, through which all core assess commands are reachable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with `uv` already installed can go from running the
  install command to having a working CLI command available in under 1
  minute.
- **SC-002**: 100% of core assess commands are reachable through the
  installed CLI and behave identically (same preconditions, same
  success/blocked outcomes) to running the underlying scripts directly from
  a repository checkout.
- **SC-003**: A user can install any specific previously published release
  by referencing its tag, with a single command and no additional manual
  steps.
- **SC-004**: After upgrading to a newer release, exactly one version of the
  tool is present on the user's PATH, with the version command reflecting
  the newly installed tag.

## Assumptions

- The installable package name and the installed CLI command name are
  implementation details to be finalized during planning; this spec assumes
  they will be short and consistent with the `/assess.*` naming already
  established (e.g. a package such as `assess-cli` providing a command such
  as `assess`), mirroring the pattern in the user's own example
  (`specify-cli` providing the `specify` command).
- The actual GitHub organization/repository this project will be published
  under is not yet determined (the project is not currently pushed to a
  git remote); functional requirements describe the installation mechanism
  in terms of "the repository URL" rather than a specific placeholder, since
  the mechanism does not depend on which repository it is.
- Per the user's own example syntax (`@vX.Y.Z`), users are expected to
  explicitly pin an install command to a specific version tag they've
  identified via the Releases listing (User Story 2) — this feature does
  not introduce a separate mutable "latest" alias/tag, since that would add
  release-maintenance complexity not requested by the user.
- No publishing to a package index (e.g. PyPI) is in scope — installation
  is directly from the GitHub git repository via `--from git+...`, matching
  the user's example exactly.
- The installed CLI is expected to reuse the existing per-runtime script
  logic (most directly the Python implementations, since `uv`/Python is
  already a precondition of this install path) rather than reimplementing
  command behavior a second time; the exact internal wiring is a
  planning-level decision, not a specification-level one.
