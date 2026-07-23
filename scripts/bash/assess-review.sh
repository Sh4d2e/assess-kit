#!/usr/bin/env bash
# assess-review: consolidate the definition and diagrams into elements.md
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"

PROJECT_ROOT_ARG="."
ELEMENTS_RAW=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    --element) ELEMENTS_RAW+=("$2"); shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"
require_initialized_and_provider "$PROJECT_ROOT" "assess-review"

ASSESSMENT_DIR="$PROJECT_ROOT/.assess/assessment"
DEFINITION_STATE="$ASSESSMENT_DIR/definition.state"

if [[ ! -f "$DEFINITION_STATE" ]]; then
  log_entry "$PROJECT_ROOT" "assess-review" "blocked" ""
  emit_json '{"result": "blocked", "reason": "no_definition"}'
  exit "$EXIT_BLOCKED"
fi

E_IDS=(); E_NAMES=(); E_DESCS=(); E_SOURCES=()
N=0
for raw in "${ELEMENTS_RAW[@]:-}"; do
  [[ -z "$raw" ]] && continue
  N=$((N + 1))
  NAME="${raw%%|*}"
  REST="${raw#*|}"
  DESC="${REST%%|*}"
  SRC="${REST#*|}"
  if [[ "$REST" == "$raw" || "$SRC" == "$REST" ]]; then
    emit_json '{"result": "error", "reason": "invalid_element_format", "hint": "use name|description|source"}'
    exit "$EXIT_ERROR"
  fi
  E_IDS+=("E-$N"); E_NAMES+=("$NAME"); E_DESCS+=("$DESC"); E_SOURCES+=("$SRC")
done

ELEMENTS_STATE="$ASSESSMENT_DIR/elements.state"
ELEMENTS_MD="$ASSESSMENT_DIR/elements.md"

{
  for i in "${!E_IDS[@]}"; do
    printf 'ELEMENT%s%s%s%s%s%s%s%s\n' \
      "$TSV_DELIM" "${E_IDS[$i]}" "$TSV_DELIM" "$(tsv_escape "${E_NAMES[$i]}")" \
      "$TSV_DELIM" "$(tsv_escape "${E_DESCS[$i]}")" "$TSV_DELIM" "$(tsv_escape "${E_SOURCES[$i]}")"
  done
} | atomic_write "$ELEMENTS_STATE"

{
  printf '# Elements\n\n'
  if [[ ${#E_IDS[@]} -eq 0 ]]; then
    printf '_No elements identified yet._\n'
  else
    for i in "${!E_IDS[@]}"; do
      printf '## %s: %s\n%s\n**Source**: %s\n\n' "${E_IDS[$i]}" "${E_NAMES[$i]}" "${E_DESCS[$i]}" "${E_SOURCES[$i]}"
    done
  fi
} | atomic_write "$ELEMENTS_MD"

OPEN_COUNT=0
if [[ -f "$DEFINITION_STATE" ]]; then
  while IFS="$TSV_DELIM" read -r kind _id status _rest; do
    [[ "$kind" == "QUESTION" && "$status" == "open" ]] && OPEN_COUNT=$((OPEN_COUNT + 1))
  done < "$DEFINITION_STATE"
fi

WARNINGS_JSON="[]"
if [[ $OPEN_COUNT -gt 0 ]]; then
  WARNINGS_JSON="$(printf '[{"type": "unresolved_open_questions", "count": %d}]' "$OPEN_COUNT")"
fi

log_entry "$PROJECT_ROOT" "assess-review" "success" ".assess/assessment/elements.md"

emit_json "$(printf '{"result": "success", "elements_path": ".assess/assessment/elements.md", "element_count": %d, "warnings": %s}' "${#E_IDS[@]}" "$WARNINGS_JSON")"
