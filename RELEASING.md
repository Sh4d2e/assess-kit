# Releasing Assess Kit

This project's version is derived automatically from the Git tag it's built
from (`hatch-vcs`, see `[tool.hatch.version]` in `pyproject.toml`) — there
is no version number to hand-edit anywhere in the source tree.

## Steps to cut a release

1. **Update `CHANGELOG.md`**: move the `## [Unreleased]` section's entries
   under a new `## [X.Y.Z] - YYYY-MM-DD` heading (Keep a Changelog format).
   Commit this.
2. **Tag the release commit** with a semantic-version tag prefixed `v`:

   ```bash
   git tag vX.Y.Z
   git push origin main --tags
   ```

   The tag MUST be immutable once pushed (FR-004) — never force-move an
   already-published tag. If a release was cut in error, publish a new
   patch version instead of rewriting the old tag.

3. **Publish a GitHub Release** for the new tag (via `gh release create vX.Y.Z
   --notes-file <(sed -n '/## \[X.Y.Z\]/,/## \[/p' CHANGELOG.md)` or the
   GitHub UI) whose release notes summarize the `CHANGELOG.md` section from
   step 1 (FR-011). This is what makes the release discoverable via the
   repository's Releases listing (FR-006, User Story 2) — a Git tag alone,
   without a published GitHub Release, does not satisfy FR-006.

4. **Verify the release installs**:

   ```bash
   uv tool install assess-cli --from git+https://github.com/Sh4d2e/assess-kit.git@vX.Y.Z
   assess --version   # should print X.Y.Z
   ```

## Why no manual version bump

`hatch-vcs` reads the version straight from `git describe` at build time.
Hand-maintaining a version string anywhere else risks it drifting from the
tag a user actually installs (the exact failure mode FR-007 exists to
prevent) — so there is deliberately nowhere else to edit it.

## Pre-release/dev builds

Building from an untagged commit (or a shallow clone without tag history)
produces a PEP 440 development version like `0.1.1.dev3+g<sha>` rather than
failing, thanks to `fallback_version = "0.0.0"` in
`[tool.hatch.version.raw-options]`. This is expected for local development
builds and is not itself a release.
