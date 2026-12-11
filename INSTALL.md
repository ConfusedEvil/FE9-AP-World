# Path of Radiance Archipelago 0.10.0: install and play

## What the generated file does

Archipelago generates one `.apfe9` player file for the Path of Radiance slot.
This is the seed-specific player/patch container used by this APWorld, but it
does not contain Nintendo game data or a binary copy of the ROM. It stores the
AP room/player metadata and a deterministic randomizer seed. The FE9 client
uses it with your clean ISO to build the playable randomized ISO locally.

The YAML is reusable. Every normal Archipelago generation chooses a new AP
seed, and that AP seed produces a new enemy, shop, and chapter-reward layout.
Using the same `.apfe9` again deliberately reproduces the same layout, which is
required for reconnecting to or resuming that room.

Opening the `.apfe9` now provides the same style of one-click flow as FE8. On
the first launch, select the clean ISO and `Dolphin.exe`. The client remembers
both paths, creates the seed-specific ISO when necessary, launches Dolphin,
and starts the network client. Later player files reuse the saved setup.

## One-time setup

1. Install Archipelago 0.6.7 or newer.
2. Choose **Install APWorld**, select `fe9.apworld`, and restart Archipelago.
   Double-clicking `fe9.apworld` also works on standard Windows installs.
3. Install a Java 17 or newer runtime. Java is used only while creating the
   randomized ISO.
4. Install Dolphin.
5. Keep a clean North American Path of Radiance image. The only supported base
   is `GFEE01`, exactly 1,459,978,240 bytes with CRC32 `F24CB38A`.
6. Put `Ike.yaml` in Archipelago's `Players` folder and change `name: Ike` to
   the unique slot name you will use in the room.

Version 0.10.0 adds strict player-phase delivery, persisted restart recovery,
chapter-clear check sweeping, Linux validation, and optional playable class and
growth randomization. Generate a new room and matching ISO for these changes.

The included YAML sets `campaign_difficulty: maniac`. Change it to
`game_choice` to use FE9's normal difficulty prompt, or choose `normal`, `hard`,
or `easy`. Maniac is the hidden leftover mode in the North American release;
the AP randomizer processes its enemy/reward data like the other difficulties.
The YAML also controls the goal, enemy/playable classes, playable growths,
chapter rewards, shops,
Progressive Weapon Ranks, growth bands, skill scrolls, and Ashnard's blessed
armor. See the comments in `Ike.yaml` for the accepted values.

Do not put the clean ISO, generated ISO, memory card, or `.fe9-ap-state` folder
in a cloud-synced directory while Dolphin or the client is writing to it.

## Create and host a new seed

1. Each participant puts their YAML in the host's `Players` folder.
2. Run Archipelago's **Generate** command normally. Leave the seed field blank
   for a fresh random seed, or provide a seed only when you want reproducible
   generation.
3. The output ZIP contains:

   - the `.archipelago` room file for the host;
   - a spoiler log when enabled;
   - one seed-specific `.apfe9` file for each Path of Radiance player.

4. Host the `.archipelago` file locally or upload it to an Archipelago host.
5. Give each player only their own player/patch file. The FE9 player receives
   their `.apfe9` file.

Running Generate again with the same YAML but a new AP seed creates a genuinely
new FE9 randomization. Do not generate a second room and try to use its `.apfe9`
with the first room.

## Easiest launch method

Drag your `.apfe9` onto `ArchipelagoLauncher.exe` or its desktop shortcut. If
Windows has associated `.apfe9` files with Archipelago, double-clicking it does
the same thing.

On the first launch:

1. Select `Dolphin.exe` when asked.
2. Select the clean North American Path of Radiance ISO when asked.
3. If Java is not found automatically, select Java 17+'s `java.exe`.
4. Wait while the randomized ISO is built beside the `.apfe9`.

The client recognizes a previously built ISO by its seed-specific disc title,
even if it has a custom filename such as `FE9-AP-ConfusedEvil.iso`. It will not
rebuild that ISO. For a new seed it creates an ISO named after the `.apfe9`,
then launches Dolphin automatically six seconds after the AP client starts.

A FreeCord room link can also launch the FE9 component. The first time, select
the `.apfe9` downloaded for that room; afterward the client remembers it and
uses the room address from the link.

To change the remembered clean ISO or Dolphin path, run:

```text
ArchipelagoLauncher.exe "Fire Emblem: Path of Radiance Client" -- player.apfe9 --configure-launch
```

## Manual ISO build (optional)

Create a new output ISO; the clean input is verified and never overwritten.
From a terminal on Windows:

