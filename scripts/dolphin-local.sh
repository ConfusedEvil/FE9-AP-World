#!/usr/bin/env bash
set -euo pipefail

FE9_AP_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLATPAK_DATA="$FE9_AP_ROOT/tools/xdg-data/flatpak"
APP_ROOT="$FLATPAK_DATA/app/org.DolphinEmu.dolphin-emu/current/active/files"
RUNTIME_ROOT="$FLATPAK_DATA/runtime/org.kde.Platform/x86_64/6.10/active/files"
GL_ROOT="$FLATPAK_DATA/runtime/org.freedesktop.Platform.GL.default/x86_64/25.08/active/files"
RUNTIME_LOADER="$RUNTIME_ROOT/lib64/ld-linux-x86-64.so.2"
LOCAL_DOLPHIN="$FE9_AP_ROOT/tools/dolphin-emu-local"

export XDG_CONFIG_HOME="$FE9_AP_ROOT/tools/xdg-config"
export XDG_CACHE_HOME="$FE9_AP_ROOT/tools/xdg-cache"
export QT_PLUGIN_PATH="$RUNTIME_ROOT/plugins:$APP_ROOT/plugins"
export LIBGL_DRIVERS_PATH="$GL_ROOT/lib/dri"
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
    export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"
fi

exec "$RUNTIME_LOADER" \
    --library-path "$GL_ROOT/lib:$APP_ROOT/lib:$APP_ROOT/lib/x86_64-linux-gnu:$RUNTIME_ROOT/lib/x86_64-linux-gnu/pulseaudio:$RUNTIME_ROOT/lib/x86_64-linux-gnu:$RUNTIME_ROOT/lib64:$RUNTIME_ROOT/lib" \
    "$LOCAL_DOLPHIN" "$@"
