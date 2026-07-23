#!/usr/bin/env python
"""assess-init: scaffold .assess/ in the target project root"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402

ASSESS_KIT_ROOT = Path(__file__).resolve().parent.parent.parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)
    assess_dir = project_root / ".assess"

    if assess_dir.is_dir():
        c.emit_json({"result": "blocked", "reason": "already_initialized", "assess_dir": ".assess"})
        return c.EXIT_BLOCKED

    (assess_dir / "integrations").mkdir(parents=True)
    (assess_dir / "memory").mkdir(parents=True)
    (assess_dir / "workflows").mkdir(parents=True)
    shutil.copytree(ASSESS_KIT_ROOT / "scripts", assess_dir / "scripts")
    shutil.copytree(ASSESS_KIT_ROOT / "templates" / "assess-directory" / "templates", assess_dir / "templates")

    c.log_entry(project_root, "assess-init", "success", ".assess")
    c.emit_json({
        "result": "success",
        "assess_dir": ".assess",
        "created": ["integrations", "memory", "scripts", "templates", "workflows"],
    })
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
