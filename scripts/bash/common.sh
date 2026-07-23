#!/usr/bin/env bash
# Shared helpers for assess-kit Bash scripts.
# Source this file: source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

EXIT_SUCCESS=0
EXIT_ERROR=1
EXIT_BLOCKED=2

# Field delimiter for internal *.state TSV-like files. Deliberately NOT a tab:
# `read -r ... <<< "$line"` with IFS set to a whitespace character (tab/space/
# newline) collapses consecutive delimiters and silently drops empty middle
# fields. ASCII Unit Separator avoids that class of bug and is never expected
# to appear in user-entered text.
TSV_DELIM=$'\x1f'

# json_escape STRING -> prints an escaped string safe for a JSON double-quoted value
json_escape() {
  local s=$1
  s=${s//\\/\\\\}
  s=${s//\"/\\\"}
  s=${s//$'\n'/\\n}
  s=${s//$'\r'/\\r}
  s=${s//$'\t'/\\t}
  printf '%s' "$s"
}

# resolve_root PATH -> prints the absolute path, or exits EXIT_ERROR if it does not exist
resolve_root() {
  local root=$1
  local resolved
  resolved=$(cd "$root" 2>/dev/null && pwd) || {
    printf 'ERROR: project root "%s" does not exist\n' "$root" >&2
    exit "$EXIT_ERROR"
  }
  printf '%s' "$resolved"
}

# assert_within_project PROJECT_ROOT TARGET_PATH
# Refuses to proceed (EXIT_ERROR) if TARGET_PATH resolves outside PROJECT_ROOT/.assess or PROJECT_ROOT/.claude
assert_within_project() {
  local project_root=$1 target=$2
  local target_dir target_base resolved_dir resolved
  target_dir=$(dirname "$target")
  target_base=$(basename "$target")
  mkdir -p "$target_dir"
  resolved_dir=$(cd "$target_dir" && pwd)
  resolved="$resolved_dir/$target_base"
  case "$resolved" in
    "$project_root/.assess"/*|"$project_root/.assess"|"$project_root/.claude"/*|"$project_root/.claude")
      return 0
      ;;
    *)
      printf 'ERROR: refusing to write outside .assess/ or .claude/: %s\n' "$resolved" >&2
      exit "$EXIT_ERROR"
      ;;
  esac
}

is_initialized() {
  local project_root=$1
  [[ -d "$project_root/.assess" ]]
}

has_provider_selected() {
  local project_root=$1
  [[ -f "$project_root/.assess/integrations/provider.json" ]]
}

# require_initialized_and_provider PROJECT_ROOT COMMAND_NAME
# Emits the FR-015 blocked-response JSON and exits EXIT_BLOCKED if preconditions aren't met.
require_initialized_and_provider() {
  local project_root=$1 command=$2
  # No .assess/ exists yet, so there is nowhere safe to log to -- report and exit only.
  if ! is_initialized "$project_root"; then
    emit_json '{"result": "blocked", "reason": "not_initialized"}'
    exit "$EXIT_BLOCKED"
  fi
  if ! has_provider_selected "$project_root"; then
    log_entry "$project_root" "$command" "blocked" ""
    emit_json '{"result": "blocked", "reason": "provider_not_selected"}'
    exit "$EXIT_BLOCKED"
  fi
}

# atomic_write TARGET_PATH  (reads new content from stdin)
# Writes to a temp file in the same directory, then renames -- never leaves a partial file.
atomic_write() {
  local target=$1
  local dir
  dir=$(dirname "$target")
  mkdir -p "$dir"
  local tmp
  tmp=$(mktemp "$dir/.tmp.XXXXXX")
  cat > "$tmp"
  mv "$tmp" "$target"
}

# log_entry PROJECT_ROOT COMMAND RESULT [ARTIFACT_PATH]
log_entry() {
  local project_root=$1 command=$2 result=$3 artifact=${4:-}
  local ts
  ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  local artifact_json="null"
  if [[ -n "$artifact" ]]; then
    artifact_json="\"$(json_escape "$artifact")\""
  fi
  local line
  line=$(printf '{"timestamp":"%s","command":"%s","runtime":"bash","result":"%s","artifact_path":%s}' \
    "$ts" "$(json_escape "$command")" "$(json_escape "$result")" "$artifact_json")
  mkdir -p "$project_root/.assess/memory"
  printf '%s\n' "$line" >> "$project_root/.assess/memory/log.jsonl"
}

emit_json() {
  printf '%s\n' "$1"
}

# tsv_escape STRING -> escapes \, tab, and newline for storage in a TSV state line
tsv_escape() {
  local s=$1
  s=${s//\\/\\\\}
  s=${s//$'\t'/\\t}
  s=${s//$'\n'/\\n}
  printf '%s' "$s"
}

# tsv_unescape STRING -> reverses tsv_escape
tsv_unescape() {
  local s=$1 out="" i=0 c n len=${#1}
  while (( i < len )); do
    c="${s:i:1}"
    if [[ "$c" == "\\" && $((i + 1)) -lt "$len" ]]; then
      n="${s:i+1:1}"
      case "$n" in
        n) out+=$'\n'; i=$((i + 2)) ;;
        t) out+=$'\t'; i=$((i + 2)) ;;
        \\) out+='\'; i=$((i + 2)) ;;
        *) out+="$c"; i=$((i + 1)) ;;
      esac
    else
      out+="$c"
      i=$((i + 1))
    fi
  done
  printf '%s' "$out"
}
