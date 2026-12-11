#!/usr/bin/env bash
set -euo pipefail

FE9_AP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GHIDRA_HOME="$FE9_AP_ROOT/tools/ghidra/ghidra_12.1.3_PUBLIC"

export JAVA_HOME="$FE9_AP_ROOT/tools/jdk21"
export PATH="$JAVA_HOME/bin:$PATH"
export XDG_CONFIG_HOME="$FE9_AP_ROOT/tools/xdg-config"
export XDG_CACHE_HOME="$FE9_AP_ROOT/tools/xdg-cache"

exec "$GHIDRA_HOME/support/analyzeHeadless" "$@"

