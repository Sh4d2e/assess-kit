#!/usr/bin/env bash
# assess-init: scaffold .assess/ in the target project root
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"
ASSESS_KIT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

PROJECT_ROOT_ARG="."
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"
ASSESS_DIR="$PROJECT_ROOT/.assess"

if [[ -d "$ASSESS_DIR" ]]; then
  emit_json '{"result": "blocked", "reason": "already_initialized", "assess_dir": ".assess"}'
  exit "$EXIT_BLOCKED"
fi

mkdir -p "$ASSESS_DIR/integrations" "$ASSESS_DIR/memory" "$ASSESS_DIR/workflows"
cp -R "$ASSESS_KIT_ROOT/scripts" "$ASSESS_DIR/scripts"
cp -R "$ASSESS_KIT_ROOT/templates/assess-directory/templates" "$ASSESS_DIR/templates"

log_entry "$PROJECT_ROOT" "assess-init" "success" ".assess"

emit_json '{"result": "success", "assess_dir": ".assess", "created": ["integrations", "memory", "scripts", "templates", "workflows"]}'
