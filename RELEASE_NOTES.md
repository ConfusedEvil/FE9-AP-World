# FE9 Archipelago 0.11.0-beta.1 beta distribution channel

This prerelease establishes an easy-to-find GitHub beta download based on the
fully tested 0.10.0 gameplay build. It contains no experimental gameplay
changes yet; its only differences are beta version metadata and corrected
cross-platform GitHub CI. Use stable 0.10.0 unless you are intentionally
testing the beta installation/update path. Archipelago requires numeric world
versions, so the package reports `0.11.0` internally while its Git tag and
GitHub Release use `v0.11.0-beta.1`.

Automated coverage: 102 tests and 480 subtests, a clean public-source Java and
PowerPC rebuild, APWorld packaging, source/package audit, and game-asset scan.

---

# FE9 Archipelago 0.10.0 player-phase delivery and Linux validation

This release uses player-patch protocol 13 and requires Archipelago Core 0.6.7
or newer. Install the new `fe9.apworld`, generate a new room, and build its
matching ISO.

- Gates all reward effects on FE9's live player-phase process, a started turn,
  clear event state, and no selected/action unit. Prep, base/intermission,
  enemy phase, and combat animation cannot receive items, gold, ranks, or
  promotions.
- Persists sustained chapter-unload detection across client relaunches and
  reconciles every mid-attempt native item/gold receipt after a restart without
  duplicating rewards already present in a loaded save.
- Automatically reports all remaining physical and manual-recruit locations
  when their chapter clears. Adds explicit Universal Tracker chapter, Chest,
  and Village groups, including Chapter 1 Village 1 and Village 2.
- Adds `randomize_playable_classes` and `growth_randomization` YAML settings.
  Ike and Volke remain fixed; an end-to-end Linux ISO audit changed 41 playable
  classes and 46 growth tables with zero incompatible player or enemy weapons.
- Replaces two 1,000 Gold rewards with two guaranteed Physic staves. The pool
  remains exactly 122 items and now contains five gold rewards.
- Fixes two Yune wildcard-rank bugs exposed by playable class randomization and
  makes free-band removal compatible with rebuilt deployment loadouts.
- Makes Dolphin/Java discovery and executable pickers work with native Linux
  binaries and AppImages. A full Linux generation, Java randomization, hook
  injection, ISO title, class/growth audit, and deployment-band audit passed.
- A true enemy-phase skip is not installed because it would suppress AI
  actions. Use FE9's hold-Start presentation shortcut and Dolphin's configurable
  emulation-speed hotkeys to accelerate the phase without changing outcomes.

Automated coverage: 102 tests and 480 subtests, plus the clean-GFEE01 Linux
end-to-end audit described above.

---

# FE9 Archipelago 0.9.0 configurable goals and expanded rewards

This release uses player-patch protocol 12 and requires Archipelago Core 0.6.7
or newer. Install the new `fe9.apworld`, generate a new room, and build its
matching ISO.

- Replaces the fixed story Ragnell and all three Chapter 22 Ashera Staff grant
  branches with Vulneraries. The AP pool now supplies the only copies.
- Queues all received AP items during the Prologue and begins delivery once
  Chapter 1 is active, preventing Prologue event-state corruption.
- Adds one scroll for each of FE9's 22 normal skills and two Occult Scrolls.
  These replace 24 common filler slots; the randomized pool remains 122 items.
- Disables the unstable Sothe Assassin promotion path. Assassin Promotion now
  targets Volke only with `/fe9_promote volke`.
- Adds a `chapter_17` goal option that completes after Part 4 and uses only
  higher-quality filler rewards. The original Endgame goal remains the default.
- Adds YAML controls for enemy classes, chapter rewards, shops, Progressive
  Weapon Ranks, growth bands, skill scrolls, and Ashnard's blessed armor.
- When enabled, `remove_ashnard_blessing` removes the final-boss damage filter
  from Ashnard's class without altering other class skills.

Automated coverage: 91 tests and 320 subtests, plus clean-GFEE01 ISO audits of
the story reward scripts, skill-scroll text, and Ashnard class data.

---

# FE9 Archipelago 0.8.2 stability and Chapter 17 fix

This release uses player-patch protocol 11 and requires Archipelago Core 0.6.7
or newer. Install the new `fe9.apworld`, generate a new room, and build its
matching ISO.

- Separates all four Chapter 17 maps into distinct Start/Clear pairs. Existing
  IDs are unchanged; the six new locations and three completion items append
  after the old ranges.
- Stores per-delivery item-count and gold receipts. Restart recovery restores a
  reward only when the loaded game matches its pre-delivery state, so repeatedly
  loading a save that already contains the reward cannot duplicate it.
- Removes temporary AP marker items from enemy/partner inventories as well as
  player inventories and convoy. The client checks every active map at a
  sub-second interval so an enemy chest opener cannot pass the marker as loot.
- Defers native item popups while FE9 has a selected/action unit, then requires
  three quiet seconds. Incoming rewards can no longer interrupt a combat
  animation.
- Delivers Ragnell with its correct live durability value of 20. Its infinite
  use remains governed by the native ItemData trait; this avoids the repeated
  map-animation attack behavior caused by a zero durability record.
- Removes any pre-existing Arms Scroll deployment copies before that native
  record is renamed to Ike's Promotion. The AP pool still contains exactly one
  Ike's Promotion.

Automated coverage: 78 tests, plus a clean GFEE01 end-to-end Java randomization
and hook-patching test.

---

# FE9 Archipelago 0.8.1 live PID-scanning hotfix

