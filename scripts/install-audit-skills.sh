#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=install-lib.sh
source "$script_dir/install-lib.sh"
python_bin="$(install_lib_python yaml)" || exit 2
exec "$python_bin" "$script_dir/lib/skill_catalog.py" audit "$@"
