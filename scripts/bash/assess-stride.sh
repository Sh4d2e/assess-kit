#!/usr/bin/env bash
# assess-stride: map elements.md rows to the STRIDE methodology
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"

STRIDE_CATEGORIES="Spoofing Tampering Repudiation InformationDisclosure DenialOfService ElevationOfPrivilege"
# spaces within multi-word categories are encoded above without spaces for the containment check below;
# the human-facing / accepted values (with spaces) are validated against this normalized form.

is_valid_category() {
  local cat="$1" normalized
  normalized="${cat// /}"
  [[ " $STRIDE_CATEGORIES " == *" $normalized "* ]]
}

PROJECT_ROOT_ARG="."
FINDINGS_RAW=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    --finding) FINDINGS_RAW+=("$2"); shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"
require_initialized_and_provider "$PROJECT_ROOT" "assess-stride"

ASSESSMENT_DIR="$PROJECT_ROOT/.assess/assessment"
ELEMENTS_STATE="$ASSESSMENT_DIR/elements.state"

if [[ ! -f "$ELEMENTS_STATE" ]]; then
  log_entry "$PROJECT_ROOT" "assess-stride" "blocked" ""
  emit_json '{"result": "blocked", "reason": "elements_missing", "hint": "run assess-review first"}'
  exit "$EXIT_BLOCKED"
fi

VALID_ELEMENT_IDS=" "
while IFS="$TSV_DELIM" read -r kind eid _rest; do
  [[ "$kind" == "ELEMENT" ]] && VALID_ELEMENT_IDS+="$eid "
done < "$ELEMENTS_STATE"

F_EIDS=(); F_CATS=(); F_RISKS=()
for raw in "${FINDINGS_RAW[@]:-}"; do
  [[ -z "$raw" ]] && continue
  EID="${raw%%|*}"
  REST="${raw#*|}"
  CAT="${REST%%|*}"
  RISK="${REST#*|}"
  if [[ "$REST" == "$raw" || "$RISK" == "$REST" ]]; then
    emit_json '{"result": "error", "reason": "invalid_finding_format", "hint": "use element_id|stride_category|potential_risk"}'
    exit "$EXIT_ERROR"
  fi
  if [[ "$VALID_ELEMENT_IDS" != *" $EID "* ]]; then
    emit_json "$(printf '{"result": "error", "reason": "unknown_element_id", "element_id": "%s"}' "$(json_escape "$EID")")"
    exit "$EXIT_ERROR"
  fi
  if ! is_valid_category "$CAT"; then
    emit_json "$(printf '{"result": "error", "reason": "invalid_stride_category", "stride_category": "%s", "allowed": ["Spoofing", "Tampering", "Repudiation", "Information Disclosure", "Denial of Service", "Elevation of Privilege"]}' "$(json_escape "$CAT")")"
    exit "$EXIT_ERROR"
  fi
  F_EIDS+=("$EID"); F_CATS+=("$CAT"); F_RISKS+=("$RISK")
done

STRIDE_STATE="$ASSESSMENT_DIR/stride.state"
STRIDE_MD="$ASSESSMENT_DIR/stride-table.md"

{
  for i in "${!F_EIDS[@]}"; do
    printf 'FINDING%s%s%s%s%s%s%s\n' \
      "$TSV_DELIM" "${F_EIDS[$i]}" "$TSV_DELIM" "${F_CATS[$i]}" "$TSV_DELIM" "$(tsv_escape "${F_RISKS[$i]}")" "$TSV_DELIM"
  done
} | atomic_write "$STRIDE_STATE"

{
  printf '# STRIDE Findings\n\n| STRIDE Category | Element | Potential Risk | Notes |\n|---|---|---|---|\n'
  for i in "${!F_EIDS[@]}"; do
    printf '| %s | %s | %s |  |\n' "${F_CATS[$i]}" "${F_EIDS[$i]}" "${F_RISKS[$i]}"
  done
  printf '\n'
} | atomic_write "$STRIDE_MD"

log_entry "$PROJECT_ROOT" "assess-stride" "success" ".assess/assessment/stride-table.md"

emit_json "$(printf '{"result": "success", "stride_table_path": ".assess/assessment/stride-table.md", "finding_count": %d}' "${#F_EIDS[@]}")"
