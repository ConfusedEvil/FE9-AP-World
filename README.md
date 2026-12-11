# Fire Emblem: Path of Radiance Archipelago

Open-source Archipelago integration for the North American (`GFEE01`) release
of Fire Emblem: Path of Radiance.

## Project status and publication policy

- `main` is the latest reviewed stable release. The current stable version is
  **0.10.0**.
- `beta` is the active development and prerelease branch. Its current package
  is **0.11.0-beta.1**. Contributions target `beta`; a tested beta is promoted
  to `main` rather than replacing the stable download in place.
- This repository contains **no ROM, extracted Nintendo game data, save file,
  decryption key, texture, model, audio, or movie**. You must provide your own
  legally obtained North American disc image locally.
- The maintainer accepts responsibility for all published code, including
  adapted and AI-assisted work. See [PROVENANCE.md](PROVENANCE.md),
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), and
  [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- The original project code is MIT-licensed. Embedded or adapted third-party
  components retain their own notices; see [LICENSE](LICENSE).

The reviewed `dist/fe9.apworld` is versioned alongside its complete source.
`python3 scripts/audit-publication.py` rejects common game-data formats and
secrets, verifies the checksum, and proves that every payload file in the
APWorld is byte-identical to its visible counterpart under `worlds/fe9/`.
Archipelago's canonical packager only normalizes `archipelago.json` and adds
its two package-format fields; the audit checks that transformation exactly.

The release has three parts:

1. `worlds/fe9/` contains the distributable Archipelago world package.
2. A deterministic seed randomizer transforms a player-provided clean ISO without
   distributing Nintendo-owned data.
3. A Python client uses Dolphin Memory Engine to exchange checks and received
   rewards with the Archipelago server.

Private ROM material, extracted files, reference repositories, local
toolchains, and generated images are excluded by `.gitignore` and publication
CI. Do not weaken those exclusions or attach game files to an issue or release.

## Local environment

For a clean development checkout, install Git, Python 3.12+, Java 17+, and GNU
PowerPC binutils, then run:

```bash
scripts/bootstrap-dev.sh
source scripts/env.sh
```

The bootstrap downloads only pinned, open-source development dependencies. It
does not download a ROM or other game data. `scripts/env.sh` activates the
project environment and exposes optional local tools when installed.

See `RESOURCE_MANIFEST.md` for the verified source image and downloaded
dependencies.

## Player-phase delivery and Linux validation release 0.10.0

- A loadable `.apworld` with stable item and location IDs.
- 34 campaign stages and 156 checks: 34 starts, 34 clears, eight automatic
  bonus milestones, 42 chests, 18 villages, and 20 manual recruitments.
- Sequential campaign logic implemented with locked local completion items.
- A 122-item randomized pool with five gold rewards, Master Seals, two Boots,
  five Progressive Weapon Rank upgrades, two promotion unlocks, all 11 growth
  bands, every normal skill scroll, two Occult Scrolls, two guaranteed Physic
  staves, 16 seed-selected basic weapons, 30 common weapon/item fillers, every
  brave weapon, the normally inaccessible Silver Card, Ragnell, Wishblade,
  Urvan, Double Bow, and Ashera Staff.
- Chapter 17's four consecutive maps now have distinct Start/Clear milestones;
  the original IDs remain stable and the six new locations are appended.
- Received-item receipts distinguish a defeat/restart from loading a save that
  already contains the reward, preventing repeated save-load duplication.
- AP marker items are removed from every faction as well as player inventories
  and convoy, so enemy chest openers cannot drop an unusable marker.
- Every reward type is gated by FE9's live `E_BMapPlph` process, a nonzero turn,
  a null selected/action unit, and clear event flags. Nothing is delivered in
  preparations, base/intermission screens, enemy phase, or combat animation.
  Native popups then wait for three uninterrupted quiet seconds.
- The eight free growth bands formerly carried by Oscar, Boyd, Rhys, Shinon,
  Gatrie, Mia, Marcia, and Jill are removed from their deployment data. The AP
  copies are therefore the only copies supplied by the randomized campaign.
- Deterministic native reward randomization for chapter-script rewards (including
  chests, villages, and received items) and every weapon/item shop slot on all
  three difficulties.
- Enemy bosses and eligible generic deployments receive randomized classes with
  compatible weapon ranks and replacement equipment. Script-restricted enemies
  stay safe. Playable-unit class and growth randomization are separately
  YAML-selectable; Ike and Volke stay fixed for their AP promotions.
- A player `.apfe9` output container and Archipelago client registration.
- One-click player-file startup: the client remembers the clean ISO, Java, and
  Dolphin executable, reuses an already-built matching ISO, creates a new ISO
  when needed, launches Dolphin, and connects from embedded or FreeCord room
  metadata.
- Windows-safe final loadout repair: the Java validator releases its source
  image before replacement, retries short sharing violations, validates the
  replacement image, and reports the underlying Java error to the client.
- Check observations are queued until the Archipelago server supplies the
  slot's location state, preventing an early Dolphin hook from dropping the
  Prologue Start check while network authentication is still completing.
- The one-click launcher passes the actual selected Dolphin executable name to
  Dolphin Memory Engine, supporting renamed portable builds, and distinguishes
  process-not-found from process-found-but-RAM-inaccessible in the client log.
- Dolphin launches six seconds after the AP client starts, avoiding the initial
  process-attachment race seen on Windows.
- Chapter detection reads GFEE01's authoritative current-map buffer at
  `0x80330C0C`. This replaces the unsafe full-memory string scan, which could
  mistake FE9's cached map-name tables for later chapters. Advancing maps
  reports the previous map's clear and the new map's start; reconnecting later
  reports missed prior checks once.
- A YAML-selectable Endgame or Chapter 17 Part 4 goal. The shorter goal uses a
  high-quality filler pool intended for a fast, high-powered campaign.
- Automatic Endgame completion when the final map unloads into the ending.
- Persistent, ordered received-item delivery into live gold and Ike's native
  weapon/item slots, tested against the verified NTSC-U executable. The convoy
  is available to AP delivery from Chapter 1 onward; `/fe9_delivery convoy`
  selects convoy-first delivery and `/fe9_send item|weapon 1-4` safely moves an
  unequipped Ike slot there even before the base convoy menu exists.
- Native item definitions are resolved from the randomized ISO's live ItemData
  table. This fixes blank/unusable items caused by Yune relocating that table.
  Version-1 delivery ledgers automatically remove malformed records and replay
  previously received native rewards without duplicating gold.
- Every generated ISO now contains a small GFEE01 PowerPC receive hook. The
  client queues an item's loaded IID and FE9 invokes its own
  `UnitGetItemShowing` path after three uninterrupted seconds without an event,
  tutorial, or dialogue state. A free slot uses FE9's normal item-get visual;
  a full matching inventory opens FE9's native pack-full selection screen with
  the real item name and icon.
- Deliveries received during preparations now remain queued until the live
  battle turn is nonzero, preventing the malformed pre-battle popup.
- The normal convoy is available when FE9 first presents the Chapter 3 base
  item-management UI, and all legitimate multi-playthrough Extras/trial-map
  unlocks are enabled on an AP image.
- YAML options control the goal, enemy and playable classes, playable growths,
  chapter rewards, shops,
  Progressive Weapon Ranks, growth bands, skill scrolls, and Ashnard's blessed
  armor. A `campaign_difficulty` option can preserve FE9's menu choice or force
  Normal, Hard, the hidden North American Maniac mode, or Easy per seed.
- Native delivery uses a persistent two-phase handshake. The client does not
  advance the Archipelago receive index until the item record is actually
  visible in Ike's inventory or the convoy, and safely resumes a pending item
  after either client or Dolphin restarts.
- The client records the receive boundary at the start of each battle. If FE9
  restarts that chapter after a defeat or **Restart Chapter**, it restores only
  the AP gold and native items received during the discarded attempt. Party
  weapon ranks and assigned promotions are reapplied from the complete receive
  history, without asking the server to resend or duplicating older rewards.
  Sustained map-unload state is persisted too, so closing the client during a
  restart cannot lose the recovery decision.
- Before any rank unlock, every loaded player unit's compatible weapon types
  are normalized to E. Five Progressive Weapon Rank items advance the entire
  party through D/C/B/A/S; the client reapplies the current stage to recruits.
- Every chest and village uses a native `Archipelago Item` pickup. Its marker
  is converted to an AP location, sent to the server, and removed from storage.
- Twenty optional/manual character joins are AP checks. The client waits until
  the character actually belongs to a playable faction, so merely spawning as
  an enemy or green partner does not count. Story-automatic recruits are not
  locations; Gatrie and Shinon count only when manually re-recruited.
- Clearing a chapter sweeps every chest, village, and manual-recruit check in
  that chapter. This guarantees missed checks, including both Chapter 1
  villages, are reported before progression continues. Universal Tracker also
  receives explicit chapter, Chest, and Village location groups.
- `Ike's Promotion` is a one-use native inventory item that only Ike can use.
  It promotes him from Ranger to Hero at any level with FE9's normal promotion
  animation; the vanilla forced Chapter 18 promotion is disabled. Receiving the
  item gates Chapter 18 in Archipelago logic. `Assassin Promotion` can be
  assigned only with `/fe9_promote volke`; the unstable Sothe promotion path is
  disabled.
- The scripted Chapter 22 Ashera Staff and Black Knight-sequence Ragnell are
  replaced by Vulneraries, preventing duplicate copies of both AP rewards.
- Incoming rewards remain queued throughout the Prologue and begin native
  delivery only after the Chapter 1 battle map loads.
- Ike's Promotion, Ragnell, and Assassin Promotion cannot be placed at physical
  chest/village checks. Ragnell gates Endgame.
- Campaign progress refuses non-sequential live map jumps after attachment,
  preventing FE9's transient future-map loads from clearing several chapters.
- Clean-image verification and deterministic seed-specific ISO randomization.
- Disc-ID refusal for anything except the verified North American `GFEE01`
  executable.

This integration does not shuffle maps. Playable classes remain vanilla by
default and can be enabled per YAML. Chapter 15's nine buried desert pickups
remain ordinary randomized FE9 treasure rather than chest/village AP checks.

## Build, test, and generate

```bash
scripts/test.sh
scripts/build-apworld.sh
scripts/generate-example.sh --seed 123456789 --spoiler 2
```

The generator writes a standard Archipelago output zip under `output/`. Start
by creating a randomized copy of the verified clean ISO (Java 17+ is required):

```bash
scripts/patch-rom.sh output/PLAYER_FILE.apfe9 \
  "rom/Fire Emblem - Path of Radiance (USA).iso" output/fe9-ap.iso
```

Then start the client with the extracted player `.apfe9` file:

```bash
scripts/run-client.sh --connect HOST:PORT output/PLAYER_FILE.apfe9
```

On this headless development machine, launch the local virtual display in one
terminal, then let the client launch Dolphin as its child in another. Launching
as a child also works with Ubuntu's default ptrace restrictions:

```bash
scripts/xvfb-local.sh :99
DISPLAY=:99 VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json \
  scripts/run-client.sh --connect HOST:PORT \
  --launch-dolphin "$PWD/scripts/dolphin-local.sh" \
  --dolphin-user "$PWD/work/dolphin-user-software" \
  --rom "$PWD/output/fe9-ap.iso" \
  output/PLAYER_FILE.apfe9
```
