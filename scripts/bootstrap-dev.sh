#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$project_root/vendor"

clone_exact() {
    local url="$1"
    local revision="$2"
    local destination="$3"
    if [[ ! -d "$destination/.git" ]]; then
        git clone --filter=blob:none --no-checkout "$url" "$destination"
    fi
    git -C "$destination" fetch --depth 1 origin "$revision"
    git -C "$destination" checkout --detach "$revision"
}

clone_exact \
    https://github.com/ArchipelagoMW/Archipelago.git \
    1e1efa3f5c8fd0a63df0d0f95ec6c824e413318a \
    "$project_root/vendor/archipelago"
clone_exact \
    https://github.com/lushen124/Universal-FE-Randomizer.git \
    f0784e93c7455393a7dca5e3fff5af02d2f74568 \
    "$project_root/vendor/yune"

cp -a "$project_root/third_party/yune/overrides/." "$project_root/vendor/yune/"
ln -sfn ../../../worlds/fe9 "$project_root/vendor/archipelago/worlds/fe9"

if [[ ! -d "$project_root/.venv" ]]; then
    python3 -m venv "$project_root/.venv"
fi
"$project_root/.venv/bin/python" -m pip install --upgrade pip
"$project_root/.venv/bin/python" -m pip install -r "$project_root/requirements-dev.txt"

echo "Development dependencies are ready. No ROM or game data was downloaded."
