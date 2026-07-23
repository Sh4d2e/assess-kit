"""assess_cli: the installable console-script front end for Assess Kit (feature 002).

This package never reimplements command behavior -- it only bundles copies
of ../../scripts/ and ../../templates/ (via the build backend's
force-include config) and dispatches to the existing
scripts/python/assess_*.py modules from feature 001. See
specs/002-uv-tool-distribution/plan.md for the full rationale.
"""
from __future__ import annotations

from importlib import metadata

try:
    __version__ = metadata.version("assess-cli")
except metadata.PackageNotFoundError:
    # Running from a source checkout that was never built/installed
    # (e.g. `python src/assess_cli/cli.py` directly during development).
    __version__ = "0+unknown"

__all__ = ["__version__"]
