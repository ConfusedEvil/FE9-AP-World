#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_executable="${FE9_AP_PYTHON:-$project_root/.venv/bin/python}"

if [[ ! -x "$python_executable" ]]; then
    python_executable="$(command -v python3 || true)"
fi
if [[ -z "$python_executable" ]]; then
    echo "Python 3 was not found. Install Archipelago's Python requirements first." >&2
    exit 1
fi

exec "$python_executable" "$project_root/scripts/patch-rom.py" "$@"
