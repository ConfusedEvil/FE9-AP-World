#!/usr/bin/env bash

FE9_AP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export FE9_AP_ROOT
export FE9_GHIDRA_HOME="$FE9_AP_ROOT/tools/ghidra/ghidra_12.1.3_PUBLIC"
export VIRTUAL_ENV="$FE9_AP_ROOT/.venv"
export JAVA_HOME="$FE9_AP_ROOT/tools/jdk17"
export XDG_DATA_HOME="$FE9_AP_ROOT/tools/xdg-data"
export XDG_CONFIG_HOME="$FE9_AP_ROOT/tools/xdg-config"
export XDG_CACHE_HOME="$FE9_AP_ROOT/tools/xdg-cache"
export LD_LIBRARY_PATH="$FE9_AP_ROOT/tools/wit-root/usr/lib/x86_64-linux-gnu:$FE9_AP_ROOT/tools/powerpc-root/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PATH="$VIRTUAL_ENV/bin:$JAVA_HOME/bin:$FE9_AP_ROOT/tools/wit-root/usr/bin:$FE9_AP_ROOT/tools/powerpc-root/usr/bin:$PATH"

unset PYTHONHOME

