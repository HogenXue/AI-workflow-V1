#!/usr/bin/env bash
# Shared helpers for interactive / merge installers.
# shellcheck shell=bash

install_lib_python() {
  local require_module="${1:-}"
  if [[ -n "${AI_WORKFLOW_PYTHON:-}" ]]; then
    printf '%s\n' "$AI_WORKFLOW_PYTHON"
    return 0
  fi
  if [[ "$(type -t python3 2>/dev/null || true)" == "function" ]]; then
    printf '%s\n' "python3"
    return 0
  fi
  local lib_root path_py3 path_py cand
  lib_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  local -a candidates=()
  path_py3="$(command -v python3 2>/dev/null || true)"
  path_py="$(command -v python 2>/dev/null || true)"
  [[ -n "$path_py3" ]] && candidates+=("$path_py3")
  if [[ -n "$require_module" ]]; then
    [[ -n "${VIRTUAL_ENV:-}" && -x "$VIRTUAL_ENV/bin/python3" ]] && candidates+=("$VIRTUAL_ENV/bin/python3")
    [[ -n "${VIRTUAL_ENV:-}" && -x "$VIRTUAL_ENV/Scripts/python.exe" ]] && candidates+=("$VIRTUAL_ENV/Scripts/python.exe")
    [[ -x "$lib_root/.venv/bin/python3" ]] && candidates+=("$lib_root/.venv/bin/python3")
    [[ -x "$lib_root/.venv/bin/python" ]] && candidates+=("$lib_root/.venv/bin/python")
    [[ -x "$lib_root/.venv/Scripts/python.exe" ]] && candidates+=("$lib_root/.venv/Scripts/python.exe")
    [[ -x "$PWD/.venv/bin/python3" ]] && candidates+=("$PWD/.venv/bin/python3")
    [[ -x "$PWD/.venv/bin/python" ]] && candidates+=("$PWD/.venv/bin/python")
    [[ -x "$PWD/.venv/Scripts/python.exe" ]] && candidates+=("$PWD/.venv/Scripts/python.exe")
    [[ -n "$path_py" ]] && candidates+=("$path_py")
    for cand in "${candidates[@]}"; do
      if "$cand" -c "import $require_module" >/dev/null 2>&1; then
        printf '%s\n' "$cand"
        return 0
      fi
    done
  else
    [[ -n "$path_py" ]] && candidates+=("$path_py")
    [[ -x "$lib_root/.venv/bin/python3" ]] && candidates+=("$lib_root/.venv/bin/python3")
    [[ -x "$lib_root/.venv/bin/python" ]] && candidates+=("$lib_root/.venv/bin/python")
    [[ -x "$lib_root/.venv/Scripts/python.exe" ]] && candidates+=("$lib_root/.venv/Scripts/python.exe")
  fi
  if ((${#candidates[@]})); then
    printf '%s\n' "${candidates[0]}"
    return 0
  fi
  printf 'ERROR: Python 3.10+ is required\n' >&2
  return 1
}

install_lib_python_text() {
  # Native Windows Python emits CRLF; Bash only removes LF in $(...).
  # Normalize line endings at text boundaries without masking Python failures.
  local py output
  py="$(install_lib_python yaml)" || return $?
  output="$("$py" "$@")" || return $?
  printf '%s\n' "$output" | sed $'s/\r$//'
}

install_lib_shell_path() {
  # Compare Windows argv/override paths with Git Bash's POSIX-form HOME.
  # Format conversion preserves the caller's logical path and symlink identity.
  if command -v cygpath >/dev/null 2>&1; then
    cygpath -u -- "$1"
  else
    printf '%s\n' "$1"
  fi
}

install_lib_prompt_yn() {
  # usage: install_lib_prompt_yn "question" default_y_or_n
  local question="$1"
  local default="${2:-n}"
  local reply
  if [[ ! -t 0 ]]; then
    [[ "$default" == [Yy] ]]
    return
  fi
  if [[ "$default" == [Yy] ]]; then
    printf '%s [Y/n]: ' "$question" >&2
  else
    printf '%s [y/N]: ' "$question" >&2
  fi
  read -r reply || reply=""
  if [[ -z "$reply" ]]; then
    reply="$default"
  fi
  [[ "$reply" == [Yy]* ]]
}

install_lib_candidate_git_root() {
  git -C "${1:-$PWD}" rev-parse --show-toplevel 2>/dev/null || true
}

# Sets INSTALL_PROJECT_ROOT to absolute path, or empty if skipped.
# Never silently applies git toplevel — PRD requires an explicit choice.
# Order: --project-root → --skip-project → TTY menu (git root as candidate) → skip.
install_lib_resolve_project_root() {
  local provided="${1:-}"
  local skip_flag="${2:-0}"
  local interactive="${3:-0}"

  INSTALL_PROJECT_ROOT=""

  if ((skip_flag)); then
    printf '%s\n' 'SKIP: skipping project-scoped steps (--skip-project)'
    return 0
  fi

  if [[ -n "$provided" ]]; then
    if [[ ! -d "$provided" ]]; then
      printf 'ERROR: --project-root is not a directory: %s\n' "$provided" >&2
      return 1
    fi
    INSTALL_PROJECT_ROOT="$(cd "$provided" && pwd)"
    return 0
  fi

  local git_root=""
  git_root="$(install_lib_candidate_git_root "$PWD")"

  if ((interactive)) && [[ -t 0 ]]; then
    printf '%s\n' 'Project-scoped hooks/rules require an explicit project root.' >&2
    printf '%s\n' 'Git toplevel is a candidate only — it is never applied automatically.' >&2
    local choice=""
    if [[ -n "$git_root" ]]; then
      printf '%s\n' "  1) $git_root  (detected git root)" >&2
      printf '%s\n' '  2) Enter a custom path' >&2
      printf '%s\n' '  3) Skip project-scoped steps' >&2
      printf 'Choice [1-3]: ' >&2
      read -r choice || choice=""
      case "$choice" in
        1)
          INSTALL_PROJECT_ROOT="$git_root"
          printf 'PROJECT-ROOT: %s (user-selected git root)\n' "$INSTALL_PROJECT_ROOT"
          return 0
          ;;
        2)
          printf 'Project path: ' >&2
          local typed
          read -r typed || typed=""
          if [[ -z "$typed" ]]; then
            printf '%s\n' 'SKIP: skipping project-scoped steps (empty path)'
            return 0
          fi
          if [[ ! -d "$typed" ]]; then
            printf 'ERROR: invalid project path\n' >&2
            return 1
          fi
          INSTALL_PROJECT_ROOT="$(cd "$typed" && pwd)"
          return 0
          ;;
        3|"")
          printf '%s\n' 'SKIP: skipping project-scoped steps (user declined)'
          return 0
          ;;
        *)
          printf 'ERROR: invalid project-root choice\n' >&2
          return 1
          ;;
      esac
    fi

    printf '%s\n' '  1) Enter a custom path' >&2
    printf '%s\n' '  2) Skip project-scoped steps' >&2
    printf 'Choice [1-2]: ' >&2
    read -r choice || choice=""
    case "$choice" in
      1)
        printf 'Project path: ' >&2
        local typed
        read -r typed || typed=""
        if [[ -z "$typed" ]]; then
          printf '%s\n' 'SKIP: skipping project-scoped steps (empty path)'
          return 0
        fi
        if [[ ! -d "$typed" ]]; then
          printf 'ERROR: invalid project path\n' >&2
          return 1
        fi
        INSTALL_PROJECT_ROOT="$(cd "$typed" && pwd)"
        return 0
        ;;
      2|"")
        printf '%s\n' 'SKIP: skipping project-scoped steps (user declined)'
        return 0
        ;;
      *)
        printf 'ERROR: invalid project-root choice\n' >&2
        return 1
        ;;
    esac
  fi

  printf '%s\n' 'SKIP: skipping project-scoped steps (no --project-root; pass --project-root PATH to install hooks/rules)'
  return 0
}

