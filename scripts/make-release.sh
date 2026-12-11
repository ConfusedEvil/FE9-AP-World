#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"$project_root/scripts/build-yune-headless.sh"
"$project_root/scripts/test.sh"
"$project_root/scripts/build-apworld.sh"
(
  cd "$project_root/dist"
  sha256sum fe9.apworld > SHA256SUMS
)
"$project_root/scripts/audit-publication.py"
cat "$project_root/dist/SHA256SUMS"
