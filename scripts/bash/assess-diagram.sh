#!/usr/bin/env bash
# assess-diagram: store and associate a diagram with the current assessment
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"

TEXT_EXT="mmd puml plantuml txt md"
IMAGE_EXT="png jpg jpeg svg gif"

PROJECT_ROOT_ARG="."
FILE_ARG=""
TYPE_ARG="other"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    --file) FILE_ARG="$2"; shift 2 ;;
    --type) TYPE_ARG="$2"; shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"
require_initialized_and_provider "$PROJECT_ROOT" "assess-diagram"

ASSESSMENT_DIR="$PROJECT_ROOT/.assess/assessment"
DIAGRAMS_DIR="$ASSESSMENT_DIR/diagrams"
STATE_PATH="$ASSESSMENT_DIR/diagrams.state"
INDEX_PATH="$DIAGRAMS_DIR/index.json"

# --- load existing state ---
IDS=(); STATUSES=(); TYPES=(); FORMATS=(); STORED=(); SRCNAMES=(); FAILREASONS=(); ADDEDATS=()
if [[ -f "$STATE_PATH" ]]; then
  while IFS="$TSV_DELIM" read -r kind id status dtype fmt stored srcname failreason addedat; do
    [[ "$kind" != "DIAGRAM" ]] && continue
    IDS+=("$id"); STATUSES+=("$status"); TYPES+=("$dtype"); FORMATS+=("$fmt")
    STORED+=("$(tsv_unescape "${stored:-}")"); SRCNAMES+=("$(tsv_unescape "${srcname:-}")")
    FAILREASONS+=("$(tsv_unescape "${failreason:-}")"); ADDEDATS+=("${addedat:-}")
  done < "$STATE_PATH"
fi

NEXT_ID=$(( ${#IDS[@]} + 1 ))
DIAGRAM_ID="D-$NEXT_ID"
ADDED_AT="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
SRC_FILENAME="$(basename "$FILE_ARG")"
EXT="${SRC_FILENAME##*.}"
EXT_LC="$(printf '%s' "$EXT" | tr '[:upper:]' '[:lower:]')"

STATUS=""
FORMAT="unknown"
STORED_PATH=""
FAILURE_REASON=""

if [[ ! -f "$FILE_ARG" ]]; then
  STATUS="failed"
  FAILURE_REASON="source file not found"
elif [[ " $TEXT_EXT " != *" $EXT_LC "* && " $IMAGE_EXT " != *" $EXT_LC "* ]]; then
  STATUS="failed"
  FAILURE_REASON="unsupported file format"
else
  if [[ " $TEXT_EXT " == *" $EXT_LC "* ]]; then FORMAT="text"; else FORMAT="image"; fi
  mkdir -p "$DIAGRAMS_DIR"
  DEST_NAME="$DIAGRAM_ID.$EXT_LC"
  cp "$FILE_ARG" "$DIAGRAMS_DIR/$DEST_NAME"
  STATUS="accepted"
  STORED_PATH=".assess/assessment/diagrams/$DEST_NAME"
fi

IDS+=("$DIAGRAM_ID"); STATUSES+=("$STATUS"); TYPES+=("$TYPE_ARG"); FORMATS+=("$FORMAT")
STORED+=("$STORED_PATH"); SRCNAMES+=("$SRC_FILENAME"); FAILREASONS+=("$FAILURE_REASON"); ADDEDATS+=("$ADDED_AT")

mkdir -p "$DIAGRAMS_DIR"
{
  for i in "${!IDS[@]}"; do
    printf 'DIAGRAM%s%s%s%s%s%s%s%s%s%s%s%s%s%s%s%s\n' \
      "$TSV_DELIM" "${IDS[$i]}" "$TSV_DELIM" "${STATUSES[$i]}" "$TSV_DELIM" "${TYPES[$i]}" "$TSV_DELIM" "${FORMATS[$i]}" \
      "$TSV_DELIM" "$(tsv_escape "${STORED[$i]}")" "$TSV_DELIM" "$(tsv_escape "${SRCNAMES[$i]}")" "$TSV_DELIM" "$(tsv_escape "${FAILREASONS[$i]}")" "$TSV_DELIM" "${ADDEDATS[$i]}"
  done
} | atomic_write "$STATE_PATH"

# --- render index.json ---
{
  printf '{\n  "diagrams": [\n'
  for i in "${!IDS[@]}"; do
    [[ $i -gt 0 ]] && printf ',\n'
    STORED_JSON="null"
    [[ -n "${STORED[$i]}" ]] && STORED_JSON="\"$(json_escape "${STORED[$i]}")\""
    FAIL_JSON="null"
    [[ -n "${FAILREASONS[$i]}" ]] && FAIL_JSON="\"$(json_escape "${FAILREASONS[$i]}")\""
    printf '    {\n      "diagram_id": "%s",\n      "status": "%s",\n      "diagram_type": "%s",\n      "format": "%s",\n      "stored_path": %s,\n      "source_filename": "%s",\n      "failure_reason": %s,\n      "added_at": "%s"\n    }' \
      "${IDS[$i]}" "${STATUSES[$i]}" "${TYPES[$i]}" "${FORMATS[$i]}" "$STORED_JSON" "$(json_escape "${SRCNAMES[$i]}")" "$FAIL_JSON" "${ADDEDATS[$i]}"
  done
  printf '\n  ]\n}\n'
} | atomic_write "$INDEX_PATH"

log_entry "$PROJECT_ROOT" "assess-diagram" "success" "$STORED_PATH"

if [[ "$STATUS" == "accepted" ]]; then
  emit_json "$(printf '{"result": "success", "diagram_id": "%s", "status": "accepted", "stored_path": "%s"}' "$DIAGRAM_ID" "$STORED_PATH")"
else
  emit_json "$(printf '{"result": "success", "diagram_id": "%s", "status": "failed", "failure_reason": "%s"}' "$DIAGRAM_ID" "$(json_escape "$FAILURE_REASON")")"
fi
