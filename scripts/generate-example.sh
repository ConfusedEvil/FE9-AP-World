#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$project_root/output"
mkdir -p "$project_root/work/empty-players"
exec "$project_root/.venv/bin/python" "$project_root/scripts/generate-fe9.py" \
  --weights_file_path "$project_root/examples/Ike.yaml" \
  --player_files_path "$project_root/work/empty-players" \
  --multi 1 \
  --outputpath "$project_root/output" \
  "$@"
