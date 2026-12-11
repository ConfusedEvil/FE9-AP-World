#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"$project_root/scripts/build-receive-hook.sh"
cd "$project_root/vendor/archipelago"
AP_TEST_WORLDS=fe9 "$project_root/.venv/bin/python" -m pytest -q "$project_root/tests"
