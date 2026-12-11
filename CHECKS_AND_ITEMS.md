# FE9 Archipelago 0.10.0 checks and items

## Checks

There are 156 locations: 122 randomized locations and 34 locked local Clear
locations. Start and Bonus checks fire automatically when a map loads. Clear
fires when the next map loads. A chest/village check displays the native
`Archipelago Item` pickup and is sent by the Dolphin watcher. A recruitment
check fires only after its character has actually joined a playable faction.
On chapter clear, every remaining chest, village, and manual-recruit location
for that chapter is reported automatically, so no missed check is stranded.

- **Prologue: Mercenaries**: Start; Clear
- **Chapter 1: The Battle Begins**: Start; Clear; Village 1; Village 2
- **Chapter 2: Rescue**: Start; Clear
- **Chapter 3: Pirates Aground**: Start; Clear; Bonus; Village 1
- **Chapter 4: Roadside Battle**: Start; Clear
- **Chapter 5: Flight!**: Start; Clear
- **Chapter 6: A Brief Diversion**: Start; Clear
- **Chapter 7: Shades of Evil**: Start; Clear; Bonus; Chest 1; Chest 2; Chest 3
- **Chapter 8: Despair and Hope**: Start; Clear; Ilyana Recruited
- **Chapter 9: Gallia**: Start; Clear; Village 1; Village 2; Marcia Recruited
- **Chapter 10: Prisoner Release**: Start; Clear; Chest 1; Chest 2; Chest 3; Chest 4; Chest 5; Volke Recruited; Kieran Recruited; Brom Recruited; Nephenee Recruited
- **Chapter 11: Blood Runs Red**: Start; Clear; Bonus; Village 1; Village 2; Village 3; Zihark Recruited
- **Chapter 12: A Strange Land**: Start; Clear; Sothe Recruited; Jill Recruited
- **Chapter 13: A Guiding Wind**: Start; Clear; Chest 1; Chest 2; Chest 3; Chest 4; Chest 5; Chest 6; Chest 7; Astrid Recruited; Gatrie Re-recruited
- **Chapter 14: Training**: Start; Clear; Village 1; Village 2; Village 3; Makalov Recruited
- **Chapter 15: The Feral Frontier**: Start; Clear; Bonus; Stefan Recruited
- **Chapter 16: The Atonement**: Start; Clear; Chest 1; Chest 2; Chest 3; Chest 4; Chest 5; Chest 6; Devdan Recruited
- **Chapter 17: Day Breaks** (Part 1): Start; Clear
- **Chapter 17-2: Day Breaks (Part 2)**: Start; Clear
- **Chapter 17-3: Day Breaks (Part 3)**: Start; Clear
- **Chapter 17-4: Day Breaks (Part 4)**: Start; Clear
- **Chapter 18: Crimea Marches**: Start; Clear; Chest 1; Chest 2; Chest 3; Reyson Recruited; Shinon Re-recruited
- **Chapter 19: Entrusted**: Start; Clear; Bonus
- **Chapter 20: Defending Talrega**: Start; Clear; Village 1; Village 2; Calill Recruited
- **Chapter 21: Without a King**: Start; Clear; Chest 1; Chest 2; Chest 3; Chest 4; Chest 5; Chest 6; Chest 7; Chest 8; Tauroneo Recruited
- **Chapter 22: Solo**: Start; Clear; Chest 1; Chest 2; Chest 3; Chest 4; Chest 5; Chest 6
- **Chapter 23: The Great Bridge**: Start; Clear; Bonus; Haar Recruited
- **Chapter 24: Battle Reunion**: Start; Clear; Village 1; Village 2
- **Chapter 25: Strange Lands**: Start; Clear; Largo Recruited
- **Chapter 26: Clash!**: Start; Clear
- **Chapter 27: Moment of Fate**: Start; Clear; Bonus; Chest 1; Chest 2; Chest 3; Chest 4; Chest 5; Chest 6; Chest 7
- **Chapter 27 BK: The Black Knight**: Start; Clear
- **Chapter 28: Twisted Tower**: Start; Clear
- **Endgame: Repatriation**: Start; Clear; Bonus

The physical totals are 42 chests and 18 villages. Chapter 15's nine buried
desert pickups remain ordinary randomized FE9 treasure and are not AP checks.
Automatic joins are deliberately excluded. Gatrie and Shinon count only for
their manual returns. The three mutually exclusive Endgame royal choices are
also excluded so the location set is fully obtainable.

## Randomized FE9 item pool

Every seed has 122 randomized FE9 items:

- Gold: exactly 1 x 1,000, 2 x 3,000, 1 x 5,000, and 1 x 10,000.
- Promotion and rank: 1 x Ike's Promotion, 1 x Assassin Promotion, 2 x Master
  Seal, and 5 x Progressive Weapon Rank.
- Skill scrolls: 1 each of Paragon, Celerity, Resolve, Tempest, Serenity,
  Savior, Vantage, Nihil, Wrath, Corrosion, Miracle, Counter, Daunt, Provoke,
  Shade, Gamble, Parity, Smite, Guard, Adept, Blossom, and Renewal; plus 2 x
  Occult Scroll.
