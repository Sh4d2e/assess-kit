"""assess_cli.cli: the `assess` console-script entry point.

Dispatches each subcommand to the corresponding feature-001
scripts/python/assess_*.py module's own main(), in-process (Research Item 5)
-- never a subprocess shell-out, and never a second implementation of any
command's behavior. See specs/002-uv-tool-distribution/contracts/cli-entry-point.md
for the full command-mapping contract.

Top-level dispatch is done by hand rather than via argparse subparsers +
`nargs=argparse.REMAINDER`: that combination has a long-standing argparse
limitation where a flag immediately following the subcommand name (e.g.
`assess init --project-root .`) is misrouted as "unrecognized arguments"
instead of being captured into the remainder, because REMAINDER's greedy
matching gets confused by a leading `-`-prefixed token with no preceding
positional. Splitting argv ourselves sidesteps the bug entirely and is
simpler than working around it.
"""
from __future__ import annotations

import importlib
import sys

from assess_cli import __version__
from assess_cli._bundled import ensure_scripts_on_path

# subcommand name -> bundled module name (scripts/python/<module>.py)
_MODULE_NAMES = {
    "init": "assess_init",
    "provider-select": "assess_provider_select",
    "constitution": "assess_constitution",
    "define": "assess_define",
    "diagram": "assess_diagram",
    "review": "assess_review",
    "stride": "assess_stride",
}

SUBCOMMANDS = list(_MODULE_NAMES)

_USAGE = f"usage: assess [-h] [--version] {{{','.join(SUBCOMMANDS)}}} ...\n"


def _dispatch(subcommand: str, remaining_args: list[str]) -> int:
    ensure_scripts_on_path()
    module = importlib.import_module(_MODULE_NAMES[subcommand])
    original_argv = sys.argv
    try:
        sys.argv = [f"assess {subcommand}", *remaining_args]
        return module.main()
    finally:
        sys.argv = original_argv


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv

    if not argv:
        sys.stderr.write(_USAGE)
        return 2

    first = argv[0]

    if first in ("--version", "-V"):
        print(__version__)
        return 0

    if first in ("-h", "--help"):
        sys.stdout.write(_USAGE)
        return 0

    if first not in _MODULE_NAMES:
        sys.stderr.write(_USAGE)
        choices = ", ".join(f"'{s}'" for s in SUBCOMMANDS)
        sys.stderr.write(
            f"assess: error: argument subcommand: invalid choice: '{first}' (choose from {choices})\n"
        )
        return 2

    return _dispatch(first, argv[1:])


if __name__ == "__main__":
    sys.exit(main())
