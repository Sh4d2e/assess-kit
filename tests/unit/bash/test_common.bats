#!/usr/bin/env bats

setup() {
  REPO_ROOT="$(cd "$(dirname "$BATS_TEST_FILENAME")/../../.." && pwd)"
  source "$REPO_ROOT/scripts/bash/common.sh"
  TMP_PROJECT="$(mktemp -d)"
  mkdir -p "$TMP_PROJECT/.assess/integrations"
}

teardown() {
  rm -rf "$TMP_PROJECT"
}

@test "resolve_root returns absolute path for existing directory" {
  result="$(resolve_root "$TMP_PROJECT")"
  [ "$result" = "$TMP_PROJECT" ]
}

@test "resolve_root exits EXIT_ERROR for missing directory" {
  run resolve_root "$TMP_PROJECT/does-not-exist"
  [ "$status" -eq "$EXIT_ERROR" ]
}

@test "is_initialized true when .assess exists" {
  is_initialized "$TMP_PROJECT"
}

@test "is_initialized false when .assess missing" {
  local other
  other="$(mktemp -d)"
  ! is_initialized "$other"
  rm -rf "$other"
}

@test "has_provider_selected false until provider.json written" {
  ! has_provider_selected "$TMP_PROJECT"
  echo '{"provider_id":"claude-code"}' > "$TMP_PROJECT/.assess/integrations/provider.json"
  has_provider_selected "$TMP_PROJECT"
}

@test "assert_within_project allows .assess paths" {
  assert_within_project "$TMP_PROJECT" "$TMP_PROJECT/.assess/memory/log.jsonl"
}

@test "assert_within_project rejects paths outside .assess/.claude" {
  run assert_within_project "$TMP_PROJECT" "$TMP_PROJECT/outside.txt"
  [ "$status" -eq "$EXIT_ERROR" ]
}

@test "atomic_write leaves no partial file on success" {
  echo "hello" | atomic_write "$TMP_PROJECT/.assess/memory/foo.txt"
  [ "$(cat "$TMP_PROJECT/.assess/memory/foo.txt")" = "hello" ]
  # no leftover temp files
  [ -z "$(find "$TMP_PROJECT/.assess/memory" -name '.tmp.*')" ]
}

@test "atomic_write overwrites existing file atomically (old content never partially visible)" {
  echo "v1" | atomic_write "$TMP_PROJECT/.assess/memory/foo.txt"
  echo "v2" | atomic_write "$TMP_PROJECT/.assess/memory/foo.txt"
  [ "$(cat "$TMP_PROJECT/.assess/memory/foo.txt")" = "v2" ]
}

@test "log_entry appends one JSON line" {
  log_entry "$TMP_PROJECT" "assess-test" "success" "some/path.md"
  [ "$(wc -l < "$TMP_PROJECT/.assess/memory/log.jsonl")" -eq 1 ]
  grep -q '"command":"assess-test"' "$TMP_PROJECT/.assess/memory/log.jsonl"
  grep -q '"runtime":"bash"' "$TMP_PROJECT/.assess/memory/log.jsonl"
}

@test "json_escape escapes quotes and backslashes" {
  result="$(json_escape 'He said "hi" \ ok')"
  [ "$result" = 'He said \"hi\" \\ ok' ]
}
