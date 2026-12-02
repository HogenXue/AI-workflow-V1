#!/usr/bin/env bash
# Shared user-level JSON MCP driver for Claude, MiniMax Code, WorkBuddy and Antigravity.
set -euo pipefail

host="${1:-}"
shift || exit 2
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root_dir="$(cd "$script_dir/.." && pwd)"
# shellcheck source=install-lib.sh
source "$script_dir/install-lib.sh"

case "$host" in
  claude) host_home="$HOME/.claude" ;;
  minimax) host_home="${MINIMAX_DATA_DIR:-${MAVIS_DATA_DIR:-$HOME/.minimax}}" ;;
  workbuddy) host_home="${CODEBUDDY_CONFIG_DIR:-$HOME/.codebuddy}" ;;
  antigravity) host_home="${ANTIGRAVITY_HOME:-$HOME/.gemini/config}" ;;
  *) printf 'ERROR: unsupported JSON MCP host: %s\n' "$host" >&2; exit 2 ;;
esac

usage() {
  if [[ "$host" == claude ]]; then
    printf '%s\n' 'Usage: install-claude-merge.sh [--dry-run|--apply] [--mcp-keep|--mcp-overwrite] [--recallium-url URL] [--mem0-url URL] [--mcp-file PATH] [--replace] [--backup-dir PATH] [--interactive]' >&2
    printf '%s\n' '       --project-root and --skip-project are accepted for wizard compatibility but ignored; Claude merge is user-level MCP only.' >&2
  else
    printf 'Usage: install-%s-merge.sh [--dry-run|--apply] [--%s-home PATH] [--mcp-file PATH] [--mcp-keep|--mcp-overwrite] [--recallium-url URL] [--mem0-url URL] [--backup-dir PATH] [--interactive]\n' "$host" "$host" >&2
  fi
}
fail_usage() { printf 'ERROR: %s\n' "$1" >&2; usage; exit 2; }

mcp_file=""
backup_dir=""
dry_run=0
mode_selected=""
policy="ask"
recallium_url=""
mem0_url=""
interactive=0
while (($#)); do
  case "$1" in
    --dry-run|--apply)
      mode="${1#--}"
      [[ -z "$mode_selected" || "$mode_selected" == "$mode" ]] || fail_usage '--dry-run and --apply cannot be used together'
      mode_selected="$mode"
      if [[ "$mode" == dry-run ]]; then dry_run=1; else dry_run=0; fi
      ;;
    --mcp-keep) policy="keep" ;;
    --mcp-overwrite) policy="overwrite" ;;
    --interactive) interactive=1 ;;
    --replace) : ;;
    --skip-project)
      if [[ "$host" == claude ]]; then
        printf '%s\n' 'SKIP: --skip-project ignored (Claude merge is user-level MCP only)'
      fi
      ;;
    --minimax-home|--workbuddy-home|--antigravity-home|--mcp-file|--backup-dir|--recallium-url|--mem0-url|--project-root)
      option="$1"
      (($# >= 2)) && [[ -n "$2" && "$2" != --* ]] || fail_usage "$option requires a value"
      case "$option" in
        "--$host-home")
          if [[ "$host" == claude ]]; then
            fail_usage "unrecognized option: $option"
          fi
          host_home="$2"
          ;;
        --mcp-file) mcp_file="$2" ;;
        --backup-dir) backup_dir="$2" ;;
        --recallium-url) recallium_url="$2" ;;
        --mem0-url) mem0_url="$2" ;;
        --project-root)
          if [[ "$host" == claude ]]; then
            printf '%s\n' 'SKIP: Claude merge has no project-scoped steps (project .claude/ is Trellis-managed)'
          else
            printf 'SKIP: %s merge has no project-scoped steps\n' "$host"
          fi
          ;;
        *) fail_usage "unrecognized option: $option" ;;
      esac
      shift
      ;;
    --help|-h) usage; exit 0 ;;
    *) fail_usage "unrecognized option: $1" ;;
  esac
  shift
done

if [[ -z "$mcp_file" ]]; then
  if [[ "$host" == claude ]]; then
    mcp_file="${CLAUDE_MCP_FILE:-$HOME/.claude.json}"
  elif [[ "$host" == minimax ]]; then
    mcp_file="$host_home/mcp.json"
    if [[ ! -e "$mcp_file" && ! -L "$mcp_file" && (-e "$host_home/mcp/mcp.json" || -L "$host_home/mcp/mcp.json") ]]; then
      mcp_file="$host_home/mcp/mcp.json"
    fi
  elif [[ "$host" == antigravity ]]; then
    mcp_file="$host_home/mcp_config.json"
  else
    mcp_file="$host_home/.mcp.json"
    if [[ ! -e "$mcp_file" && ! -L "$mcp_file" ]]; then
      if [[ -e "$host_home/mcp.json" || -L "$host_home/mcp.json" ]]; then
        mcp_file="$host_home/mcp.json"
      elif [[ "$host_home" == "$HOME/.codebuddy" && (-e "$HOME/.codebuddy.json" || -L "$HOME/.codebuddy.json") ]]; then
        mcp_file="$HOME/.codebuddy.json"
      fi
    fi
  fi
fi

fragment_file="$root_dir/trellis/$host/mcp/servers.json"
if [[ "$host" != claude ]]; then
  if [[ -L "$mcp_file" || (-e "$mcp_file" && ! -f "$mcp_file") ]]; then
    printf 'ERROR: MCP target is not a regular file: %s\n' "$mcp_file" >&2
    exit 1
  fi
fi
if [[ -e "$mcp_file" && "$mcp_file" -ef "$fragment_file" ]]; then
  if [[ "$host" == claude ]]; then
    printf 'ERROR: Claude MCP target must not be the package MCP fragment: %s\n' "$mcp_file" >&2
  else
    printf 'ERROR: MCP target must not be the package MCP fragment: %s\n' "$mcp_file" >&2
  fi
  exit 1
fi

[[ -n "$backup_dir" ]] || backup_dir="$host_home/.ai-workflow-backups"
backup_name="$(basename "$mcp_file")"
if [[ "$host" == claude ]]; then
  backup_name="claude.json"
fi

python_bin="$(install_lib_python)" || exit 1
merge_args=(
  --host "$host"
  --target "$mcp_file"
  --fragments "$fragment_file"
  --policy "$policy"
  --backup-dir "$backup_dir"
  --backup-name "$backup_name"
)
[[ -n "$recallium_url" ]] && merge_args+=(--recallium-url "$recallium_url")
[[ -n "$mem0_url" ]] && merge_args+=(--mem0-url "$mem0_url")
if ((interactive)) && [[ -t 0 ]]; then merge_args+=(--interactive); fi
((dry_run)) && merge_args+=(--dry-run)
"$python_bin" "$script_dir/lib/merge_host_mcp.py" "${merge_args[@]}"
