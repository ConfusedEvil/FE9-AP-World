#!/usr/bin/env bash
set -euo pipefail

FE9_AP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

exec "$FE9_AP_ROOT/scripts/ghidra-headless.sh" \
    "$FE9_AP_ROOT/work/ghidra" FE9 \
    -import "$FE9_AP_ROOT/work/vanilla/P-GFEE/sys/main.dol" \
    -loader-autoloadMaps false \
    -overwrite "$@"

