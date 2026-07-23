#!/usr/bin/env python
"""assess-provider-select: record the chosen LLM provider and create its skill-mapping directory"""
import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assess_common as c  # noqa: E402

ASSESS_KIT_ROOT = Path(__file__).resolve().parent.parent.parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--provider", required=True)
    args = parser.parse_args()

    project_root = c.resolve_root(args.project_root)

    if not c.is_initialized(project_root):
        c.emit_json({"result": "blocked", "reason": "not_initialized"})
        return c.EXIT_BLOCKED

    allow_list = json.loads((ASSESS_KIT_ROOT / "templates" / "provider-allow-list.json").read_text())
    supported = allow_list["supported_providers"]

    if args.provider not in supported:
        c.log_entry(project_root, "assess-provider-select", "blocked", None)
        c.emit_json({
            "result": "blocked",
            "reason": "unsupported_provider",
            "supported_providers": supported,
        })
        return c.EXIT_BLOCKED

    skill_mapping_src = ASSESS_KIT_ROOT / "templates" / "provider-mappings" / args.provider
    skill_mapping_dest = project_root / ".claude" / "skills"
    skill_mapping_dest.mkdir(parents=True, exist_ok=True)
    for skill_dir in skill_mapping_src.iterdir():
        if not skill_dir.is_dir():
            continue
        dest = skill_mapping_dest / skill_dir.name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(skill_dir, dest)

    provider_config = {
        "provider_id": args.provider,
        "selected_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skill_mapping_path": ".claude",
    }
    c.atomic_write(
        project_root / ".assess" / "integrations" / "provider.json",
        json.dumps(provider_config, indent=2) + "\n",
    )

    c.log_entry(project_root, "assess-provider-select", "success", ".assess/integrations/provider.json")
    c.emit_json({"result": "success", "provider_id": args.provider, "skill_mapping_path": ".claude"})
    return c.EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
