#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
output_dir="$project_root/dist"
mkdir -p "$output_dir"
"$project_root/scripts/build-receive-hook.sh"
"$project_root/.venv/bin/python" "$project_root/scripts/build-apworld.py"
install -m 0644 "$project_root/vendor/archipelago/build/apworlds/fe9.apworld" \
  "$output_dir/fe9.apworld"
"$project_root/.venv/bin/python" "$project_root/scripts/canonicalize-apworld.py" \
  "$output_dir/fe9.apworld"
echo "$output_dir/fe9.apworld"
