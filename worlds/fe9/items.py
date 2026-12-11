"""Item definitions for FE9's campaign reward pool."""

from collections import Counter
from dataclasses import dataclass

from BaseClasses import Item, ItemClassification

from .data import (
    CAMPAIGN_STAGES,
    CHAPTERS,
    CHAPTER_17_EXTRA_STAGES,
    GAME_NAME,
    ITEM_ID_BASE,
    completion_item,
)


class FE9Item(Item):
    game = GAME_NAME


@dataclass(frozen=True)
class InventoryReward:
    """A native FE9 item that can be placed in Ike's live inventory."""

    pointer: int
    slot_kind: str
    uses: int

    @property
    def item_index(self) -> int:
        """Stable FE8Data item-table index; runtime addresses are seed-dependent."""
        offset = self.pointer - 0x80933590
        if offset < 0 or offset % 0x48:
            raise ValueError(f"unaligned vanilla FE9 item pointer {self.pointer:#x}")
        return offset // 0x48


# These are vanilla NTSC-U item-definition pointers. Their stable table indices
# are derived by ``InventoryReward.item_index``; Yune relocates the runtime
# table, so the client must never write these absolute addresses directly.
INVENTORY_REWARDS = {
    # Infinite use is an ItemData trait; the inventory record still carries
    # Ragnell's retail durability. Zero breaks map-animation combat timing.
    "Ragnell": InventoryReward(0x80933AA0, "weapon", 20),
    "Silver Sword": InventoryReward(0x809336B0, "weapon", 25),
    "Brave Sword": InventoryReward(0x80933818, "weapon", 30),
    "Killing Edge": InventoryReward(0x809338A8, "weapon", 20),
    "Vague Katti": InventoryReward(0x80933860, "weapon", 25),
    "Master Seal": InventoryReward(0x80935CA8, "item", 1),
    "Seraph Robe": InventoryReward(0x809359D8, "item", 1),
    "Energy Drop": InventoryReward(0x80935A20, "item", 1),
    "Spirit Dust": InventoryReward(0x80935A68, "item", 1),
    "Secret Book": InventoryReward(0x80935AB0, "item", 1),
    "Speedwing": InventoryReward(0x80935AF8, "item", 1),
    "Ashera Icon": InventoryReward(0x80935B40, "item", 1),
    "Dracoshield": InventoryReward(0x80935B88, "item", 1),
    "Talisman": InventoryReward(0x80935BD0, "item", 1),
    "Boots": InventoryReward(0x80935C18, "item", 1),
    "Statue Frag": InventoryReward(0x80935C60, "item", 1),
    "Arms Scroll": InventoryReward(0x80935F30, "item", 1),
    "Laguz Stone": InventoryReward(0x80934700, "item", 2),
    "Elixir": InventoryReward(0x80935E10, "item", 3),
    # Appended after the 0.2.0 definitions so every existing item ID stays put.
    "Wishblade": InventoryReward(0x80934868, "weapon", 20),
    "Urvan": InventoryReward(0x80934310, "weapon", 20),
    "Double Bow": InventoryReward(0x809339C8, "weapon", 20),
    "Ashera Staff": InventoryReward(0x80935168, "weapon", 3),
    # Verified against the clean GFEE01 ItemData order and live item table.
    "Brave Lance": InventoryReward(0x80933C98, "weapon", 30),
    "Brave Axe": InventoryReward(0x80934040, "weapon", 30),
    "Brave Bow": InventoryReward(0x809344C0, "weapon", 30),
    "Silver Card": InventoryReward(0x80935F78, "item", 1),
    # Growth bands.
    "Sword Band": InventoryReward(0x809356C0, "item", 1),
    "Soldier Band": InventoryReward(0x80935708, "item", 1),
    "Fighter Band": InventoryReward(0x80935750, "item", 1),
    "Archer Band": InventoryReward(0x80935798, "item", 1),
    "Knight Band": InventoryReward(0x809357E0, "item", 1),
    "Paladin Band": InventoryReward(0x80935828, "item", 1),
    "Pegasus Band": InventoryReward(0x80935870, "item", 1),
    "Wyvern Band": InventoryReward(0x809358B8, "item", 1),
    "Mage Band": InventoryReward(0x80935900, "item", 1),
    "Priest Band": InventoryReward(0x80935948, "item", 1),
    "Thief Band": InventoryReward(0x80935990, "item", 1),
    # Basic weapon candidates. Two from each family are selected per seed.
    "Iron Sword": InventoryReward(0x80933590, "weapon", 46),
    "Steel Sword": InventoryReward(0x80933668, "weapon", 35),
    "Iron Lance": InventoryReward(0x80933B30, "weapon", 45),
    "Steel Lance": InventoryReward(0x80933BC0, "weapon", 35),
    "Silver Lance": InventoryReward(0x80933C08, "weapon", 25),
    "Iron Axe": InventoryReward(0x80933ED8, "weapon", 45),
    "Steel Axe": InventoryReward(0x80933F68, "weapon", 35),
    "Silver Axe": InventoryReward(0x80933FB0, "weapon", 25),
    "Iron Bow": InventoryReward(0x80934358, "weapon", 45),
    "Steel Bow": InventoryReward(0x809343A0, "weapon", 35),
    "Silver Bow": InventoryReward(0x809343E8, "weapon", 25),
    "Fire": InventoryReward(0x80934B80, "weapon", 40),
    "Elfire": InventoryReward(0x80934BC8, "weapon", 30),
    "Bolganone": InventoryReward(0x80934C10, "weapon", 20),
    "Wind": InventoryReward(0x80934CE8, "weapon", 40),
    "Elwind": InventoryReward(0x80934D78, "weapon", 30),
    "Tornado": InventoryReward(0x80934DC0, "weapon", 20),
    "Thunder": InventoryReward(0x80934E98, "weapon", 40),
    "Elthunder": InventoryReward(0x80934EE0, "weapon", 30),
    "Thoron": InventoryReward(0x80934F28, "weapon", 20),
    "Heal": InventoryReward(0x809351B0, "weapon", 40),
    "Mend": InventoryReward(0x809351F8, "weapon", 20),
    "Recover": InventoryReward(0x80935240, "weapon", 15),
}

