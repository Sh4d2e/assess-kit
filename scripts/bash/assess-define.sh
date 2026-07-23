#!/usr/bin/env bash
# assess-define: persist a system definition and its flagged open questions
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"

PROJECT_ROOT_ARG="."
DESCRIPTION=""
HAS_DESCRIPTION=0
FRAMEWORKS=()
OPEN_QUESTIONS=()
ANSWERS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-root) PROJECT_ROOT_ARG="$2"; shift 2 ;;
    --description) DESCRIPTION="$2"; HAS_DESCRIPTION=1; shift 2 ;;
    --framework) FRAMEWORKS+=("$2"); shift 2 ;;
    --open-question) OPEN_QUESTIONS+=("$2"); shift 2 ;;
    --answer) ANSWERS+=("$2"); shift 2 ;;
    *) shift ;;
  esac
done

PROJECT_ROOT="$(resolve_root "$PROJECT_ROOT_ARG")"
require_initialized_and_provider "$PROJECT_ROOT" "assess-define"

ASSESSMENT_DIR="$PROJECT_ROOT/.assess/assessment"
STATE_PATH="$ASSESSMENT_DIR/definition.state"
MD_PATH="$ASSESSMENT_DIR/definition.md"

# --- load existing state into parallel arrays ---
STATE_DESCRIPTION=""
STATE_FRAMEWORKS=()
Q_IDS=()
Q_STATUS=()
Q_TEXT=()
Q_ANSWER=()

if [[ -f "$STATE_PATH" ]]; then
  while IFS="$TSV_DELIM" read -r kind a b c_ d; do
    case "$kind" in
      DESCRIPTION) STATE_DESCRIPTION="$(tsv_unescape "$a")" ;;
      FRAMEWORK) STATE_FRAMEWORKS+=("$(tsv_unescape "$a")") ;;
      QUESTION)
        Q_IDS+=("$a"); Q_STATUS+=("$b"); Q_TEXT+=("$(tsv_unescape "$c_")"); Q_ANSWER+=("$(tsv_unescape "${d:-}")")
        ;;
    esac
  done < "$STATE_PATH"
fi

if [[ $HAS_DESCRIPTION -eq 1 ]]; then
  STATE_DESCRIPTION="$DESCRIPTION"
fi

for fw in "${FRAMEWORKS[@]:-}"; do
  [[ -z "$fw" ]] && continue
  FOUND=0
  for existing in "${STATE_FRAMEWORKS[@]:-}"; do
    [[ "$existing" == "$fw" ]] && FOUND=1
  done
  [[ $FOUND -eq 0 ]] && STATE_FRAMEWORKS+=("$fw")
done

NEXT_ID=$(( ${#Q_IDS[@]} + 1 ))
for qtext in "${OPEN_QUESTIONS[@]:-}"; do
  [[ -z "$qtext" ]] && continue
  Q_IDS+=("OQ-$NEXT_ID"); Q_STATUS+=("open"); Q_TEXT+=("$qtext"); Q_ANSWER+=("")
  NEXT_ID=$((NEXT_ID + 1))
done

for ans in "${ANSWERS[@]:-}"; do
  [[ -z "$ans" ]] && continue
  if [[ "$ans" != *"="* ]]; then
    emit_json '{"result": "error", "reason": "invalid_answer_format", "hint": "use OQ-1=text"}'
    exit "$EXIT_ERROR"
  fi
  QID="${ans%%=*}"
  ATEXT="${ans#*=}"
  FOUND=0
  for i in "${!Q_IDS[@]}"; do
    if [[ "${Q_IDS[$i]}" == "$QID" ]]; then
      Q_STATUS[$i]="resolved"
      Q_ANSWER[$i]="$ATEXT"
      FOUND=1
    fi
  done
  if [[ $FOUND -eq 0 ]]; then
    emit_json "$(printf '{"result": "error", "reason": "unknown_question_id", "question_id": "%s"}' "$(json_escape "$QID")")"
    exit "$EXIT_ERROR"
  fi
done

# --- write state ---
mkdir -p "$ASSESSMENT_DIR"
{
  printf 'DESCRIPTION%s%s\n' "$TSV_DELIM" "$(tsv_escape "$STATE_DESCRIPTION")"
  for fw in "${STATE_FRAMEWORKS[@]:-}"; do
    printf 'FRAMEWORK%s%s\n' "$TSV_DELIM" "$(tsv_escape "$fw")"
  done
  for i in "${!Q_IDS[@]}"; do
    printf 'QUESTION%s%s%s%s%s%s%s%s\n' "$TSV_DELIM" "${Q_IDS[$i]}" "$TSV_DELIM" "${Q_STATUS[$i]}" "$TSV_DELIM" "$(tsv_escape "${Q_TEXT[$i]}")" "$TSV_DELIM" "$(tsv_escape "${Q_ANSWER[$i]}")"
  done
} | atomic_write "$STATE_PATH"

# --- render markdown ---
{
  printf '# System Definition\n\n%s\n\n' "$STATE_DESCRIPTION"
  if [[ ${#STATE_FRAMEWORKS[@]} -gt 0 ]]; then
    printf '## Compliance Frameworks\n'
    for fw in "${STATE_FRAMEWORKS[@]}"; do
      printf -- '- %s\n' "$fw"
    done
    printf '\n'
  fi
  printf '## Open Questions\n'
  if [[ ${#Q_IDS[@]} -eq 0 ]]; then
    printf '_None._\n'
  else
    for i in "${!Q_IDS[@]}"; do
      if [[ -n "${Q_ANSWER[$i]}" ]]; then
        printf -- '- **%s** [%s]: %s — **Answer**: %s\n' "${Q_IDS[$i]}" "${Q_STATUS[$i]}" "${Q_TEXT[$i]}" "${Q_ANSWER[$i]}"
      else
        printf -- '- **%s** [%s]: %s\n' "${Q_IDS[$i]}" "${Q_STATUS[$i]}" "${Q_TEXT[$i]}"
      fi
    done
  fi
} | atomic_write "$MD_PATH"

log_entry "$PROJECT_ROOT" "assess-define" "success" ".assess/assessment/definition.md"

OQ_JSON=""
for i in "${!Q_IDS[@]}"; do
  [[ -n "$OQ_JSON" ]] && OQ_JSON+=","
  OQ_JSON+=$(printf '{"id": "%s", "status": "%s", "question": "%s"}' "${Q_IDS[$i]}" "${Q_STATUS[$i]}" "$(json_escape "${Q_TEXT[$i]}")")
done

emit_json "$(printf '{"result": "success", "definition_path": ".assess/assessment/definition.md", "open_questions": [%s]}' "$OQ_JSON")"
