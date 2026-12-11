#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
xkb_dir=/tmp/xkb
xkb_link="$xkb_dir/xkbcomp"
xkb_target="$project_root/tools/xvfb-root/usr/bin/xkbcomp"

mkdir -p "$xkb_dir"
if [[ -e "$xkb_link" && "$(readlink -f "$xkb_link")" != "$xkb_target" ]]; then
    echo "$xkb_link already exists and does not point at this project's xkbcomp" >&2
    exit 1
fi
ln -sfn "$xkb_target" "$xkb_link"

export LD_LIBRARY_PATH="$project_root/tools/xvfb-root/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
# Xvfb-local is the extracted distro binary with its compiled-in /usr/bin
# helper directory redirected to /tmp/xkb; the workspace cannot install the
# matching xkbcomp system-wide.
exec "$project_root/tools/xvfb-root/usr/bin/Xvfb-local" "${1:-:99}" \
    -screen 0 1280x720x24 -nolisten tcp -noreset