install_lib_skill_lock_path() {
  local helper_dir
  helper_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || return 1
  install_lib_python_text "$helper_dir/lib/adopt_skill_lock.py" --resolve-for "$1" --cwd "$(pwd -L)"
}

install_lib_backup_file() {
  local source="$1"
  local backup_dir="$2"
  local name="${3:-$(basename "$source")}"
  INSTALL_BACKUP_PATH=""
  if [[ ! -e "$source" && ! -L "$source" ]]; then
    return 0
  fi
  if install_lib_path_is_within "$backup_dir" "$source"; then
    printf 'ERROR: backup directory must not be inside the target being backed up: %s\n' "$backup_dir" >&2
    return 1
  fi
  local stamp
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  if ! mkdir -p "$backup_dir"; then
    printf 'ERROR: could not create backup directory: %s\n' "$backup_dir" >&2
    return 1
  fi

  local candidate="$backup_dir/$name.$stamp.bak"
  local lock=""
  local sequence=1
  while true; do
    lock="$candidate.lock"
    if [[ -e "$candidate" || -L "$candidate" || -e "$lock" || -L "$lock" ]]; then
      candidate="$backup_dir/$name.$stamp-$sequence.bak"
      sequence=$((sequence + 1))
      continue
    fi
    # Shell noclobber uses exclusive file creation. Some mkdir implementations
    # report success when another contender creates the directory mid-call.
    if ! (umask 077; set -o noclobber; : > "$lock") 2>/dev/null; then
      if [[ ! -e "$candidate" && ! -L "$candidate" && ! -e "$lock" && ! -L "$lock" ]]; then
        printf 'ERROR: could not reserve backup path under: %s\n' "$backup_dir" >&2
        return 1
      fi
      candidate="$backup_dir/$name.$stamp-$sequence.bak"
      sequence=$((sequence + 1))
      continue
    fi
    if [[ ! -e "$candidate" && ! -L "$candidate" ]]; then
      break
    fi
    rm -f "$lock" || true
    candidate="$backup_dir/$name.$stamp-$sequence.bak"
    sequence=$((sequence + 1))
  done

  local staging_dir
  if ! staging_dir="$(mktemp -d "$backup_dir/.backup-stage.XXXXXX")"; then
    rm -f "$lock" || true
    printf 'ERROR: could not create backup staging directory under: %s\n' "$backup_dir" >&2
    return 1
  fi
  local staging="$staging_dir/payload"
  if ! cp -pR "$source" "$staging"; then
    rm -rf "$staging_dir" || true
    rm -f "$lock" || true
    printf 'ERROR: could not back up existing target: %s\n' "$source" >&2
    return 1
  fi
  if ! mv "$staging" "$candidate"; then
    rm -rf "$staging_dir" || true
    rm -f "$lock" || true
    printf 'ERROR: could not finalize backup for: %s\n' "$source" >&2
    return 1
  fi
  rmdir "$staging_dir" 2>/dev/null || rm -rf "$staging_dir" || true
  rm -f "$lock" || true
  INSTALL_BACKUP_PATH="$candidate"
  printf 'BACKUP: %s\n' "$candidate"
}