- Stat/movement: 1 each of Seraph Robe, Energy Drop, Spirit Dust, Secret Book,
  Speedwing, Ashera Icon, Dracoshield, Talisman, and Statue Frag; 2 x Boots.
- Growth bands: Sword Band, Soldier Band, Fighter Band, Archer Band, Knight
  Band, Paladin Band, Pegasus Band, Wyvern Band, Mage Band, Priest Band, and
  Thief Band.
- Fixed weapons: Brave Sword, Brave Lance, Brave Axe, Brave Bow, Killing Edge,
  Vague Katti, Ragnell, Wishblade, Urvan, Double Bow, and Ashera Staff.
- Other inventory items: Silver Card, Laguz Stone, Elixir, and 2 guaranteed
  Physic staves.
- Seed-selected weapons: two distinct choices from each row:

  - Iron Sword / Steel Sword / Silver Sword
  - Iron Lance / Steel Lance / Silver Lance
  - Iron Axe / Steel Axe / Silver Axe
  - Iron Bow / Steel Bow / Silver Bow
  - Fire / Elfire / Bolganone
  - Thunder / Elthunder / Thoron
  - Wind / Elwind / Tornado
  - Heal / Mend / Recover
- Common filler: 30 weapons/items fill the remaining common reward positions. Every
  seed includes Iron Sword, Iron Lance, Iron Axe, Iron Bow, Fire, Thunder,
  Wind, Heal, Javelin, Hand Axe, Short Spear, and Short Axe. The other 18 are
  selected independently from common iron/steel weapons, basic magic and
  staves, Javelin/Spear/Short Spear, Hand Axe/Tomahawk/Short Axe, Physic,
  Restore, Chest Key, Door Key, Vulnerary, Pure Water, Antitoxin, Torch, and
  Elixir. With the Chapter 17 goal, these remaining slots instead draw from
  high-tier weapons, magic, staves, ranged weapons, Elixirs, Master Seals, and
  Laguz Stones.

The vanilla deployment copies of the Paladin, Fighter, Priest, Archer, Knight,
Sword, Pegasus, and Wyvern bands are removed from Oscar, Boyd, Rhys, Shinon,
Gatrie, Mia, Marcia, and Jill. This prevents those free copies from duplicating
the AP band rewards.

Ike's Promotion, Ragnell, and Assassin Promotion cannot be placed at a chest or
village. Receiving Ike's Promotion gates Chapter 18. It is a one-use native
item that only Ike can use; it promotes him from Ranger to Hero at any level
and replaces the vanilla forced Chapter 18 promotion. Ragnell gates Endgame.
Assassin Promotion is assigned once with `/fe9_promote volke`. Sothe promotion
is disabled because the otherwise unsupported class change is unstable.

The vanilla story grants of Ragnell and Ashera Staff are replaced with a
Vulnerary, so their AP pool copies are the only copies supplied by the game.
Incoming AP rewards remain queued throughout the Prologue and are delivered
only during a quiet, interactive Chapter 1-or-later player phase. Preparations,
base/intermission screens, enemy phase, events, and combat never receive items.

## YAML settings

The example YAML exposes the campaign difficulty, `endgame`/`chapter_17` goal,
enemy-class randomization, chapter-reward randomization, shop randomization,
optional playable-class randomization, playable growth mode (`vanilla`,
`redistribute`, `delta`, or `full`), Progressive Weapon Ranks, growth bands,
skill scrolls, and the option to remove Ashnard's blessed-armor damage immunity.
Disabled reward groups are replaced by
the selected goal's filler pool, keeping the pool matched to the check count.

## Locked local items

The 34 Clear locations each contain their corresponding local completion token:

- Prologue: Mercenaries Complete
- Chapter 1: The Battle Begins Complete
- Chapter 2: Rescue Complete
- Chapter 3: Pirates Aground Complete
- Chapter 4: Roadside Battle Complete
- Chapter 5: Flight! Complete
- Chapter 6: A Brief Diversion Complete
- Chapter 7: Shades of Evil Complete
- Chapter 8: Despair and Hope Complete
- Chapter 9: Gallia Complete
- Chapter 10: Prisoner Release Complete
- Chapter 11: Blood Runs Red Complete
- Chapter 12: A Strange Land Complete
- Chapter 13: A Guiding Wind Complete
- Chapter 14: Training Complete
- Chapter 15: The Feral Frontier Complete
- Chapter 16: The Atonement Complete
- Chapter 17: Day Breaks Complete
- Chapter 17-2: Day Breaks (Part 2) Complete
- Chapter 17-3: Day Breaks (Part 3) Complete
- Chapter 17-4: Day Breaks (Part 4) Complete
- Chapter 18: Crimea Marches Complete
- Chapter 19: Entrusted Complete
- Chapter 20: Defending Talrega Complete
- Chapter 21: Without a King Complete
- Chapter 22: Solo Complete
- Chapter 23: The Great Bridge Complete
- Chapter 24: Battle Reunion Complete
- Chapter 25: Strange Lands Complete
- Chapter 26: Clash! Complete
- Chapter 27: Moment of Fate Complete
- Chapter 27 BK: The Black Knight Complete
- Chapter 28: Twisted Tower Complete
- Endgame: Repatriation Complete