LEGACY_INVENTORY_COUNT = 27
LEGACY_INVENTORY_NAMES = tuple(INVENTORY_REWARDS)[:LEGACY_INVENTORY_COUNT]
NEW_INVENTORY_NAMES = tuple(INVENTORY_REWARDS)[LEGACY_INVENTORY_COUNT:]

GOLD_VALUES = {
    "1,000 Gold": 1_000,
    "3,000 Gold": 3_000,
    "5,000 Gold": 5_000,
    "10,000 Gold": 10_000,
}

REWARD_CLASSIFICATIONS = {
    "1,000 Gold": ItemClassification.filler,
    "3,000 Gold": ItemClassification.filler,
    "5,000 Gold": ItemClassification.useful,
    "10,000 Gold": ItemClassification.useful,
    **{name: ItemClassification.useful for name in INVENTORY_REWARDS},
}
REWARD_CLASSIFICATIONS["Ragnell"] = ItemClassification.progression
REWARD_CLASSIFICATIONS["Progressive Weapon Rank"] = ItemClassification.useful
REWARD_CLASSIFICATIONS["Ike's Promotion"] = ItemClassification.progression
REWARD_CLASSIFICATIONS["Assassin Promotion"] = ItemClassification.progression

COMPLETION_ITEMS = tuple(completion_item(chapter) for chapter in CHAPTERS)