This release uses player-patch protocol 10 and requires Archipelago Core 0.6.7
or newer. Install the new `fe9.apworld`. Rooms and randomized ISOs generated
with 0.8.0 remain compatible; no regeneration or repatching is needed for this
client-side hotfix. A new room is required only when upgrading from a release
older than 0.8.0, before the 20 recruitment locations existed.

## Live PID-scanning fix

- Accepts FE9's packed, unaligned PID and JID string addresses while retaining
  strict alignment checks for structure pointers.
- Fixes live recruitment detection for characters whose PID text is not
  word-aligned. The previous scanner happened to see Ike but silently skipped
  many other units.
- Verified against a real GFEE01 Dolphin session after using the chapter-level
  modifier to reach Chapter 9: the scanner found Ike, Mist, and Rolf, excluded
  non-player factions, and reported Ilyana only when a live player-faction slot
  was temporarily placed in the exact post-recruit state.

## Manual-recruitment checks

- Adds 20 locations for recruits that require a player action: Ilyana, Marcia,
  Volke, Kieran, Brom, Nephenee, Zihark, Sothe, Jill, Astrid, Gatrie, Makalov,
  Stefan, Devdan, Reyson, Shinon, Calill, Tauroneo, Haar, and Largo.
- Reads FE9's live global unit array and requires the character to belong to an
  actual playable faction. Enemy or green-partner appearances do not trigger a
  check.
- Excludes story-automatic recruits. Gatrie and Shinon trigger only for their
  later manual re-recruitments. Mutually exclusive Endgame royal allies are
  excluded so every generated location remains obtainable.
- Expands the slot to 150 locations: 119 randomized checks and 31 locked local
  chapter clears. The 20 new pool positions use common weapons/items; gold
  remains fixed at seven rewards.

## Chapter-restart recovery

- Records the Archipelago receive index at the beginning of each chapter
  attempt and the highest observed battle turn.
- Detects a same-map restart after a defeat or **Restart Chapter** and replays
  only rewards received since that attempt began. Native weapons/items return
  through the usual delivery flow and received gold is restored.
- Reapplies Progressive Weapon Rank and an assigned Assassin Promotion from the
  complete receive history, since those live-memory effects also roll back with
  the game state.
- Does not rewind the server receive cursor or replay rewards from completed
  chapters. A persisted attempt record also allows recovery when the AP client
  or Dolphin was relaunched around the restart.

## Reward-pool cleanup

- Removes the eight free growth bands carried by Oscar, Boyd, Rhys, Shinon,
  Gatrie, Mia, Marcia, and Jill. All 11 bands remain in the AP pool, with no
  duplicate character-held copies.
- Keeps the expanded 119-item pool at exactly seven gold rewards:
  three 1,000, two 3,000, one 5,000, and one 10,000 Gold.
- Uses 51 common weapon/item filler slots. Every
  seed guarantees the four iron physical weapons, basic fire/thunder/wind and
  Heal, plus Javelin, Hand Axe, Short Spear, and Short Axe. The remaining 39
  are seed-selected common weapons, ranged weapons, staves, keys, or consumables.

## Native Ike promotion

- `Ike's Promotion` is delivered as a real one-use item in Ike's inventory (or
  convoy according to the selected delivery flow).
- Move it to Ike, select **Items**, choose **Ike's Promotion**, and select
  **Use**. It works at any level, plays FE9's native promotion sequence, and
  changes Ranger Ike to Hero.
- Only Ike can use this unique item. Ordinary Master Seals retain their normal
  restrictions.
- FE9's forced Chapter 18 Ike promotion is removed, so the player controls when
  to use the item. Receiving it still gates Chapter 18 in Archipelago logic.

## Physical checks

- Includes 60 individual physical checks: 42 chests and 18 villages.
- A checked chest/village shows FE9's native item-get presentation using the
  name `Archipelago Item`. The hook records its exact marker, the client reports
  that location, and the temporary marker is removed from inventory/convoy.
- Chapter 15's nine hidden desert pickups remain normal randomized FE9 rewards.
- Ike's Promotion, Ragnell, and Assassin Promotion are barred from all physical
  checks so mandatory or unique progression cannot be stranded there.

## Progression and rewards

- All loaded player units begin at E in each weapon type their class can use.
  Five Progressive Weapon Rank items raise the shared party stage to
  D/C/B/A/S, including units recruited later.
- Ike's Promotion is the Ike-only native consumable described above and gates
  Chapter 18 when received.
- Assassin Promotion can be assigned once with `/fe9_promote volke` or
  `/fe9_promote sothe`. This targeted class change enables Sothe's otherwise
  unavailable Assassin promotion without altering unrelated personal skills.
- Ragnell gates Endgame and remains part of the goal condition.
- Adds all 11 growth bands and 16 seed-selected basic weapons: two each from
  sword, lance, axe, bow, fire, thunder, wind, and staff families.
- The FE9 slot now contributes 119 randomized items/locations plus 31 locked
  chapter completion tokens. See `CHECKS_AND_ITEMS.md` for the complete list.

## Preserved features

- Native received-item popups, direct convoy delivery, `/fe9_send`, and the
  prep-screen receive guard.
- Early Chapter 3 base convoy, all legitimate playthrough unlocks, and the
  hidden North American Maniac difficulty option.
- Deterministic shops/rewards, randomized compatible enemy classes/equipment,
  unchanged playable-unit classes, one-click `.apfe9` launch, and FreeCord
  connection-link support.
- Exact clean `GFEE01` verification. No copyrighted game data is distributed.
