# Fire Emblem: Path of Radiance Multiworld Setup Guide

## Requirements

- Archipelago 0.6.7 or newer.
- Java 17 or newer for deterministic ISO generation.
- Dolphin and a legally sourced, clean North American Path of Radiance image.
- Disc ID `GFEE01`, size `1,459,978,240` bytes, CRC32 `F24CB38A`.

Install `fe9.apworld` through Archipelago Launcher's **Install APWorld** action,
then generate with the included example YAML or Options Creator. The generated
output zip contains one `.apfe9` file per FE9 player.

The YAML is reusable: every normal Archipelago generation selects a fresh seed,
and therefore produces a new `.apfe9` and FE9 randomization. Reusing the same
`.apfe9` intentionally reproduces the same ISO for that room.

Drag the generated `.apfe9` onto Archipelago Launcher (or double-click it when
Windows has associated the extension). On first use, choose `Dolphin.exe` and
the clean ISO in the file pickers. The client remembers them, builds the
matching randomized ISO beside the player file, launches Dolphin, and opens the
network client. It recognizes and reuses an ISO already built for that seed.

The explicit terminal build remains available:

```text
ArchipelagoLauncher "Fire Emblem: Path of Radiance Client" -- player.apfe9 --patch-rom clean.iso --output-rom fe9-ap.iso
```

Opening the `.apfe9` launches the resulting ISO automatically. If its metadata
does not include the host address, enter `host:port` in the client. FreeCord
connection links are supported and remember the last selected `.apfe9`. On
Linux, Dolphin normally must be launched by the client due to the kernel's
process-memory security policy:

```text
ArchipelagoLauncher "Fire Emblem: Path of Radiance Client" -- player.apfe9 --connect host:port --launch-dolphin dolphin-emu --rom fe9-ap.iso
```

The ISO build randomizes enemy bosses and eligible generic classes, gives them
compatible weapons, and preserves script-restricted enemies. Playable classes
remain vanilla by default; the YAML can randomize modifiable units other than
Ike and Volke, with compatible weapons, and can independently randomize growths. Chapter-script
rewards (including chests, villages, and received items) plus every weapon and
item shop slot are deterministic for the seed and randomized on all supported
difficulties.

The client reports each chapter start immediately and each clear when the next
map loads. Clearing a map also reports any remaining chest, village, and
manual-recruit checks for that chapter. The 34 Start locations, eight selected-map Bonus locations, 42
chests, 18 villages, and 20 manual recruitments carry randomized multiworld
items. The 34 Clear
locations carry locked local completion tokens used by campaign logic. Opening
a chest or visiting a village displays `Archipelago Item`; the client sends its
exact location to the server and removes the temporary marker from storage.
Recruitment checks require the named character to join a playable faction;
enemy/partner appearances do not count. Automatic story joins are excluded.
Endgame clears after the final map unloads into the ending, and goal requires
both that clear and receipt of Ragnell. Received gold is added directly while
a campaign map is loaded. With the default `/fe9_delivery ike`, native weapons
and consumables wait through active events and then use FE9's own visible
item-get routine. A full matching inventory opens FE9's normal pack-full
selection screen with the incoming item's name and icon. `/fe9_delivery convoy`
is the direct-to-convoy alternative and does not show the native visual.
Received items stay queued throughout the Prologue, then require the live
player-phase process, a nonzero battle turn, no selected/action unit, and clear
event state. Nothing is delivered in prep, base/intermission, enemy phase, or
combat. `/fe9_send item 1` or
`/fe9_send weapon 1` moves the selected unequipped Ike
slot into the convoy, which AP can access from Chapter 1 onward. All compatible
player-unit ranks begin at E. Progressive Weapon Rank advances them through
D/C/B/A/S and is reapplied to later recruits. `Ike's Promotion` is a one-use
native item: put it in Ike's inventory and select **Items**, **Ike's
Promotion**, **Use** to promote him from Ranger to Hero at any level. The
vanilla forced promotion is disabled, and receipt of the item is required
before Chapter 18. After receiving `Assassin Promotion`, use
`/fe9_promote volke`; the unstable Sothe promotion is disabled. Volke promotes
once present in the loaded roster. Delivery progress is
recorded beside the `.apfe9` in `.fe9-ap-state`; keep that folder with the
corresponding GameCube memory-card save to prevent duplicate rewards after a
rollback.

If FE9 restarts the current chapter after a defeat or **Restart Chapter**, the
client detects the restart (including a persisted map unload across client
relaunch) and restores AP rewards received during that
discarded attempt. Gold and native items are replayed, while party-wide ranks
and an assigned promotion are reapplied. Rewards received before the current
chapter attempt are not duplicated.

The normal FE9 convoy is enabled when the Chapter 3 base first exposes item
management, and all legitimate multi-playthrough Extras/trial-map bonuses are
unlocked. YAML settings select Endgame or Chapter 17 completion and control
enemy/playable classes, playable growths, chapter rewards, shops, rank items, growth bands, skill scrolls,
and Ashnard's blessed armor. `campaign_difficulty` can be `game_choice`,
`normal`, `hard`, `maniac`, or `easy`; the included YAML selects the hidden
North American Maniac mode.

Version 0.10.0 adds strict player-phase delivery, chapter-clear check sweeping,
Linux patch/launch support, and optional playable class/growth randomization.
Generate a new room and matching ISO. Chapter 15's nine buried desert
rewards remain ordinary randomized treasure; they are not chest/village
locations.