```text
ArchipelagoLauncher.exe "Fire Emblem: Path of Radiance Client" -- player.apfe9 --patch-rom clean.iso --output-rom fe9-ap.iso
```

On Linux, opening the `.apfe9` through Archipelago uses the same one-click
flow. For a source checkout, use:

```bash
FE9_AP_JAVA=/path/to/java17 scripts/patch-rom.sh \
  player.apfe9 clean.iso fe9-ap.iso
```

The launcher searches for `dolphin-emu`, `dolphin`, local AppImages, and Java
on `PATH`; its file pickers also accept native Linux executables.

If any path contains spaces, put that entire path in double quotes. ISO
creation can take several minutes. A different `.apfe9` produces a different
ISO. The same `.apfe9` produces the same randomized content.

The build performs these seed-specific changes:

- chapter-script item rewards, including chests, villages, and received items;
- every weapon-shop and item-shop inventory on normal, hard, and maniac data;
- bosses and eligible generic enemy deployments, with compatible equipment;
- playable classes and growths when their YAML options are enabled;
- a final complete enemy-loadout audit and repair pass.

Playable classes are vanilla by default. When enabled, all modifiable playable
units except Ike and Volke are randomized with compatible deployment weapons;
those two stay fixed so their AP promotion items remain reliable. Campaign maps
are never randomized. Script-sensitive enemies remain unchanged.

## Connect and play

The one-click method starts Dolphin and the FE9 client together. If the player
file does not contain a server address, enter `host:port` in the client and
press Connect. You may also use the explicit client command:

```text
ArchipelagoLauncher.exe "Fire Emblem: Path of Radiance Client" -- player.apfe9 --connect host:port
```

Linux normally prevents an unrelated process from reading Dolphin's memory.
Launch Dolphin as the client's child instead:

```text
ArchipelagoLauncher "Fire Emblem: Path of Radiance Client" -- player.apfe9 --connect host:port --launch-dolphin /path/to/dolphin-emu --rom /path/to/fe9-ap.iso
```

Add `--password room-password` when required. The slot name comes from the
`.apfe9`; it must match the generated room.

When a campaign map loads, the client reports its Start check and any Bonus
check assigned to that map. When a later map loads, it reports the previous
map's Clear, every still-missing chest/village/recruit check on that completed
map, and the new map's checks. Chapter 27's Black Knight battle is its
own map. After Endgame unloads into the ending, the client reports Endgame
Clear. Goal status is sent only after Endgame Clear and your AP slot has
received Ragnell.

Received rewards stay queued until Chapter 1 or later is in a quiet player
phase. They are never injected during preparations, intermission/base menus,
enemy phase, events, or combat. If a chapter restart discards received rewards,
the client reconciles them against persisted receipts and restores only missing
copies.

For faster enemy turns without changing AI decisions, hold Start to skip the
enemy target-selection presentation and bind Dolphin's **Disable Emulation
Speed Limit** or **Increase Emulation Speed** action under Options > Hotkey
Settings. A true enemy-phase skip is intentionally not patched because it
would suppress enemy actions and alter chapter outcomes.

## All 156 reported checks

Each row has checks named `<chapter> - Start` and `<chapter> - Clear`. Eight
rows also have `<chapter> - Bonus`, reported automatically with Start.

