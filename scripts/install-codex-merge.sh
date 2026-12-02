#!/usr/bin/env bash

set -euo pipefail

usage() {
  printf '%s\n' 'Usage: install-codex-merge.sh [--dry-run|--apply] [--mcp-keep|--mcp-overwrite] [--recallium-url URL] [--mem0-url URL] [--codex-home PATH] [--replace] [--backup-dir PATH] [--interactive]' >&2
  printf '%s\n' '       --project-root and --skip-project are accepted for backward compatibility but ignored; Codex hooks install at user scope.' >&2
}

fail_usage() {
  printf 'ERROR: %s\n' "$1" >&2
  usage
  exit 2
}

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root_dir="$(cd "$script_dir/.." && pwd)"
# shellcheck source=install-lib.sh
source "$script_dir/install-lib.sh"

codex_home="${CODEX_HOME:-$HOME/.codex}"
project_root=""
skip_project=0
dry_run=0
mcp_policy="ask"
recallium_url=""
mem0_url=""
replace=0
backup_dir=""
interactive=0

while (($#)); do
  case "$1" in
    --dry-run) dry_run=1 ;;
    --apply) dry_run=0 ;;
    --mcp-keep) mcp_policy="keep" ;;
    --mcp-overwrite) mcp_policy="overwrite" ;;
    --recallium-url)
      (($# >= 2)) || fail_usage '--recallium-url requires a value'
      recallium_url="$2"
      shift
      ;;
    --mem0-url)
      (($# >= 2)) || fail_usage '--mem0-url requires a value'
      mem0_url="$2"
      shift
      ;;
    --codex-home)
      (($# >= 2)) || fail_usage '--codex-home requires a path'
      codex_home="$2"
      shift
      ;;
    --project-root)
      (($# >= 2)) || fail_usage '--project-root requires a path'
      project_root="$2"
      shift
      ;;
    --skip-project) skip_project=1 ;;
    --replace) replace=1 ;;
    --interactive) interactive=1 ;;
    --backup-dir)
      (($# >= 2)) || fail_usage '--backup-dir requires a path'
      backup_dir="$2"
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      fail_usage "unrecognized option: $1"
      ;;
  esac
  shift
done

if [[ -z "$backup_dir" ]]; then
  backup_dir="$codex_home/.ai-workflow-backups"
fi

templates="$root_dir/trellis/codex"
config_toml="$codex_home/config.toml"

mcp_original_existed=0
mcp_backup_path=""
mcp_mutated=0
if [[ -e "$config_toml" || -L "$config_toml" ]]; then
  mcp_original_existed=1
fi

rollback_mcp() {
  if ((mcp_mutated == 0)); then
    return 0
  fi
  if ! install_lib_rollback_target "$mcp_original_existed" "$mcp_backup_path" "$config_toml"; then
    printf 'ERROR: could not roll back Codex MCP configuration\n' >&2
    return 1
  fi
  mcp_mutated=0
}

python_bin="$(install_lib_python)" || exit 1
mcp_backup_path_file="$(mktemp)"
trap 'rm -f "$mcp_backup_path_file"' EXIT

mcp_args=(
  "$python_bin" "$script_dir/lib/merge_host_mcp.py"
  --host codex
  --target "$config_toml"
  --fragments "$templates/mcp"
  --policy "$mcp_policy"
  --backup-dir "$backup_dir"
  --backup-name "config.toml"
  --backup-path-file "$mcp_backup_path_file"
)
[[ -n "$recallium_url" ]] && mcp_args+=(--recallium-url "$recallium_url")
[[ -n "$mem0_url" ]] && mcp_args+=(--mem0-url "$mem0_url")
if ((interactive)) && [[ -t 0 ]]; then
  mcp_args+=(--interactive)
fi
((dry_run)) && mcp_args+=(--dry-run)

if "${mcp_args[@]}"; then
  if ((dry_run == 0)); then
    if [[ -s "$mcp_backup_path_file" ]]; then
      mcp_backup_path="$(tr -d '\r\n' < "$mcp_backup_path_file")"
      mcp_mutated=1
    elif ((mcp_original_existed == 0)) && [[ -e "$config_toml" || -L "$config_toml" ]]; then
      mcp_mutated=1
    fi
  fi
else
  mcp_status=$?
  exit "$mcp_status"
fi

if [[ -n "$project_root" ]]; then
  printf 'INFO: ignoring --project-root for Codex hooks; installing user-level hooks under %s\n' "$codex_home"
elif ((skip_project)); then
  printf 'INFO: ignoring --skip-project for Codex hooks; installing user-level hooks under %s\n' "$codex_home"
fi

dest_hooks_json="$codex_home/hooks.json"
dest_hooks_dir="$codex_home/hooks"

if ((dry_run)); then
  if [[ -e "$dest_hooks_json" || -L "$dest_hooks_json" || -e "$dest_hooks_dir" || -L "$dest_hooks_dir" ]]; then
    printf 'DRY-RUN: hook backups would use %s/<name>.<UTC timestamp>.bak\n' "$backup_dir"
  fi
  "$python_bin" "$script_dir/lib/merge_host_hooks.py" --host codex --templates "$templates" --target "$dest_hooks_json" --dry-run
  exit 0
fi

hooks_json_backup=""
hooks_dir_backup=""
hooks_json_original_existed=0
hooks_dir_original_existed=0
if [[ -e "$dest_hooks_json" || -L "$dest_hooks_json" ]]; then
  hooks_json_original_existed=1
  install_lib_backup_file "$dest_hooks_json" "$backup_dir" "hooks.json" || { rollback_mcp || true; exit 1; }
  hooks_json_backup="$INSTALL_BACKUP_PATH"
fi
if [[ -e "$dest_hooks_dir" || -L "$dest_hooks_dir" ]]; then
  hooks_dir_original_existed=1
  install_lib_backup_file "$dest_hooks_dir" "$backup_dir" "hooks" || { rollback_mcp || true; exit 1; }
  hooks_dir_backup="$INSTALL_BACKUP_PATH"
fi

rollback_hooks() {
  install_lib_rollback_target "$hooks_json_original_existed" "$hooks_json_backup" "$dest_hooks_json" || true
  install_lib_rollback_target "$hooks_dir_original_existed" "$hooks_dir_backup" "$dest_hooks_dir" || true
  rollback_mcp || true
}

if ! "$python_bin" "$script_dir/lib/merge_host_hooks.py" --host codex --templates "$templates" --target "$dest_hooks_json"; then
  rollback_hooks
  exit 1
fi