# Preserve every pre-0.3.1 ID: the original gold remains at +0..+2,
# chapter-completion tokens at +3..+33, and existing native rewards retain
# their insertion order. New gold is appended after all native rewards.
GOLD_NAMES = ("1,000 Gold", "3,000 Gold", "5,000 Gold")
ITEM_NAME_TO_ID = {name: ITEM_ID_BASE + index for index, name in enumerate(GOLD_NAMES)}
ITEM_NAME_TO_ID.update({
    name: ITEM_ID_BASE + len(GOLD_NAMES) + index
    for index, name in enumerate(COMPLETION_ITEMS)
})
ITEM_NAME_TO_ID.update({
    name: ITEM_ID_BASE + len(GOLD_NAMES) + len(COMPLETION_ITEMS) + index
    for index, name in enumerate(LEGACY_INVENTORY_NAMES)
})
ITEM_NAME_TO_ID["10,000 Gold"] = (
    ITEM_ID_BASE + len(GOLD_NAMES) + len(COMPLETION_ITEMS) + LEGACY_INVENTORY_COUNT
)
ITEM_NAME_TO_ID["Progressive Weapon Rank"] = ITEM_NAME_TO_ID["10,000 Gold"] + 1
ITEM_NAME_TO_ID.update({
    name: ITEM_NAME_TO_ID["Progressive Weapon Rank"] + 1 + index
    for index, name in enumerate(NEW_INVENTORY_NAMES)
})
ITEM_NAME_TO_ID["Ike's Promotion"] = max(ITEM_NAME_TO_ID.values()) + 1
ITEM_NAME_TO_ID["Assassin Promotion"] = max(ITEM_NAME_TO_ID.values()) + 1
# The AP-only Ike promotion is a repurposed Arms Scroll record in the generated
# ISO. Keep Arms Scroll's historical AP ID intact while giving the progression
# item its own stable network ID and the same native ItemData index.
INVENTORY_REWARDS["Ike's Promotion"] = INVENTORY_REWARDS["Arms Scroll"]

# Common filler added after every 0.7.1 ID so existing network IDs remain
# stable. These definitions replace the former 31 random gold fillers with
# useful early weapons, ranged physical weapons, keys, and consumables.
FILLER_INVENTORY_REWARDS = {
    "Javelin": InventoryReward(0x80933D70, "weapon", 25),
    "Spear": InventoryReward(0x80933DB8, "weapon", 15),
    "Short Spear": InventoryReward(0x80933E90, "weapon", 15),
    "Hand Axe": InventoryReward(0x809341A8, "weapon", 25),
    "Tomahawk": InventoryReward(0x809341F0, "weapon", 15),
    "Short Axe": InventoryReward(0x80934280, "weapon", 15),
    "Physic": InventoryReward(0x80935288, "weapon", 15),
    "Restore": InventoryReward(0x80935318, "weapon", 10),
    "Chest Key": InventoryReward(0x80935CF0, "item", 2),
    "Door Key": InventoryReward(0x80935D38, "item", 2),
    "Vulnerary": InventoryReward(0x80935DC8, "item", 3),
    "Pure Water": InventoryReward(0x80935E58, "item", 3),
    "Antitoxin": InventoryReward(0x80935EA0, "item", 3),
    "Torch": InventoryReward(0x80935EE8, "item", 5),
}
INVENTORY_REWARDS.update(FILLER_INVENTORY_REWARDS)
ITEM_NAME_TO_ID.update({
    name: max(ITEM_NAME_TO_ID.values()) + 1 + index
    for index, name in enumerate(FILLER_INVENTORY_REWARDS)
})
# Append Chapter 17's extra completion tokens after every existing ID.
EXTRA_COMPLETION_ITEMS = tuple(
    completion_item(chapter) for chapter in CHAPTER_17_EXTRA_STAGES
)
ITEM_NAME_TO_ID.update({
    name: max(ITEM_NAME_TO_ID.values()) + 1 + index
    for index, name in enumerate(EXTRA_COMPLETION_ITEMS)
})

