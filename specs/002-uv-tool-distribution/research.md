# Phase 0 Research: UV Tool Distribution

## 1. How `uv tool install --from git+URL@tag` actually resolves a package

**Decision**: Treat this exactly like any other PEP 517 install: `uv`
clones the repo at the given ref, reads `pyproject.toml`, invokes the
declared `[build-system]` backend to build a wheel, and installs that wheel
into an isolated tool-specific virtual environment (`uv`'s own managed
location, e.g. `~/.local/share/uv/tools/<name>` on Unix, an AppData path on
Windows), then places a shim for each `[project.scripts]` entry point on
the user's tool `bin`/`Scripts` directory (which `uv` expects to be on
PATH, prompting the user to run `uv tool update-shell` if it isn't).

**Rationale**: This is standard `uv`/`pipx`-style tool installation
behavior, not something specific to this project. The only project-side
responsibility is producing a buildable, correctly-configured
`pyproject.toml` with a working `[project.scripts]` entry — everything
about *where* it installs and *how* the shim is exposed is `uv`'s job, not
ours (matches spec Edge Cases: missing-`uv` and bad-tag failures are
`uv`/git's own errors, not this project's to handle).

**Alternatives considered**:
- *Publish to PyPI and let users `uv tool install assess-cli`* — rejected:
  explicitly out of scope per the spec (Assumptions: "No publishing to a
  package index... is in scope"), and the user's own example uses the
  `--from git+...` form directly.

## 2. Build backend: Hatchling, and bundling `scripts/`/`templates/` from outside `src/`

**Decision**: Use **Hatchling** as the build backend, with its
`[tool.hatch.build.targets.wheel.force-include]` mechanism to map the
existing repo-root `scripts/` and `templates/` directories into the wheel
under `assess_cli/scripts/` and `assess_cli/templates/`, without physically
moving those directories out of feature 001's established locations.

**Rationale**: Hatchling is a lightweight, standards-based backend with
first-class support for including arbitrary source-tree paths into a wheel
at a different destination path — exactly the "bundle sibling directories,
don't move them" requirement from FR-012 and this plan's Project Structure.
This avoids a disruptive repository restructuring that would invalidate
already-passing feature-001 tests referencing `scripts/bash/...` etc. by
their current repo-root-relative paths.

**Alternatives considered**:
- *setuptools with `package_data`/`MANIFEST.in`* — rejected: `package_data`
  only includes files already inside a package directory; including
  sibling, non-package directories like repo-root `scripts/` requires
  either `data_files` (which doesn't reliably land inside the *importable*
  package at install time — it targets `sys.prefix`-relative locations
  instead) or manually restructuring the source tree. Hatchling's
  force-include is a more direct fit for "include this other directory
  as if it were part of the package."
- *Move `scripts/`/`templates/` under `src/assess_cli/`* — rejected: this
  is the more "conventional" packaging layout, but it would touch every
  feature-001 file, its already-passing tests, its documentation, and the
  contracts that reference these paths — a large, out-of-proportion blast
  radius for a packaging-only feature that FR-012 explicitly says must not
  disturb the existing scripts.

**Constitution justification** (Operational Constraints: "Any new external
dependency... MUST be justified against Principles I, III, and V before
adoption"): Hatchling is build-time-only — it never ships inside the
installed `assess` tool's runtime, so it cannot introduce a runtime attack
surface (**Principle I**, Security by Default) or a runtime dependency on
any particular provider/toolchain the installed CLI itself would carry
forward (**Principle III**, Provider Independence — this is about the
*distribution build process*, not the LLM-provider boundary, but the same
"don't lock the finished artifact to one vendor's tooling" spirit applies:
the built wheel is a standard PEP 517 artifact any compliant installer can
consume, not a Hatchling-specific format). It fails safe (**Principle V**)
in the sense that a build failure is loud and blocks installation entirely
— there is no silent partial-build state a user could end up depending on.
Per Principle I's dependency-currency requirement, `hatchling`/`hatch-vcs`
MUST be included in whatever dependency vulnerability-scanning process the
project adopts (tracked as a Polish-phase task in tasks.md) even though
they are build-time-only.

## 3. Version resolution from the Git tag

**Decision**: Use **`hatch-vcs`** (Hatchling's VCS-based versioning plugin,
built on `setuptools-scm`'s tag-parsing logic) so `assess_cli.__version__`
is derived automatically from the checked-out Git tag at build time —
no manually maintained version string to fall out of sync with the tag a
user actually installed.

**Rationale**: Directly satisfies FR-007 ("the installed CLI...version MUST
match the git tag it was installed from") without a manual release-time
step that could be forgotten. Since `uv tool install --from git+...@vX.Y.Z`
always builds from a real tag checkout, `hatch-vcs` has exactly the
Git metadata it needs at build time.

**Alternatives considered**:
- *Hardcode a version string in `__init__.py`, bumped manually per
  release* — rejected: directly risks the FR-007 guarantee (a forgotten
  bump would make the reported version lie about what's actually
  installed); `hatch-vcs` removes the human step entirely.

## 4. Resolving bundled `scripts/`/`templates/` at runtime (installed vs. dev checkout)

**Decision**: `assess_cli._bundled` resolves the bundled payload via
`importlib.resources.files("assess_cli") / "scripts"` (and `/ "templates"`)
as the primary path — this works uniformly whether `assess_cli` is running
from an installed wheel (where Hatchling's force-include placed the copies
under the installed package) or from an **editable/dev install** of this
repository (where the same force-include mapping applies to the editable
wheel's file pointers). No separate "dev vs. installed" branch is needed in
application code — `importlib.resources` abstracts over both.

**Rationale**: `importlib.resources` (stdlib since Python 3.9, with the
`files()` API) is the standards-based way to locate package data without
caring whether the package is a zipped wheel, an unpacked install, or an
editable install — it removes the need for fragile `__file__`-relative
path-walking logic (which is exactly the class of bug feature 001 had to
work around for its own `ASSESS_KIT_ROOT` resolution in the script-only
distribution mode, and which this plan deliberately avoids repeating for
the packaged mode).

**Alternatives considered**:
- *`Path(__file__).resolve().parent / "scripts"` style resolution, mirroring
  `assess-init.sh`'s `ASSESS_KIT_ROOT` pattern* — rejected for the packaged
  entry point specifically: that pattern assumes a plain filesystem layout,
  which does not reliably hold for all wheel/zip-import installation
  layouts `uv`/pip may use. `importlib.resources` is the correct tool for a
  *packaged* Python distribution; the `__file__`-relative approach remains
  correct and unchanged for the *unpackaged* script-only distribution mode
  from feature 001, which is a different distribution channel with
  different constraints.

**Implementation addendum**: `importlib.resources.files("assess_cli")`
alone was not actually sufficient in practice. Running against a raw,
unbuilt source checkout (`src/assess_cli/` added to `sys.path` directly,
with no build step) resolves `assess_cli` as a real package, but
`assess_cli/scripts` and `assess_cli/templates` don't physically exist
there yet — those only appear once the build backend's force-include step
has run (an installed wheel, or an editable install). `_bundled.py` now
detects this (`assess_cli/scripts` missing under the resolved package root)
and falls back to the repo-root `scripts/`/`templates/` directories
directly, computed via `Path(__file__).resolve().parent.parent.parent`.
This keeps the primary, documented resolution path
(`importlib.resources`) correct for the real distribution channel this
feature ships, while not requiring every local test run to go through a
full build first.

## 5. CLI dispatch pattern

**Decision**: `assess_cli.cli` uses stdlib `argparse` with subparsers, one
per command (`init`, `provider-select`, `constitution`, `define`,
`diagram`, `review`, `stride`), each subparser accepting the same flags the
corresponding `scripts/python/assess_*.py` module already defines via its
own `argparse` setup. `cli.py` imports each `assess_*` module's `main()`
function directly (in-process function call, not a subprocess shell-out)
and calls it with the parsed/forwarded arguments, after resolving the
bundled-scripts path (Research Item 4) onto `sys.path` if needed so the
existing `scripts/python/assess_*.py` modules' own internal
`sys.path.insert(...)`-based imports of `assess_common` continue to work
unmodified.

**Rationale**: In-process function calls avoid the overhead and platform-
specific quoting hazards of shelling out to a subprocess for every command
(a real, encountered class of bug in feature 001's PowerShell/Bash
interop). Reusing each module's existing `argparse` definitions (rather
than redefining every flag a second time in `cli.py`) keeps the two
argument surfaces from drifting apart.

**Alternatives considered**:
- *`assess` subprocess-shells-out to whichever runtime's script matches the
  host OS* — rejected: reintroduces the same subprocess-quoting/encoding
  hazards feature 001 spent significant effort debugging (BOM handling,
  path-separator handling, `IFS` bugs), for no benefit — Python is already
  a hard precondition of this specific distribution channel, so there is no
  reason to prefer shelling out to `scripts/python/assess_*.py` over
  importing it directly.
- *Third-party CLI framework (Click/Typer)* — rejected: adds a runtime
  dependency the rest of this project has deliberately avoided (Operational
  Constraints); `argparse`'s subparser support is sufficient for seven flat
  subcommands with no deeply nested command groups.

**Implementation addendum**: the originally planned `argparse` subparsers +
`nargs=argparse.REMAINDER` approach (one subparser per subcommand, each
with a single `REMAINDER` positional to capture forwarded flags) was
implemented and then abandoned after a real, reproduced bug: a flag
immediately following the subcommand name (e.g. `assess init
--project-root .`) was misrouted as "unrecognized arguments" rather than
captured into the remainder. This is a known argparse limitation — greedy
`REMAINDER` matching does not reliably absorb a leading `-`-prefixed token
with no preceding positional. `cli.py` now splits `argv` by hand
(`argv[0]` as the subcommand, `argv[1:]` forwarded verbatim) instead of
using argparse subparsers at the top level at all, which sidesteps the bug
entirely and turned out simpler than working around it. `argparse` is still
used, just one level down — inside each dispatched feature-001 module,
unchanged.

## Output

All Technical Context items resolved; no `NEEDS CLARIFICATION` markers
remain.