| # | Chapter/map | Start | Clear | Bonus |
|---:|---|:---:|:---:|:---:|
| 1 | Prologue: Mercenaries | Yes | Yes | |
| 2 | Chapter 1: The Battle Begins | Yes | Yes | |
| 3 | Chapter 2: Rescue | Yes | Yes | |
| 4 | Chapter 3: Pirates Aground | Yes | Yes | Yes |
| 5 | Chapter 4: Roadside Battle | Yes | Yes | |
| 6 | Chapter 5: Flight! | Yes | Yes | |
| 7 | Chapter 6: A Brief Diversion | Yes | Yes | |
| 8 | Chapter 7: Shades of Evil | Yes | Yes | Yes |
| 9 | Chapter 8: Despair and Hope | Yes | Yes | |
| 10 | Chapter 9: Gallia | Yes | Yes | |
| 11 | Chapter 10: Prisoner Release | Yes | Yes | |
| 12 | Chapter 11: Blood Runs Red | Yes | Yes | Yes |
| 13 | Chapter 12: A Strange Land | Yes | Yes | |
| 14 | Chapter 13: A Guiding Wind | Yes | Yes | |
| 15 | Chapter 14: Training | Yes | Yes | |
| 16 | Chapter 15: The Feral Frontier | Yes | Yes | Yes |
| 17 | Chapter 16: The Atonement | Yes | Yes | |
| 18 | Chapter 17: Day Breaks (Part 1) | Yes | Yes | |
| 18a | Chapter 17-2: Day Breaks (Part 2) | Yes | Yes | |
| 18b | Chapter 17-3: Day Breaks (Part 3) | Yes | Yes | |
| 18c | Chapter 17-4: Day Breaks (Part 4) | Yes | Yes | |
| 19 | Chapter 18: Crimea Marches | Yes | Yes | |
| 20 | Chapter 19: Entrusted | Yes | Yes | Yes |
| 21 | Chapter 20: Defending Talrega | Yes | Yes | |
| 22 | Chapter 21: Without a King | Yes | Yes | |
| 23 | Chapter 22: Solo | Yes | Yes | |
| 24 | Chapter 23: The Great Bridge | Yes | Yes | Yes |
| 25 | Chapter 24: Battle Reunion | Yes | Yes | |
| 26 | Chapter 25: Strange Lands | Yes | Yes | |
| 27 | Chapter 26: Clash! | Yes | Yes | |
| 28 | Chapter 27: Moment of Fate | Yes | Yes | Yes |
| 29 | Chapter 27 BK: The Black Knight | Yes | Yes | |
| 30 | Chapter 28: Twisted Tower | Yes | Yes | |
| 31 | Endgame: Repatriation | Yes | Yes | Yes |

The 76 automatic locations have two roles:

- The 34 **Start** and eight **Bonus** locations are normal randomized
  multiworld locations. Their contents may belong to you or any other player,
  so these are the checks which send useful items around the multiworld.
- The 34 **Clear** locations contain fixed local chapter-completion items. They
  enforce sequential FE9 logic and never contain another player's item.

There are also 60 physical locations: 42 chests and 18 villages. They use the
names listed in `CHECKS_AND_ITEMS.md`. Opening one shows a native
`Archipelago Item` pickup, sets its exact check marker, and sends the location
through the client. The temporary marker is removed from unit/convoy storage.

There are 20 manual-recruitment locations. The client reports them only after
the named unit actually belongs to a playable faction: Ilyana, Marcia, Volke,
Kieran, Brom, Nephenee, Zihark, Sothe, Jill, Astrid, Gatrie, Makalov, Stefan,
Devdan, Reyson, Shinon, Calill, Tauroneo, Haar, and Largo. Gatrie and Shinon
refer only to their later re-recruitments. Story-automatic joins are excluded,
as are the mutually exclusive Endgame royal choices.

Therefore this FE9 slot contributes 122 randomized outbound item locations and
34 locked local progression checks. Chapter 15's nine buried desert pickups
are ordinary seed-randomized FE9 treasure and are not physical AP checks.

## What your FE9 slot can receive

Your 122-item FE9 pool is distributed anywhere permitted by the multiworld:

- 1 x 1,000 Gold, 2 x 3,000 Gold, 1 x 5,000 Gold, and 1 x 10,000 Gold;
- 2 x Master Seal;
- one each of Seraph Robe, Energy Drop, Spirit Dust, Secret Book, Speedwing,
  Ashera Icon, Dracoshield, Talisman, and Statue Frag;
- 2 x Boots and 5 x Progressive Weapon Rank;
- Ike's Promotion and Assassin Promotion;
- all 11 growth bands: Sword, Soldier, Fighter, Archer, Knight, Paladin,
  Pegasus, Wyvern, Mage, Priest, and Thief;
- one each of Paragon, Celerity, Resolve, Tempest, Serenity, Savior, Vantage,
  Nihil, Wrath, Corrosion, Miracle, Counter, Daunt, Provoke, Shade, Gamble,
  Parity, Smite, Guard, Adept, Blossom, and Renewal; plus 2 x Occult Scroll;
- Brave Sword, Brave Lance, Brave Axe, Brave Bow, Killing Edge, Vague Katti,
  and Ragnell;
- Wishblade, Urvan, Double Bow, and Ashera Staff;
- Silver Card, Laguz Stone, Elixir, and 2 guaranteed Physic staves;
- two distinct seed-selected weapons from each of eight families: Iron/Steel/
  Silver swords, lances, axes, and bows; Fire/Elfire/Bolganone; Thunder/
  Elthunder/Thoron; Wind/Elwind/Tornado; and Heal/Mend/Recover;