install_lib_restore_backup() {
  local backup="$1"
  local destination="$2"
  if [[ -z "$backup" || (! -e "$backup" && ! -L "$backup") ]]; then
    printf 'ERROR: backup is unavailable for restore: %s\n' "$backup" >&2
    return 1
  fi
  if [[ -f "$backup" && ! -L "$backup" && -f "$destination" && ! -L "$destination" ]]; then
    if ! cp -p "$backup" "$destination"; then
      printf 'ERROR: could not restore %s from %s\n' "$destination" "$backup" >&2
      return 1
    fi
    return 0
  fi
  if ! rm -rf "$destination"; then
    printf 'ERROR: could not clear failed target before restore: %s\n' "$destination" >&2
    return 1
  fi
  if ! cp -pR "$backup" "$destination"; then
    printf 'ERROR: could not restore %s from %s\n' "$destination" "$backup" >&2
    return 1
  fi
}

install_lib_rollback_target() {
  local original_existed="$1"
  local backup="$2"
  local destination="$3"
  if [[ "$original_existed" == "1" ]]; then
    install_lib_restore_backup "$backup" "$destination"
  else
    if ! rm -rf "$destination"; then
      printf 'ERROR: could not remove newly created target during rollback: %s\n' "$destination" >&2
      return 1
    fi
  fi
}

install_lib_paths_overlap() {
  local source="$1"
  local target="$2"
  local source_real target_real
  source_real="$(install_lib_normalize_path "$source")" || return 1
  target_real="$(install_lib_normalize_path "$target")" || return 1
  if [[ "$source_real" == "/" || "$target_real" == "/" \
    || "$source_real" == "$target_real" \
    || "$source_real" == "$target_real/"* \
    || "$target_real" == "$source_real/"* ]]; then
    return 0
  fi
  return 1
}

install_lib_path_is_within() {
  local candidate="$1"
  local parent="$2"
  local candidate_real parent_real
  candidate_real="$(install_lib_normalize_path "$candidate")" || return 1
  parent_real="$(install_lib_normalize_path "$parent")" || return 1
  [[ "$candidate_real" == "$parent_real" || "$candidate_real" == "$parent_real/"* ]]
}

install_lib_normalize_path() {
  local input_path="$1"
  if [[ "$input_path" != /* ]]; then
    input_path="$PWD/$input_path"
  fi

  local probe="$input_path"
  local parent component normalized
  local -a suffix=()
  while [[ ! -d "$probe" ]]; do
    parent="$(dirname "$probe")"
    if [[ "$parent" == "$probe" ]]; then
      return 1
    fi
    component="$(basename "$probe")"
    if ((${#suffix[@]})); then
      suffix=("$component" "${suffix[@]}")
    else
      suffix=("$component")
    fi
    probe="$parent"
  done

  normalized="$(cd "$probe" && pwd -P)" || return 1
  if ((${#suffix[@]})); then
    for component in "${suffix[@]}"; do
      case "$component" in
        .|'') ;;
        ..) normalized="$(dirname "$normalized")" ;;
        *) normalized="$normalized/$component" ;;
      esac
    done
  fi
  printf '%s\n' "$normalized"
}