# Native skill scrolls are appended after all 0.8.2 IDs. The AP pool contains
# one of every normal skill scroll and two Occult Scrolls.
SKILL_SCROLL_REWARDS = {
    "Paragon": InventoryReward(0x80936098, "item", 1),
    "Celerity": InventoryReward(0x809360E0, "item", 1),
    "Resolve": InventoryReward(0x80936170, "item", 1),
    "Tempest": InventoryReward(0x80936200, "item", 1),
    "Serenity": InventoryReward(0x80936248, "item", 1),
    "Savior": InventoryReward(0x80936290, "item", 1),
    "Vantage": InventoryReward(0x809362D8, "item", 1),
    "Nihil": InventoryReward(0x80936320, "item", 1),
    "Wrath": InventoryReward(0x80936368, "item", 1),
    "Corrosion": InventoryReward(0x809363B0, "item", 1),
    "Miracle": InventoryReward(0x809363F8, "item", 1),
    "Counter": InventoryReward(0x80936440, "item", 1),
    "Daunt": InventoryReward(0x80936488, "item", 1),
    "Provoke": InventoryReward(0x809364D0, "item", 1),
    "Shade": InventoryReward(0x80936518, "item", 1),
    "Gamble": InventoryReward(0x80936560, "item", 1),
    "Parity": InventoryReward(0x809365A8, "item", 1),
    "Smite": InventoryReward(0x809365F0, "item", 1),
    "Guard": InventoryReward(0x80936680, "item", 1),
    "Adept": InventoryReward(0x80936758, "item", 1),
    "Blossom": InventoryReward(0x809367A0, "item", 1),
    "Renewal": InventoryReward(0x809368C0, "item", 1),
    "Occult Scroll": InventoryReward(0x80936128, "item", 1),
}
INVENTORY_REWARDS.update(SKILL_SCROLL_REWARDS)
ITEM_NAME_TO_ID.update({
    name: max(ITEM_NAME_TO_ID.values()) + 1 + index
    for index, name in enumerate(SKILL_SCROLL_REWARDS)
})
REWARD_CLASSIFICATIONS.update({
    name: ItemClassification.useful for name in FILLER_INVENTORY_REWARDS
})
REWARD_CLASSIFICATIONS.update({
    name: ItemClassification.useful for name in SKILL_SCROLL_REWARDS
})
ITEM_ID_TO_NAME = {item_id: name for name, item_id in ITEM_NAME_TO_ID.items()}

BASE_REWARD_POOL = (
    ["1,000 Gold"]
    + ["3,000 Gold"] * 2
    + ["5,000 Gold"]
    + ["Master Seal"] * 2
    + [
        "Seraph Robe",
        "Energy Drop",
        "Spirit Dust",
        "Secret Book",
        "Speedwing",
        "Ashera Icon",
        "Dracoshield",
        "Talisman",
        "Boots",
        "Statue Frag",
    ]
    + ["Progressive Weapon Rank"] * 3
    + ["Brave Sword", "Killing Edge", "Vague Katti", "Ragnell"]
    + ["Wishblade", "Urvan", "Double Bow", "Ashera Staff"]
    + ["Laguz Stone", "Elixir"]
    + ["Physic"] * 2
    + ["Boots"]
    + ["Progressive Weapon Rank"] * 2
    + ["Brave Lance", "Brave Axe", "Brave Bow", "Silver Card", "10,000 Gold"]
)
assert len(BASE_REWARD_POOL) == len(CHAPTERS) + 8

GROWTH_BANDS = (
    "Sword Band", "Soldier Band", "Fighter Band", "Archer Band", "Knight Band",
    "Paladin Band", "Pegasus Band", "Wyvern Band", "Mage Band", "Priest Band",
    "Thief Band",
)
RANDOM_WEAPON_FAMILIES = (
    ("Iron Sword", "Steel Sword", "Silver Sword"),
    ("Iron Lance", "Steel Lance", "Silver Lance"),
    ("Iron Axe", "Steel Axe", "Silver Axe"),
    ("Iron Bow", "Steel Bow", "Silver Bow"),
    ("Fire", "Elfire", "Bolganone"),
    ("Thunder", "Elthunder", "Thoron"),
    ("Wind", "Elwind", "Tornado"),
    ("Heal", "Mend", "Recover"),
)

