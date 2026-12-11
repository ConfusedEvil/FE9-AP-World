# FE9 Archipelago immersive integration research

## What is implemented in the 0.6.1 alpha

- The five former Arms Scroll rewards are five party-wide Progressive Weapon
  Rank stages: D, C, B, A, and S.
- Each stage raises only weapon types a unit can already use. Zero-rank types
  remain zero, so this does not alter classes or grant new weapon access.
- The stage is reapplied while a map is loaded, which updates newly recruited
  units without consuming another reward.
- AP deliveries may enter FE9's 200-slot convoy from Prologue onward.
- `/fe9_delivery ike|convoy` chooses and remembers the preferred destination.
- `/fe9_send item|weapon 1-4` safely moves an unequipped Ike slot to convoy.
- Once a running campaign has been identified, only the direct next chapter is
  accepted. This rejects transient later `bmapNN` values observed during FE9
  event/intermission loading.
- Native reward pointers are resolved against the randomized ISO's live
  ItemData table. The table moves when Yune rebuilds FE8Data, so clean-disc
  absolute pointers are unsafe. Old malformed deliveries are repaired and
  replayed without duplicating gold.
- A fixed mailbox and PowerPC main-loop hook now invoke FE9's native
  `UnitGetItemShowing` function for incoming items. The hook waits for 180
  consecutive event-free frames, shows FE9's standard free-slot visual or
  pack-full UI, and the client acknowledges only after observing the matching
  item in Ike's inventory or convoy.
- The hook additionally requires a nonzero turn, keeping preparations-screen
  receives pending until Turn 1.
- The verified GFEE01 early-convoy instruction enables normal base inventory
  management in Chapter 3. The AP-only direct convoy path still works earlier.
- GFEE01's Extras/playthrough work buffer is populated with the full legitimate
  unlock set, and a seed option can select the executable's hidden Maniac mode.

The client exchange remains Dolphin-memory based and is guarded for the exact
North American `GFEE01` executable; 0.6.1 also installs revision-specific
hook into `boot.dol`. The retail unit record is `0x280` bytes, its eight weapon
experience bytes begin at offset `0x20C`, ordinary rank caps at `0xFB`, and the
convoy is 200 eight-byte records beginning at `0x803200AC`.

## Patterns found in other integrations

The official Archipelago custom-world workflow distributes an APWorld and a
game-specific client/patch flow; it does not prescribe one universal console
hook. See the [official setup and custom APWorld documentation](https://archipelago.gg/tutorial/Archipelago/setup_en).

The FE8 integration uses the architecture most applicable to FE9: a native
placeholder item for remote locations, a persistent checked-location bitfield,
an incoming-item mailbox, and native hooks that process the mailbox only in
safe game states. It also implements party-wide progressive weapon ranks and
always-on convoy access. Source: [CT075/fe8-archipelago](https://github.com/CT075/fe8-archipelago).

GameCube/Wii integrations generally pair a generated patch with an emulator
memory client or a native mod. Examples investigated were
[TWW Archipelago](https://github.com/tanjo3/tww_apworld),
[Kirby Air Ride Archipelago](https://github.com/DeDeDeK/karchipelago-mod), and
[DKCR Archipelago](https://github.com/CallmeZewo/DKCR_APWorld). Dolphin Memory
Engine supplies the host-side memory bridge used by this project:
[MarkAlarm/Dolphin-memory-engine](https://github.com/MarkAlarm/Dolphin-memory-engine).

FE9 structure and script research used the community's documented symbols and
the clean executable, then verified addresses against live Dolphin memory:
[StanHash/FE9-DOC](https://github.com/StanHash/FE9-DOC). The existing ISO
randomizer is based on [Yune](https://github.com/lushen124/Universal-FE-Randomizer).

## Native outbound AP token: feasibility result

It is feasible, but it is not safe to ship as a cosmetic-only patch. A correct
implementation has to make the game event and the network check atomic enough
to survive saving, reconnecting, closing Dolphin, and opening the same chest
again. Merely renaming an unused FE9 item to `AP Item` would look right but
would not identify which location was checked and could lose or duplicate
checks.

The required native implementation is:

1. Enumerate every chest, village, talk/event, and chapter reward as a stable AP
   location rather than randomizing them as one undifferentiated Yune pool.
2. During generation, encode each site's actual local/remote placement into the
   `.apfe9` and ISO patch.
3. Add a family of unique native marker IDs which share the visible name
   `Archipelago Item`, help text, and an AP icon. The unique ID tells the client
   which location fired.
4. Hook FE9's item-grant and chapter-clear event paths. The hook must set a
   persistent checked bit before showing the pickup window and suppress normal
   inventory insertion for remote markers.
5. Reuse the shipped incoming mailbox/acknowledgement design so native popups
   and delivery survive reconnects without duplicates.
6. Reserve and document a collision-free save-data area. Memory-only bits are
   insufficient because Dolphin can close before the client acknowledges them.

Yune's `FE9ChapterRewards` already finds script rewards passed to
`MindGetItem`, so it is a useful injection point, but it currently exposes only
a replacement callback—not stable chapter/scene/instruction identities. FE9's
texture archive and item-info tables can support a custom shared icon/name once
the location and save protocol exists.

## Early convoy implementation

Static analysis and the published early-convoy code identified the specific
GFEE01 warehouse-availability return value at `0x8014D8E0`. Patching only that
instruction leaves the separate base-availability helper untouched. FE9 first
presents the relevant base UI in Chapter 3, while direct AP delivery and the
guarded `/fe9_send` command continue to provide storage from Prologue.

## Recommended next native milestone

Implement three real reward locations first—one chest, one village/event item,
and one chapter clear—in a disposable follow-up protocol build. Give each a unique
marker ID, persistent bit, and shared placeholder art. Validate each across
save/reload, disconnect/reconnect, a full Ike inventory, a full convoy, and
receiving an item for another game. Expand to the full campaign only after all
three paths are idempotent.
