"""Archipelago generator implementation."""

import json
import os
import hashlib
import zipfile
from collections.abc import Mapping
from typing import Any

from BaseClasses import Region, Tutorial
from worlds.AutoWorld import WebWorld, World
from worlds.Files import APPlayerContainer
from worlds.generic.Rules import add_item_rule

from .data import (
    BONUS_CHAPTERS,
    CAMPAIGN_STAGES,
    CHAPTERS,
    CHAPTER_17_EXTRA_STAGES,
    GAME_NAME,
    PATCH_PROTOCOL,
    PHYSICAL_REWARD_SITES,
    RECRUITMENTS,
    bonus_location,
    clear_location,
    completion_item,
    physical_location,
    recruitment_location,
    start_location,
)
from .items import FE9Item, ITEM_NAME_TO_ID, create_item, create_items
from .locations import LOCATION_NAME_GROUPS, LOCATION_NAME_TO_ID, create_locations
from .options import FE9Options


class FE9WebWorld(WebWorld):
    game = GAME_NAME
    theme = "stone"
    tutorials = [Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up Fire Emblem: Path of Radiance for Archipelago.",
        "English",
        "setup_en.md",
        "setup/en",
        ["ConfusedEvil"],
    )]


class FE9Container(APPlayerContainer):
    game = GAME_NAME
    patch_file_ending = ".apfe9"

    def __init__(self, *args, client_data: dict[str, Any] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.client_data = client_data or {}

    def write_contents(self, opened_zipfile: zipfile.ZipFile) -> None:
        super().write_contents(opened_zipfile)
        opened_zipfile.writestr("client.json", json.dumps(self.client_data, indent=2, sort_keys=True))


class FireEmblemPathOfRadianceWorld(World):
    """Campaign milestone randomizer for the North American GameCube release."""

    game = GAME_NAME
    web = FE9WebWorld()
    options_dataclass = FE9Options
    options: FE9Options
    item_name_to_id = ITEM_NAME_TO_ID
    location_name_to_id = LOCATION_NAME_TO_ID
    location_name_groups = LOCATION_NAME_GROUPS
    origin_region_name = "Menu"
    topology_present = True
    # Every location exists for every option combination, so Universal Tracker
    # can reconstruct the world directly from the room's data package.
    ut_can_gen_without_yaml = True
    required_client_version = (0, 6, 7)

    def create_regions(self) -> None:
        self.multiworld.regions.append(Region("Menu", self.player, self.multiworld))
        for chapter in CAMPAIGN_STAGES:
            self.multiworld.regions.append(Region(chapter.display_name, self.player, self.multiworld))

        self.get_region("Menu").connect(self.get_region(CAMPAIGN_STAGES[0].display_name), "Begin Campaign")
        for previous, current in zip(CAMPAIGN_STAGES, CAMPAIGN_STAGES[1:]):
            required_items = [completion_item(previous)]
            if current == CHAPTERS[18]:
                required_items.append("Ike's Promotion")
            if current == CHAPTERS[-1]:
                required_items.append("Ragnell")
            self.get_region(previous.display_name).connect(
                self.get_region(current.display_name),
                f"Advance to {current.display_name}",
                lambda state, required=tuple(required_items): all(
                    state.has(item, self.player) for item in required
                ),
            )
        create_locations(self)

    def create_items(self) -> None:
        create_items(self)

    def create_item(self, name: str) -> FE9Item:
        return create_item(self, name)

    def get_filler_item_name(self) -> str:
        return "Iron Sword"

    def set_rules(self) -> None:
        protected = {"Ike's Promotion", "Ragnell", "Assassin Promotion"}
        for chapter, kind, number in PHYSICAL_REWARD_SITES:
            add_item_rule(
                self.get_location(physical_location(chapter, kind, number)),
                lambda item, blocked=protected: item.name not in blocked,
            )
        if self.options.goal.current_key == "chapter_17":
            self.multiworld.completion_condition[self.player] = (
                lambda state: state.has(
                    completion_item(CHAPTER_17_EXTRA_STAGES[-1]), self.player
                )
            )
        else:
            self.multiworld.completion_condition[self.player] = (
                lambda state: state.has(completion_item(CHAPTERS[-1]), self.player)
                and state.has("Ragnell", self.player)
            )

    def fill_slot_data(self) -> Mapping[str, Any]:
        return {
            "protocol": PATCH_PROTOCOL,
            "disc_id": "GFEE01",
            "chapters": [chapter.map_name for chapter in CAMPAIGN_STAGES],
            "campaign_difficulty": self.options.campaign_difficulty.current_key,
            "goal": self.options.goal.current_key,
            "randomize_enemy_classes": bool(self.options.randomize_enemy_classes.value),
            "randomize_playable_classes": bool(
                self.options.randomize_playable_classes.value
            ),
            "growth_randomization": self.options.growth_randomization.current_key,
            "randomize_chapter_rewards": bool(self.options.randomize_chapter_rewards.value),
            "randomize_shops": bool(self.options.randomize_shops.value),
            "progressive_weapon_ranks": bool(self.options.progressive_weapon_ranks.value),
            "growth_bands": bool(self.options.growth_bands.value),
            "skill_scrolls": bool(self.options.skill_scrolls.value),
            "remove_ashnard_blessing": bool(self.options.remove_ashnard_blessing.value),
        }

    def generate_output(self, output_directory: str) -> None:
        seed_token = hashlib.sha256(
            f"{self.multiworld.seed_name}:{self.player_name}".encode("utf-8")
        ).hexdigest()[:12].upper()
        randomizer_seed = hashlib.sha256(
            f"FE9AP:{self.multiworld.seed_name}:{self.player_name}".encode("utf-8")
        ).hexdigest()
        selected_difficulty = self.options.campaign_difficulty.value
        forced_difficulty = {
            0: None,
            1: 0,
            2: 1,
            3: 2,
            4: 3,
        }[selected_difficulty]
        payload = {
            "protocol": PATCH_PROTOCOL,
            "seed": self.multiworld.seed_name,
            "seed_token": seed_token,
            "slot": self.player,
            "slot_name": self.player_name,
            "disc_id": "GFEE01",
            "base_crc32": "F24CB38A",
            "rom_title": f"FE9 ARCHIPELAGO {seed_token}",
            "randomizer_seed": randomizer_seed,
            "campaign_difficulty": self.options.campaign_difficulty.current_key,
            "forced_difficulty": forced_difficulty,
            "goal": self.options.goal.current_key,
            "randomization": {
                "playable_classes": bool(
                    self.options.randomize_playable_classes.value
                ),
                "growths": self.options.growth_randomization.current_key,
                "enemy_classes": bool(self.options.randomize_enemy_classes.value),
                "enemy_weapon_compatibility": bool(
                    self.options.randomize_enemy_classes.value
                ),
                "chapter_rewards": bool(self.options.randomize_chapter_rewards.value),
                "weapon_and_item_shops": bool(self.options.randomize_shops.value),
                "remove_ashnard_blessing": bool(
                    self.options.remove_ashnard_blessing.value
                ),
            },
            "immersive_features": {
                "party_weapon_rank_stages": (
                    ["E", "D", "C", "B", "A", "S"]
                    if self.options.progressive_weapon_ranks.value
                    else []
                ),
                "growth_bands": bool(self.options.growth_bands.value),
                "skill_scrolls": bool(self.options.skill_scrolls.value),
                "early_ap_convoy_delivery": True,
                "ike_to_convoy_command": True,
                "native_ap_receive_hook": True,
                "native_ap_check_popups": True,
                "native_ike_promotion_item": True,
                "early_game_convoy": True,
                "all_playthrough_unlocks": True,
                "free_growth_bands_removed": True,
                "incoming_items_begin_at_chapter": 1,
                "vanilla_ragnell_removed": True,
                "vanilla_ashera_staff_removed": True,
            },
            "chapter_checks": [
                {
                    "map": chapter.map_name,
                    **(
                        {"chapter_17_part": part_index - 16}
                        if 17 <= part_index <= 20
                        else {}
                    ),
                    "start_location": self.location_name_to_id[start_location(chapter)],
                    "clear_location": self.location_name_to_id[clear_location(chapter)],
                    **(
                        {"bonus_location": self.location_name_to_id[bonus_location(chapter)]}
                        if chapter in BONUS_CHAPTERS
                        else {}
                    ),
                }
                for part_index, chapter in enumerate(CAMPAIGN_STAGES)
            ],
            "physical_checks": [
                {
                    "marker": index,
                    "map": chapter.map_name,
                    "kind": kind.lower(),
                    "number": number,
                    "location": self.location_name_to_id[
                        physical_location(chapter, kind, number)
                    ],
                }
                for index, (chapter, kind, number) in enumerate(PHYSICAL_REWARD_SITES)
            ],
            "recruitment_checks": [
                {
                    "map": CHAPTERS[recruitment.chapter_index].map_name,
                    "character": recruitment.character,
                    "pid": recruitment.pid,
                    "location": self.location_name_to_id[
                        recruitment_location(recruitment)
                    ],
                }
                for recruitment in RECRUITMENTS
            ],
        }
        output_path = os.path.join(
            output_directory,
            f"{self.multiworld.get_out_file_name_base(self.player)}{FE9Container.patch_file_ending}",
        )
        FE9Container(
            path=output_path,
            player=self.player,
            player_name=self.player_name,
            client_data=payload,
        ).write()
