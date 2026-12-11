#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
classes_dir="$(mktemp -d)"
trap 'rm -rf -- "$classes_dir"' EXIT

yune_root="$project_root/vendor/yune"
if [[ ! -d "$yune_root/Universal FE Randomizer/src" ]]; then
    echo "Yune source is missing; run scripts/bootstrap-dev.sh first." >&2
    exit 1
fi

# These publicly versioned files are the complete FE9 AP modifications made
# on top of the exact upstream Yune revision recorded by bootstrap-dev.sh.
cp -a "$project_root/third_party/yune/overrides/." "$yune_root/"

if [[ -x "$project_root/tools/jdk17/bin/javac" ]]; then
    javac="$project_root/tools/jdk17/bin/javac"
    jar="$project_root/tools/jdk17/bin/jar"
else
    javac="$(command -v javac || true)"
    jar="$(command -v jar || true)"
fi
if [[ -z "$javac" || -z "$jar" ]]; then
    echo "JDK 17 or newer is required (javac and jar must be on PATH)." >&2
    exit 1
fi

find "$yune_root/Universal FE Randomizer/src" -name '*.java' -print0 |
    xargs -0 "$javac" \
        -encoding UTF-8 \
        -cp "$yune_root/org.eclipse.swt/swt.jar:$yune_root/gson-2.8.5.jar" \
        -d "$classes_dir"

"$javac" \
    -encoding UTF-8 \
    -cp "$classes_dir" \
    -d "$classes_dir" \
    "$project_root/third_party/yune/headless-src/"*.java

mkdir -p "$project_root/worlds/fe9/yune"
"$jar" \
    --create \
    --file "$project_root/worlds/fe9/yune/fe9-randomizer.jar" \
    --main-class FE9APRandomizer \
    --date=2026-01-01T00:00:00Z \
    -C "$classes_dir" .
