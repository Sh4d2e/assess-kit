"""Locates the scripts/templates payload bundled into the assess_cli package.

Per research.md item 4: uses importlib.resources rather than a __file__-relative
walk, since that's the correct tool for a *packaged* distribution and works
uniformly whether assess_cli is running from an installed wheel or an
editable/dev checkout.
"""
from __future__ import annotations

import sys
from importlib import resources
from pathlib import Path


def bundled_root() -> Path:
    """The assess_cli package directory itself (contains scripts/ and templates/)."""
    return Path(str(resources.files("assess_cli")))


def _dev_checkout_fallback_root() -> Path | None:
    """Fallback for a raw, unbuilt source checkout.

    `assess_cli/scripts` and `assess_cli/templates` only exist inside
    `bundled_root()` once the build backend's force-include step has run
    (i.e. an installed wheel, or a proper editable install). Running
    straight against `src/assess_cli/` on `sys.path` with no build step at
    all -- a normal local test/dev workflow -- has neither, so fall back to
    the repo-root `scripts/`/`templates/` directories directly.
    """
    repo_root = Path(__file__).resolve().parent.parent.parent
    if (repo_root / "scripts").is_dir() and (repo_root / "templates").is_dir():
        return repo_root
    return None


def bundled_scripts_python_dir() -> Path:
    root = bundled_root()
    if not (root / "scripts").is_dir():
        fallback = _dev_checkout_fallback_root()
        if fallback is not None:
            return fallback / "scripts" / "python"
    return root / "scripts" / "python"


def bundled_templates_dir() -> Path:
    root = bundled_root()
    if not (root / "templates").is_dir():
        fallback = _dev_checkout_fallback_root()
        if fallback is not None:
            return fallback / "templates"
    return root / "templates"


def ensure_scripts_on_path() -> None:
    """Add the bundled scripts/python directory to sys.path.

    Feature 001's assess_*.py modules each do their own
    `sys.path.insert(0, str(Path(__file__).resolve().parent))` before
    `import assess_common`, and derive their own ASSESS_KIT_ROOT via
    `Path(__file__).resolve().parent.parent.parent` -- both patterns keep
    working unmodified once this directory is importable, because the
    build's force-include mapping (pyproject.toml) preserves the same
    scripts/templates layout under assess_cli/ that exists at the repo
    root today.
    """
    scripts_dir = str(bundled_scripts_python_dir())
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
