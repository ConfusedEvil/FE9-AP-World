#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$project_root/scripts/env.sh"

output_dir="$project_root/worlds/fe9/hooks"
object_file="$project_root/work/receive_hook.o"
elf_file="$project_root/work/receive_hook.elf"
mkdir -p "$output_dir" "$project_root/work"

powerpc-linux-gnu-as -mgekko -o "$object_file" "$project_root/hooks/receive_hook.S"
powerpc-linux-gnu-ld -T "$project_root/hooks/receive_hook.ld" -o "$elf_file" "$object_file"
powerpc-linux-gnu-objcopy -O binary --only-section=.text \
    "$elf_file" "$output_dir/receive_hook.bin"

actual_size="$(stat -c %s "$output_dir/receive_hook.bin")"
if [[ "$actual_size" -ne 1216 ]]; then
    echo "receive hook ABI changed: expected 1216 bytes, got $actual_size" >&2
    exit 1
fi

echo "Built $output_dir/receive_hook.bin ($actual_size bytes)."