# Every seed receives this practical baseline, then fills its remaining slots
# by drawing independently from the full common pool below.
GUARANTEED_COMMON_FILLERS = (
    "Iron Sword", "Iron Lance", "Iron Axe", "Iron Bow",
    "Fire", "Thunder", "Wind", "Heal",
    "Javelin", "Hand Axe", "Short Spear", "Short Axe",
)
COMMON_FILLER_REWARDS = (
    "Iron Sword", "Iron Lance", "Iron Axe", "Iron Bow",
    "Steel Sword", "Steel Lance", "Steel Axe", "Steel Bow",
    "Fire", "Thunder", "Wind", "Heal", "Mend",
    "Javelin", "Spear", "Short Spear",
    "Hand Axe", "Tomahawk", "Short Axe",
    "Physic", "Restore", "Chest Key", "Door Key", "Vulnerary",
    "Pure Water", "Antitoxin", "Torch", "Elixir",
)

SKILL_SCROLL_POOL = tuple(name for name in SKILL_SCROLL_REWARDS if name != "Occult Scroll")
SKILL_SCROLL_POOL += ("Occult Scroll", "Occult Scroll")

# The shortened Chapter 17 goal is intended as a fast, high-powered campaign.
# Any slots left after its guaranteed rewards draw only from this stronger set.
CHAPTER_17_FUN_FILLERS = (
    "Silver Sword", "Silver Lance", "Silver Axe", "Silver Bow",
    "Elfire", "Bolganone", "Elwind", "Tornado", "Elthunder", "Thoron",
    "Mend", "Recover", "Physic", "Spear", "Tomahawk", "Elixir",
    "Master Seal", "Laguz Stone",
)


def build_reward_pool(world) -> list[str]:
    from .data import BONUS_CHAPTERS, PHYSICAL_REWARD_SITES, RECRUITMENTS

    pool = list(BASE_REWARD_POOL)
    if not world.options.progressive_weapon_ranks.value:
        pool = [name for name in pool if name != "Progressive Weapon Rank"]
    pool += ["Ike's Promotion", "Assassin Promotion"]
    if world.options.growth_bands.value:
        pool += list(GROWTH_BANDS)
    if world.options.skill_scrolls.value:
        pool += list(SKILL_SCROLL_POOL)
    for family in RANDOM_WEAPON_FAMILIES:
        pool += world.random.sample(family, 2)
    target = (
        len(CAMPAIGN_STAGES)
        + len(BONUS_CHAPTERS)
        + len(PHYSICAL_REWARD_SITES)
        + len(RECRUITMENTS)
    )
    chapter_17_goal = world.options.goal.current_key == "chapter_17"
    guaranteed = () if chapter_17_goal else GUARANTEED_COMMON_FILLERS
    filler_rewards = CHAPTER_17_FUN_FILLERS if chapter_17_goal else COMMON_FILLER_REWARDS
    pool += list(guaranteed)
    pool += [
        world.random.choice(filler_rewards)
        for _ in range(target - len(pool))
    ]
    assert len(pool) == target
    return pool


# Stable minimum inventory used by docs/tests; seed-selected weapons and filler
# are added by build_reward_pool.
REWARD_POOL = (
    tuple(BASE_REWARD_POOL)
    + ("Ike's Promotion", "Assassin Promotion")
    + GROWTH_BANDS
    + SKILL_SCROLL_POOL
)
REWARD_POOL_COUNTS = Counter(REWARD_POOL)


def create_item(world, name: str) -> FE9Item:
    if name in REWARD_CLASSIFICATIONS:
        return FE9Item(name, REWARD_CLASSIFICATIONS[name], ITEM_NAME_TO_ID[name], world.player)
    if name in COMPLETION_ITEMS or name in EXTRA_COMPLETION_ITEMS:
        return FE9Item(name, ItemClassification.progression, ITEM_NAME_TO_ID[name], world.player)
    raise KeyError(name)


def create_items(world) -> None:
    world.multiworld.itempool += [world.create_item(name) for name in build_reward_pool(world)]
