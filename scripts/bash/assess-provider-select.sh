#!/usr/bin/env bash
# assess-provider-select: record the chosen LLM provider and create its skill-mapping directory
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"
ASSESS_KIT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ALLOW_LIST_FILE="$ASSESS_KIT_ROOT/templates/provider-allow-list.json"

PROJECT_ROOT_ARG="."
PROVIDER=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    --provider) PROVIDER="$2"; shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"

if ! is_initialized "$PROJECT_ROOT"; then
  emit_json '{"result": "blocked", "reason": "not_initialized"}'
  exit "$EXIT_BLOCKED"
fi

# Supported providers currently map 1:1 to a subdirectory under templates/provider-mappings/
# (the allow-list's only key, "supported_providers", contains an underscore so it never
# matches this hyphen/alnum-only pattern -- only the provider id values do)
SUPPORTED=$(grep -oE '"[a-z0-9-]+"' "$ALLOW_LIST_FILE" | tr -d '"' | tr '\n' ',' | sed 's/,$//')
IFS=',' read -ra SUPPORTED_ARR <<< "$SUPPORTED"

FOUND=0
for p in "${SUPPORTED_ARR[@]}"; do
  [[ "$p" == "$PROVIDER" ]] && FOUND=1
done

if [[ $FOUND -eq 0 ]]; then
  LIST_JSON=""
  for p in "${SUPPORTED_ARR[@]}"; do
    [[ -n "$LIST_JSON" ]] && LIST_JSON+=","
    LIST_JSON+="\"$p\""
  done
  log_entry "$PROJECT_ROOT" "assess-provider-select" "blocked" ""
  emit_json "$(printf '{"result": "blocked", "reason": "unsupported_provider", "supported_providers": [%s]}' "$LIST_JSON")"
  exit "$EXIT_BLOCKED"
fi

SKILL_MAPPING_SRC="$ASSESS_KIT_ROOT/templates/provider-mappings/$PROVIDER"
SKILL_MAPPING_DEST="$PROJECT_ROOT/.claude/skills"

mkdir -p "$SKILL_MAPPING_DEST"
for skill_dir in "$SKILL_MAPPING_SRC"/*/; do
  skill_name="$(basename "$skill_dir")"
  rm -rf "${SKILL_MAPPING_DEST:?}/$skill_name"
  cp -R "$skill_dir" "$SKILL_MAPPING_DEST/$skill_name"
done

mkdir -p "$PROJECT_ROOT/.assess/integrations"
TS="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
{
  printf '{\n'
  printf '  "provider_id": "%s",\n' "$(json_escape "$PROVIDER")"
  printf '  "selected_at": "%s",\n' "$TS"
  printf '  "skill_mapping_path": ".claude"\n'
  printf '}\n'
} | atomic_write "$PROJECT_ROOT/.assess/integrations/provider.json"

log_entry "$PROJECT_ROOT" "assess-provider-select" "success" ".assess/integrations/provider.json"

emit_json "$(printf '{"result": "success", "provider_id": "%s", "skill_mapping_path": ".claude"}' "$(json_escape "$PROVIDER")")"
