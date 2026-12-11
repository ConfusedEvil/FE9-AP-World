#!/usr/bin/env python3
"""Interactive development probe for FE9 memory under Dolphin."""

import os
import subprocess
import sys
import time
import unittest
from dataclasses import dataclass

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)
os.environ["DME_DOLPHIN_PROCESS_NAME"] = "ld-linux-x86-64"
os.environ["AP_TEST_WORLDS"] = "fe9"
os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
sys.path.insert(0, os.path.join(PROJECT_ROOT, "vendor", "archipelago"))

import dolphin_memory_engine as dme

from worlds.fe9.data import CHAPTERS, RECRUITMENTS, recruitment_location
from worlds.fe9.delivery import DeliveryLedger
from worlds.fe9.hook import (
    HOOK_MAILBOX_ADDRESS,
    queue_native_item,
    read_mailbox_state,
    validate_receive_hook,
)
from worlds.fe9.items import INVENTORY_REWARDS, ITEM_NAME_TO_ID
from worlds.fe9.memory import (
    apply_party_weapon_rank,
    find_item_table,
    find_loaded_chapter,
    item_pointer,
    read_u32,
    read_player_unit_pids,
)


def main() -> None:
    snapshots: dict[str, bytes] = {}
    environment = os.environ.copy()
    environment["DISPLAY"] = environment.get("DISPLAY", ":99")
    environment["VK_DRIVER_FILES"] = "/usr/share/vulkan/icd.d/lvp_icd.json"
    command = [
        "scripts/dolphin-local.sh",
        "--user", os.path.abspath(environment.get(
            "FE9_DOLPHIN_USER", "work/dolphin-user-research"
        )),
        "--batch", "--exec", os.path.abspath(environment.get(
            "FE9_ROM", "rom/Fire Emblem - Path of Radiance (USA).iso"
        )),
        f"--video_backend={environment.get('FE9_VIDEO_BACKEND', 'Vulkan')}",
        "-C", "Dolphin.Core.ConfirmStop=False",
        "-C", "Dolphin.Core.AudioBackend=No audio output",
    ]
    if environment.get("FE9_STATE"):
        command.extend(["--save_state", os.path.abspath(environment["FE9_STATE"])])
    dolphin = subprocess.Popen(command, env=environment)
    try:
        for attempt in range(20):
            time.sleep(1)
            dme.hook()
            try:
                game_id = dme.read_bytes(0x80000000, 6) if dme.is_hooked() else None
            except RuntimeError:
                game_id = None
            print("probe", attempt, game_id, flush=True)
            if game_id == b"GFEE01":
                break
        print("READY", dolphin.pid, flush=True)
        while True:
            operation = input().strip()
            if operation == "scan":
                print("SCAN", find_loaded_chapter(dme.read_bytes), flush=True)
            elif operation == "pids":
                pids = read_player_unit_pids(dme.read_bytes)
                print("PIDS", " ".join(sorted(pids)), flush=True)
            elif operation == "recruits":
                chapter_index = find_loaded_chapter(dme.read_bytes)
                pids = read_player_unit_pids(dme.read_bytes)
                found = [
                    recruitment_location(recruitment)
                    for recruitment in RECRUITMENTS
                    if chapter_index is not None
                    and recruitment.chapter_index <= chapter_index
                    and recruitment.pid in pids
                ]
                print("RECRUITS", found, flush=True)
            elif operation == "maps":
                memory = dme.read_bytes(0x80000000, 0x01800000)
                for index, chapter in enumerate(CHAPTERS):
                    positions = []
                    cursor = 0
                    while (cursor := memory.find(chapter.map_name.encode(), cursor)) >= 0:
                        positions.append(cursor)
                        cursor += 1
                    non_fst = [position for position in positions if not 0x017F0000 <= position < 0x01800000]
                    if non_fst:
                        print(index, chapter.map_name, [hex(position) for position in non_fst])
                print("MAPS-END", flush=True)
            elif operation.startswith("read "):
                _, address, size = operation.split()
                print("READ", dme.read_bytes(int(address, 0), int(size, 0)).hex(), flush=True)
            elif operation.startswith("save "):
                _, name = operation.split(maxsplit=1)
                snapshots[name] = dme.read_bytes(0x80000000, 0x01800000)
                print("SAVED", name, flush=True)
            elif operation.startswith("dump "):
                _, path, address, size = operation.split()
                payload = dme.read_bytes(int(address, 0), int(size, 0))
                with open(path, "wb") as stream:
                    stream.write(payload)
                print("DUMPED", path, len(payload), flush=True)
            elif operation.startswith("diff "):
                _, name = operation.split(maxsplit=1)
                before = snapshots[name]
                after = dme.read_bytes(0x80000000, 0x01800000)
                changed = [index for index, pair in enumerate(zip(before, after)) if pair[0] != pair[1]]
                runs: list[tuple[int, int]] = []
                for index in changed:
                    if runs and index <= runs[-1][1] + 4:
                        runs[-1] = (runs[-1][0], index)
                    else:
                        runs.append((index, index))
                print("DIFF", len(changed), "bytes", len(runs), "runs", flush=True)
                for start, end in runs[:200]:
                    context_start = max(0, start - 4)
                    context_end = min(len(after), end + 5)
                    print(
                        hex(0x80000000 + start),
                        before[context_start:context_end].hex(),
                        after[context_start:context_end].hex(),
                    )
                print("DIFF-END", flush=True)
            elif operation.startswith("find32 "):
                _, value = operation.split()
                needle = int(value, 0).to_bytes(4, "big")
                memory = dme.read_bytes(0x80000000, 0x01800000)
                positions: list[str] = []
                cursor = 0
                while (cursor := memory.find(needle, cursor)) >= 0:
                    positions.append(hex(0x80000000 + cursor))
                    cursor += 1
                print("FIND32", value, positions[:500], flush=True)
            elif operation.startswith("write32 "):
                _, address, value = operation.split()
                dme.write_bytes(int(address, 0), int(value, 0).to_bytes(4, "big"))
                print("WROTE32", address, value, flush=True)
            elif operation.startswith(("press ", "chord ")):
                is_chord = operation.startswith("chord ")
                buttons = operation.split(" ", 1)[1].strip().upper().split("+")
                user_path = environment.get(
                    "FE9_DOLPHIN_USER", "work/dolphin-user-research"
                )
                pipe_path = os.path.join(os.path.abspath(user_path), "Pipes", "apinput")
                with open(pipe_path, "w", encoding="ascii") as pipe:
                    for button in buttons:
                        pipe.write(f"PRESS {button}\n")
                    pipe.flush()
                    time.sleep(0.25 if is_chord else 0.15)
                    for button in reversed(buttons):
                        pipe.write(f"RELEASE {button}\n")
                    pipe.flush()
                    time.sleep(0.15)
                print("CHORD" if is_chord else "PRESSED", "+".join(buttons), flush=True)
            elif operation.startswith("capture "):
                name = operation.removeprefix("capture ").strip()
                xwd_path = os.path.abspath(f"work/{name}.xwd")
                png_path = os.path.abspath(f"work/{name}.png")
                subprocess.run(
                    [
                        os.path.abspath("tools/xvfb-root/usr/bin/xwd"),
                        "-root", "-silent", "-out", xwd_path,
                    ],
                    check=True,
                    env={
                        **os.environ,
                        "DISPLAY": os.environ.get("DISPLAY", ":99"),
                        "LD_LIBRARY_PATH": os.path.abspath(
                            "tools/xvfb-root/usr/lib/x86_64-linux-gnu"
                        ),
                    },
                )
                subprocess.run(["convert", xwd_path, png_path], check=True)
                print("CAPTURED", png_path, flush=True)
            elif operation == "hook":
                print(
                    "HOOK",
                    validate_receive_hook(dme.read_bytes),
                    "state",
                    read_mailbox_state(dme.read_bytes),
                    "raw",
                    dme.read_bytes(HOOK_MAILBOX_ADDRESS, 0x20).hex(),
                    flush=True,
                )
            elif operation == "procs":
                proc_pool = dme.read_bytes(0x802A66D8, 0x7000)
                active = []
                for offset in range(0, len(proc_pool), 0x70):
                    script = int.from_bytes(proc_pool[offset:offset + 4], "big")
                    if script:
                        active.append((hex(0x802A66D8 + offset), hex(script)))
                print("PROCS", active, flush=True)
            elif operation.startswith("queue "):
                name = operation.removeprefix("queue ")
                reward = INVENTORY_REWARDS.get(name)
                if reward is None:
                    print("NOT-NATIVE", name, flush=True)
                    continue
                table = find_item_table(dme.read_bytes)
                record = item_pointer(table, reward.item_index)
                iid = read_u32(dme.read_bytes, record)
                queue_native_item(dme.write_bytes, iid, 0)
                print(
                    "QUEUED", name, "table", hex(table), "record", hex(record),
                    "iid", hex(iid), flush=True,
                )
            elif operation.startswith("rank "):
                _, stage = operation.split()
                changed = apply_party_weapon_rank(
                    dme.read_bytes, dme.write_bytes, int(stage, 0)
                )
                print("RANK", stage, "units", changed, flush=True)
            elif operation.startswith(("deliver ", "deliverhook ")):
                use_hook = operation.startswith("deliverhook ")
                name = operation.split(" ", 1)[1]
                if name not in ITEM_NAME_TO_ID:
                    print("UNKNOWN-ITEM", name, flush=True)
                    continue

                @dataclass
                class Received:
                    item: int

                ledger = DeliveryLedger(
                    "work/live-probe-delivery.json", "LIVE-PROBE", "Ike"
                )
                result = ledger.deliver(
                    [Received(ITEM_NAME_TO_ID[name])],
                    dme.read_bytes,
                    dme.write_bytes,
                    convoy_unlocked=True,
                    use_receive_hook=use_hook,
                )
                print("DELIVER-HOOK" if use_hook else "DELIVER", result, flush=True)
            elif operation == "quit":
                break
    finally:
        if dme.is_hooked():
            dme.un_hook()
        dolphin.terminate()
        try:
            dolphin.wait(5)
        except subprocess.TimeoutExpired:
            dolphin.kill()
            dolphin.wait()


if __name__ == "__main__":
    main()
