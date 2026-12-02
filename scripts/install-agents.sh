#!/usr/bin/env bash

set -euo pipefail

usage() {
  printf '%s\n' 'Usage: install-agents.sh [--dry-run|--apply] [--agents-home PATH] [--document-name NAME | --antigravity-rule] [--no-hooks-feature] [--backup-dir PATH]' >&2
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
source_file="$root_dir/agents/AGENTS.global.md"
agents_home=""
document_name=""
antigravity_rule=0
no_hooks_feature=0
backup_dir=""
mode="dry-run"
mode_selected=""
agents_backup_path=""

while (($#)); do
  case "$1" in
    --dry-run|--apply)
      requested_mode="${1#--}"
      if [[ -n "$mode_selected" && "$mode_selected" != "$requested_mode" ]]; then
        fail_usage '--dry-run and --apply cannot be used together'
      fi
      mode="$requested_mode"
      mode_selected="$requested_mode"
      ;;
    --agents-home|--codex-home|--backup-dir)
      option="$1"
      if (($# < 2)) || [[ -z "$2" || "$2" == --* ]]; then
        fail_usage "$option requires a path"
      fi
      if [[ "$option" == '--agents-home' || "$option" == '--codex-home' ]]; then
        agents_home="$2"
      else
        backup_dir="$2"
      fi
      shift
      ;;
    --document-name)
      if (($# < 2)) || [[ -z "$2" || "$2" == --* ]]; then
        fail_usage '--document-name requires a name'
      fi
      document_name="$2"
      shift
      ;;
    --antigravity-rule) antigravity_rule=1 ;;
    --no-hooks-feature) no_hooks_feature=1 ;;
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

if [[ ! -f "$source_file" ]]; then
  printf 'ERROR: template not found: %s\n' "$source_file" >&2
  exit 1
fi

if ((antigravity_rule)); then
  [[ -z "$document_name" ]] || fail_usage '--antigravity-rule and --document-name cannot be used together'
  agents_home="${agents_home:-${ANTIGRAVITY_HOME:-$HOME/.gemini/config}}"
  document_dir="$agents_home/rules"
  document_name="ai-workflow-global.md"
  no_hooks_feature=1
else
  agents_home="${agents_home:-${CODEX_HOME:-$HOME/.codex}}"
  document_dir="$agents_home"
  document_name="${document_name:-AGENTS.md}"
fi

# Reject path separators so document stays under agents-home.
if [[ "$document_name" == *"/"* || "$document_name" == *"\\"* ]]; then
  printf 'ERROR: --document-name must be a bare filename, got: %s\n' "$document_name" >&2
  exit 2
fi

target_file="$document_dir/$document_name"
if ((antigravity_rule)) && [[ -d "$target_file" ]]; then
  printf 'ERROR: rule target is a directory: %s\n' "$target_file" >&2
  exit 1
fi
if [[ -z "$backup_dir" ]]; then
  backup_dir="$agents_home/.ai-workflow-backups"
fi

if ((no_hooks_feature == 0)) && [[ "$document_name" == AGENTS.md && -s "$agents_home/AGENTS.override.md" ]]; then
  printf 'NOTE: %s is the effective global instruction file; installed AGENTS.md remains shadowed\n' "$agents_home/AGENTS.override.md"
fi

python_bin="$(install_lib_python)" || exit 1
render_args=("$script_dir/lib/render_agents_doc.py" --source "$source_file" --target "$target_file")
((antigravity_rule)) && render_args+=(--antigravity-rule)

if [[ "$mode" == 'dry-run' ]]; then
  render_status=0
  "$python_bin" "${render_args[@]}" --dry-run || render_status=$?
  if ((render_status == 10)); then
    printf 'DRY-RUN: %s already up to date\n' "$target_file"
  elif ((render_status != 0)); then
    exit "$render_status"
  else
    if ((antigravity_rule)); then
      printf 'DRY-RUN: would render Antigravity rule from %s -> %s\n' "$source_file" "$target_file"
    else
      printf 'DRY-RUN: would copy %s -> %s\n' "$source_file" "$target_file"
    fi
    if [[ -e "$target_file" || -L "$target_file" ]]; then
      printf 'DRY-RUN: would back up %s as %s/%s.<UTC timestamp>.bak\n' "$target_file" "$backup_dir" "$document_name"
    fi
  fi
  if ((antigravity_rule)); then
    exit 0
  elif ((no_hooks_feature == 0)); then
    printf '%s\n' 'DRY-RUN: preserving config.toml and native hook settings'
  else
    printf '%s\n' 'DRY-RUN: skipping config.toml hooks feature (--no-hooks-feature)'
  fi
  exit 0
fi

staged_file="$(mktemp)"
render_status=0
"$python_bin" "${render_args[@]}" --output "$staged_file" || render_status=$?
if ((render_status == 10)); then
  rm -f "$staged_file"
  printf 'UNCHANGED: %s\n' "$target_file"
  if ((no_hooks_feature == 0)); then
    printf '%s\n' 'UNCHANGED: config.toml and native hook settings preserved; use Codex /hooks to review hook trust'
  fi
  exit 0
elif ((render_status != 0)); then
  rm -f "$staged_file"
  exit "$render_status"
fi

mkdir -p "$document_dir" || { rm -f "$staged_file"; printf 'ERROR: could not create instruction directory: %s\n' "$document_dir" >&2; exit 1; }

agents_backup_available=0
if [[ -e "$target_file" || -L "$target_file" ]]; then
  install_lib_backup_file "$target_file" "$backup_dir" "$document_name" || { rm -f "$staged_file"; exit 1; }
  agents_backup_path="$INSTALL_BACKUP_PATH"
  agents_backup_available=1
  if [[ -L "$target_file" ]]; then
    rm -f "$target_file" || { rm -f "$staged_file"; printf 'ERROR: could not replace existing %s\n' "$document_name" >&2; exit 1; }
  fi
fi

write_status=0
cp "$staged_file" "$target_file" || write_status=$?
rm -f "$staged_file"
if ((write_status)); then
  if ((agents_backup_available)); then
    install_lib_restore_backup "$agents_backup_path" "$target_file" || true
  else
    rm -f "$target_file" || true
  fi
  printf 'ERROR: could not install agents document template\n' >&2
  exit 1
fi
printf 'INSTALLED: %s\n' "$target_file"
if ((no_hooks_feature == 0)); then
  printf '%s\n' 'UNCHANGED: config.toml and native hook settings preserved; use Codex /hooks to review hook trust'
fi