- 30 common weapon/item fillers. Twelve are guaranteed: Iron Sword, Iron Lance,
  Iron Axe, Iron Bow, Fire, Thunder, Wind, Heal, Javelin, Hand Axe, Short
  Spear, and Short Axe. The other 18 are selected per seed from those and
  Steel weapons, Spear, Tomahawk, Physic, Restore, keys, and consumables.

The eight free growth bands normally preloaded on Oscar, Boyd, Rhys, Shinon,
Gatrie, Mia, Marcia, and Jill are removed. The 11 AP rewards above are the
randomized campaign's band supply.

When another player finds one of these, the server sends it to your FE9 client.
Gold is added directly. Weapons and items are queued for FE9's native item-get
routine. All rewards remain queued during the Prologue. From Chapter 1 onward,
the hook waits through dialogue, tutorials, cutscenes, map loads, and
preparations, then requires a live nonzero turn plus about three uninterrupted
seconds of normal map control before presenting the reward. This prevents a
receive from being hidden underneath a chapter event or appearing in the prep
screen's incomplete UI state.

If Ike has a free matching slot, FE9 plays its normal item-get visual and puts
the reward there. If that inventory is full, FE9 opens its real pack-full menu,
showing the incoming item's name and icon and asking which item to discard. To
avoid discarding anything, use `/fe9_send` to move one of Ike's unequipped
items to the AP-accessible convoy before accepting more rewards. The AP client
can access that convoy from Chapter 1 onward, even before the base menu exposes
it. The client does not mark the network reward delivered until the matching
item actually appears in Ike's inventory or the convoy.

Before receiving a rank unlock, every loaded player unit's compatible weapon
types are normalized to E. Each Progressive Weapon Rank advances all of those
types through D, C, B, A, then S. It does not grant a class a new weapon type
or bypass personal weapon locks. The client reapplies the current stage to
later recruits.

Ike's Promotion is a real one-use item. Put it in Ike's inventory, select
**Items**, choose **Ike's Promotion**, and select **Use** to promote Ranger Ike
to Hero at any level with the normal promotion sequence. Only Ike can use it;
ordinary Master Seals keep their normal restrictions. The vanilla forced
Chapter 18 promotion is disabled, while receipt of Ike's Promotion is still
required to reach Chapter 18 in Archipelago logic. Ragnell is required to reach
Endgame. Neither
item—and neither Assassin Promotion—may be placed at a chest or village. The
Archipelago fill therefore places these items on reachable automatic checks.
After receiving Assassin Promotion, use `/fe9_promote volke`; the promotion
applies when Volke is in the loaded roster. Sothe promotion is disabled.

Client commands:

```text
/fe9_delivery ike
/fe9_delivery convoy
/fe9_send item 1
/fe9_send weapon 2
/fe9_promote volke
```

`/fe9_send` uses the four slots in the same top-to-bottom order shown on Ike's
inventory and refuses equipped weapons; first unequip one in FE9. This provides
safe early inventory-to-convoy transfer even before FE9 exposes its normal
convoy menu. The ISO also enables FE9's normal convoy as soon as its base item
management becomes available in Chapter 3 instead of Chapter 8.
`/fe9_delivery ike` is the default visible native flow.
`/fe9_delivery convoy` instead writes later rewards directly to the first free
convoy slot; it is useful when you value storage over the in-game receive
visual. The preference is remembered.

### Upgrading from an older release

Version 0.8.0 needs a newly generated room for its recruitment locations and a
matching `.apfe9`/randomized ISO for that room. Older 0.7.2 and 0.7.3 rooms can
still be finished with this client, but their server data contains only the
locations that existed when they were generated. Players upgrading from 0.7.1
or earlier also need the newer physical-check and promotion hooks in `boot.dol`.

## Saves, reconnecting, and verification

The client records delivered receive indices in `.fe9-ap-state` beside the
`.apfe9`. Keep that folder together with the matching Dolphin memory-card save.
Restoring only one of them can duplicate or omit a reward.

You may close and reconnect normally. The client reports newly observed chapter
milestones once and resumes pending item delivery in server receive order.

If a defeat or **Restart Chapter** returns the current map to an earlier turn,
the client restores AP rewards received during that discarded battle attempt.
Gold and native items are delivered again; party weapon ranks and an assigned
Assassin Promotion are reapplied automatically. Rewards from before the
chapter-attempt boundary are not duplicated. Keep the client open while loading
the restart when possible; a persisted highest-turn record also supports normal
client or Dolphin relaunches.

No ROM or other Nintendo-owned data is included in this release. The bundled
headless Yune code is MIT-licensed and its license is included in the APWorld.
