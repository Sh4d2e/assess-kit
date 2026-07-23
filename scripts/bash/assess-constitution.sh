#!/usr/bin/env bash
# assess-constitution: create/update .assess/memory/constitution.md
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"

PROJECT_ROOT_ARG="."
PRINCIPLES_FILE=""
PRINCIPLES_INLINE=""
BUMP="patch"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    --principles-file) PRINCIPLES_FILE="$2"; shift 2 ;;
    --principles) PRINCIPLES_INLINE="$2"; shift 2 ;;
    --bump) BUMP="$2"; shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"

if ! is_initialized "$PROJECT_ROOT"; then
  emit_json '{"result": "blocked", "reason": "not_initialized"}'
  exit "$EXIT_BLOCKED"
fi

if [[ -z "$PRINCIPLES_FILE" && -z "$PRINCIPLES_INLINE" ]]; then
  emit_json '{"result": "error", "reason": "missing_principles", "hint": "pass --principles or --principles-file"}'
  exit "$EXIT_ERROR"
fi

if [[ -n "$PRINCIPLES_FILE" ]]; then
  PRINCIPLES_CONTENT="$(cat "$PRINCIPLES_FILE")"
else
  PRINCIPLES_CONTENT="$PRINCIPLES_INLINE"
fi

CONSTITUTION_PATH="$PROJECT_ROOT/.assess/memory/constitution.md"

CURRENT_VERSION="1.0.0"
if [[ -f "$CONSTITUTION_PATH" ]]; then
  EXTRACTED=$(grep -oE '\*\*Version\*\*: [0-9]+\.[0-9]+\.[0-9]+' "$CONSTITUTION_PATH" | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' || true)
  if [[ -n "$EXTRACTED" ]]; then
    IFS='.' read -r MAJOR MINOR PATCH <<< "$EXTRACTED"
    case "$BUMP" in
      major) MAJOR=$((MAJOR + 1)); MINOR=0; PATCH=0 ;;
      minor) MINOR=$((MINOR + 1)); PATCH=0 ;;
      *) PATCH=$((PATCH + 1)) ;;
    esac
    CURRENT_VERSION="$MAJOR.$MINOR.$PATCH"
  fi
fi

TODAY="$(date -u +%Y-%m-%d)"

{
  printf '%s\n\n' "$PRINCIPLES_CONTENT"
  printf '**Version**: %s | **Last Amended**: %s\n' "$CURRENT_VERSION" "$TODAY"
} | atomic_write "$CONSTITUTION_PATH"

# Warn about downstream artifacts that may need review (spec Edge Cases)
WARNINGS_JSON="[]"
DOWNSTREAM=()
[[ -f "$PROJECT_ROOT/.assess/assessment/definition.md" ]] && DOWNSTREAM+=("definition.md")
[[ -f "$PROJECT_ROOT/.assess/assessment/elements.md" ]] && DOWNSTREAM+=("elements.md")
[[ -f "$PROJECT_ROOT/.assess/assessment/stride-table.md" ]] && DOWNSTREAM+=("stride-table.md")
if [[ ${#DOWNSTREAM[@]} -gt 0 ]]; then
  ITEMS=""
  for d in "${DOWNSTREAM[@]}"; do
    [[ -n "$ITEMS" ]] && ITEMS+=","
    ITEMS+="\"$d\""
  done
  WARNINGS_JSON="[$ITEMS]"
fi

log_entry "$PROJECT_ROOT" "assess-constitution" "success" ".assess/memory/constitution.md"

emit_json "$(printf '{"result": "success", "constitution_path": ".assess/memory/constitution.md", "version": "%s", "downstream_artifacts_warning": %s}' "$CURRENT_VERSION" "$WARNINGS_JSON")"
