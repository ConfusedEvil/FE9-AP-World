from collections import Counter

from BaseClasses import CollectionState
from test.bases import WorldTestBase

from worlds.fe9.data import (
    BONUS_CHAPTERS,
    CAMPAIGN_STAGES,
    CHAPTERS,
    CHAPTER_17_EXTRA_STAGES,
    PHYSICAL_REWARD_SITES,
    RECRUITMENTS,
    clear_location,
    completion_item,
    physical_location,
    recruitment_location,
    start_location,
)
from worlds.fe9.items import (
    BASE_REWARD_POOL,
    CHAPTER_17_FUN_FILLERS,
    COMMON_FILLER_REWARDS,
    GOLD_VALUES,
    GUARANTEED_COMMON_FILLERS,
    GROWTH_BANDS,
    INVENTORY_REWARDS,
    ITEM_ID_BASE,
    ITEM_NAME_TO_ID,
    RANDOM_WEAPON_FAMILIES,
    REWARD_POOL_COUNTS,
    SKILL_SCROLL_POOL,
    SKILL_SCROLL_REWARDS,
)
from worlds.fe9.options import CampaignDifficulty, Goal
from worlds.fe9.locations import LOCATION_NAME_GROUPS


class TestFE9World(WorldTestBase):
    game = "Fire Emblem: Path of Radiance"

    def test_campaign_difficulty_includes_hidden_maniac(self):
        self.assertEqual(CampaignDifficulty.options["game_choice"], 0)
        self.assertEqual(CampaignDifficulty.options["normal"], 1)
        self.assertEqual(CampaignDifficulty.options["hard"], 2)
        self.assertEqual(CampaignDifficulty.options["maniac"], 3)
        self.assertEqual(CampaignDifficulty.options["easy"], 4)

    def test_goal_options_include_chapter_17(self):
        self.assertEqual(Goal.options["endgame"], 0)
        self.assertEqual(Goal.options["chapter_17"], 1)

    def test_universal_tracker_groups_include_both_chapter_one_villages(self):
        expected = {
            physical_location(CHAPTERS[1], "Village", 1),
            physical_location(CHAPTERS[1], "Village", 2),
        }
        self.assertTrue(expected <= LOCATION_NAME_GROUPS[CHAPTERS[1].display_name])
        self.assertTrue(expected <= LOCATION_NAME_GROUPS["Villages"])

    def test_new_randomizer_options_are_exported_to_slot_data(self):
        slot_data = self.world.fill_slot_data()
        self.assertFalse(slot_data["randomize_playable_classes"])
        self.assertEqual(slot_data["growth_randomization"], "vanilla")

    def test_location_and_item_counts(self):
        self.assertEqual(
            len(self.world.get_locations()),
            len(CAMPAIGN_STAGES) * 2
            + len(BONUS_CHAPTERS)
            + len(PHYSICAL_REWARD_SITES)
            + len(RECRUITMENTS),
        )
        self.assertEqual(
            len(self.multiworld.itempool),
            len(CAMPAIGN_STAGES)
            + len(BONUS_CHAPTERS)
            + len(PHYSICAL_REWARD_SITES)
            + len(RECRUITMENTS),
        )
        self.assertEqual(
            sum(location.item is not None for location in self.world.get_locations()),
            len(CAMPAIGN_STAGES),
        )

    def test_campaign_is_sequential(self):
        state = CollectionState(self.multiworld)
        self.assertTrue(state.can_reach(start_location(CHAPTERS[0]), "Location", self.player))
        self.assertFalse(state.can_reach(start_location(CHAPTERS[1]), "Location", self.player))
        state.collect(self.world.create_item(completion_item(CHAPTERS[0])), True)
        self.assertTrue(state.can_reach(clear_location(CHAPTERS[1]), "Location", self.player))

    def test_victory_requires_endgame_clear(self):
        state = CollectionState(self.multiworld)
        for chapter in CHAPTERS[:-1]:
            state.collect(self.world.create_item(completion_item(chapter)), True)
        self.assertFalse(self.multiworld.completion_condition[self.player](state))
        state.collect(self.world.create_item(completion_item(CHAPTERS[-1])), True)
        self.assertFalse(self.multiworld.completion_condition[self.player](state))
        state.collect(self.world.create_item("Ragnell"), True)
        self.assertTrue(self.multiworld.completion_condition[self.player](state))

    def test_ike_promotion_gates_chapter_18(self):
        state = CollectionState(self.multiworld)
        for chapter in CAMPAIGN_STAGES[:21]:
            state.collect(self.world.create_item(completion_item(chapter)), True)
        self.assertFalse(state.can_reach(start_location(CHAPTERS[18]), "Location", self.player))
        state.collect(self.world.create_item("Ike's Promotion"), True)
        self.assertTrue(state.can_reach(start_location(CHAPTERS[18]), "Location", self.player))

    def test_required_promotions_and_ragnell_are_not_physical_checks(self):
        for chapter, kind, number in PHYSICAL_REWARD_SITES:
            location = self.world.get_location(physical_location(chapter, kind, number))
            for name in ("Ike's Promotion", "Ragnell", "Assassin Promotion"):
                self.assertFalse(location.item_rule(self.world.create_item(name)))

    def test_only_manual_recruitments_are_locations(self):
        expected = {
            "Ilyana", "Marcia", "Volke", "Kieran", "Brom", "Nephenee",
            "Zihark", "Sothe", "Jill", "Astrid", "Gatrie", "Makalov",
            "Stefan", "Devdan", "Reyson", "Shinon", "Calill", "Tauroneo",
            "Haar", "Largo",
        }
        self.assertEqual({entry.character for entry in RECRUITMENTS}, expected)
        for entry in RECRUITMENTS:
            self.assertIsNotNone(self.world.get_location(recruitment_location(entry)))
        automatic = {
            "Ike", "Titania", "Oscar", "Boyd", "Rhys", "Soren", "Mia",
            "Mist", "Rolf", "Lethe", "Mordecai", "Tormod", "Muarim",
            "Tanith", "Janaff", "Ulki", "Ranulf", "Bastian", "Lucia",
            "Geoffrey", "Elincia", "Ena", "Nasir",
        }
        self.assertTrue(automatic.isdisjoint(expected))

    def test_each_basic_weapon_family_contributes_two_distinct_items(self):
        # Inspect the fixed 16-entry family-selection segment itself; later
        # common fillers may add another item from the same family.
        pool_names = [item.name for item in self.multiworld.itempool]
        family_start = (
            len(BASE_REWARD_POOL) + 2 + len(GROWTH_BANDS) + len(SKILL_SCROLL_POOL)
        )
        selected_family_names = pool_names[family_start:family_start + 16]
        for family in RANDOM_WEAPON_FAMILIES:
            selected = [name for name in family if name in selected_family_names]
            self.assertEqual(len(selected), 2)

    def test_common_items_replace_random_gold_fillers(self):
        pool_names = [item.name for item in self.multiworld.itempool]
        counts = Counter(pool_names)
        self.assertEqual(
            sum(counts[name] for name in GOLD_VALUES),
            5,
        )
        for name in GUARANTEED_COMMON_FILLERS:
            self.assertGreaterEqual(counts[name], 1)
        fixed_count = (
            len(BASE_REWARD_POOL) + 2 + len(GROWTH_BANDS)
            + len(SKILL_SCROLL_POOL) + len(RANDOM_WEAPON_FAMILIES) * 2
        )
        filler_count = len(self.multiworld.itempool) - fixed_count
        fillers = pool_names[-filler_count:]
        self.assertEqual(
            fillers[:len(GUARANTEED_COMMON_FILLERS)],
            list(GUARANTEED_COMMON_FILLERS),
        )
        self.assertTrue(all(name in COMMON_FILLER_REWARDS for name in fillers))

    def test_native_reward_pool_contains_fe8_style_upgrades(self):
        generated_counts = Counter(item.name for item in self.multiworld.itempool)
        self.assertEqual(generated_counts["Ike's Promotion"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Master Seal"], 2)
        self.assertEqual(REWARD_POOL_COUNTS["Progressive Weapon Rank"], 5)
        self.assertEqual(REWARD_POOL_COUNTS["Boots"], 2)
        self.assertEqual(REWARD_POOL_COUNTS["Ragnell"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Seraph Robe"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Wishblade"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Urvan"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Double Bow"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Ashera Staff"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Brave Sword"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Brave Lance"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Brave Axe"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Brave Bow"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Silver Card"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["10,000 Gold"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Physic"], 2)
        self.assertEqual(REWARD_POOL_COUNTS["Ike's Promotion"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Assassin Promotion"], 1)
        self.assertEqual(REWARD_POOL_COUNTS["Occult Scroll"], 2)
        for name in SKILL_SCROLL_REWARDS:
            if name != "Occult Scroll":
                self.assertEqual(REWARD_POOL_COUNTS[name], 1)
        self.assertEqual(sum(REWARD_POOL_COUNTS[name] for name in (
            "Sword Band", "Soldier Band", "Fighter Band", "Archer Band", "Knight Band",
            "Paladin Band", "Pegasus Band", "Wyvern Band", "Mage Band", "Priest Band",
            "Thief Band",
        )), 11)

    def test_original_item_ids_remain_stable(self):
        self.assertEqual(ITEM_NAME_TO_ID["1,000 Gold"], ITEM_ID_BASE)
        self.assertEqual(
            ITEM_NAME_TO_ID[completion_item(CHAPTERS[0])], ITEM_ID_BASE + 3
        )
        self.assertEqual(ITEM_NAME_TO_ID["Ragnell"], ITEM_ID_BASE + 34)
        self.assertEqual(ITEM_NAME_TO_ID["Ashera Staff"], ITEM_ID_BASE + 56)
        self.assertEqual(ITEM_NAME_TO_ID["Brave Lance"], ITEM_ID_BASE + 57)
        self.assertEqual(ITEM_NAME_TO_ID["Silver Card"], ITEM_ID_BASE + 60)
        self.assertEqual(ITEM_NAME_TO_ID["10,000 Gold"], ITEM_ID_BASE + 61)

    def test_new_native_reward_definitions(self):
        self.assertEqual(GOLD_VALUES["10,000 Gold"], 10_000)
        self.assertEqual(INVENTORY_REWARDS["Brave Lance"].pointer, 0x80933C98)
        self.assertEqual(INVENTORY_REWARDS["Brave Axe"].pointer, 0x80934040)
        self.assertEqual(INVENTORY_REWARDS["Brave Bow"].pointer, 0x809344C0)
        self.assertEqual(INVENTORY_REWARDS["Silver Card"].pointer, 0x80935F78)
        self.assertEqual(INVENTORY_REWARDS["Javelin"].pointer, 0x80933D70)
        self.assertEqual(INVENTORY_REWARDS["Hand Axe"].pointer, 0x809341A8)
        self.assertEqual(INVENTORY_REWARDS["Short Spear"].uses, 15)
        self.assertEqual(INVENTORY_REWARDS["Short Axe"].uses, 15)
        self.assertEqual(INVENTORY_REWARDS["Ragnell"].uses, 20)
        self.assertEqual(INVENTORY_REWARDS["Occult Scroll"].item_index, 155)
        self.assertEqual(INVENTORY_REWARDS["Paragon"].item_index, 153)
        self.assertEqual(INVENTORY_REWARDS["Renewal"].item_index, 182)


class TestFE9Chapter17Goal(WorldTestBase):
    game = "Fire Emblem: Path of Radiance"
    options = {"goal": "chapter_17"}

    def test_chapter_17_part_4_is_the_completion_condition(self):
        state = CollectionState(self.multiworld)
        self.assertFalse(self.multiworld.completion_condition[self.player](state))
        state.collect(
            self.world.create_item(completion_item(CHAPTER_17_EXTRA_STAGES[-1])), True
        )
        self.assertTrue(self.multiworld.completion_condition[self.player](state))

    def test_short_goal_uses_only_strong_random_fillers(self):
        fixed_count = (
            len(BASE_REWARD_POOL) + 2 + len(GROWTH_BANDS)
            + len(SKILL_SCROLL_POOL) + len(RANDOM_WEAPON_FAMILIES) * 2
        )
        fillers = [item.name for item in self.multiworld.itempool][fixed_count:]
        self.assertTrue(fillers)
        self.assertTrue(all(name in CHAPTER_17_FUN_FILLERS for name in fillers))


class TestFE9OptionalRewardGroupsOff(WorldTestBase):
    game = "Fire Emblem: Path of Radiance"
    options = {
        "progressive_weapon_ranks": False,
        "growth_bands": False,
        "skill_scrolls": False,
    }

    def test_disabled_reward_groups_are_replaced_with_filler(self):
        names = [item.name for item in self.multiworld.itempool]
        self.assertNotIn("Progressive Weapon Rank", names)
        self.assertTrue(set(GROWTH_BANDS).isdisjoint(names))
        self.assertTrue(set(SKILL_SCROLL_REWARDS).isdisjoint(names))
        self.assertEqual(len(names), 122)


class TestFE9PlayableRandomizationOptions(WorldTestBase):
    game = "Fire Emblem: Path of Radiance"
    options = {
        "randomize_playable_classes": True,
        "growth_randomization": "redistribute",
    }

    def test_playable_class_and_growth_options_are_enabled(self):
        slot_data = self.world.fill_slot_data()
        self.assertTrue(slot_data["randomize_playable_classes"])
        self.assertEqual(slot_data["growth_randomization"], "redistribute")
