"""Player options for the automated campaign integration."""

from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Toggle


class CampaignDifficulty(Choice):
    """Optional seed-level difficulty override, including FE9's hidden mode."""

    display_name = "Campaign Difficulty"
    option_game_choice = 0
    option_normal = 1
    option_hard = 2
    option_maniac = 3
    option_easy = 4
    default = 0


class Goal(Choice):
    """Select the campaign milestone that reports Archipelago completion."""

    display_name = "Goal"
    option_endgame = 0
    option_chapter_17 = 1
    default = 0


class RandomizeEnemyClasses(Toggle):
    display_name = "Randomize Enemy Classes"
    default = 1


class RandomizePlayableClasses(Toggle):
    """Randomize playable units except Ike and Volke, whose AP promotions remain fixed."""

    display_name = "Randomize Playable Unit Classes"
    default = 0


class GrowthRandomization(Choice):
    """Optional randomization mode for playable-unit stat growth rates."""

    display_name = "Playable Unit Growth Randomization"
    option_vanilla = 0
    option_redistribute = 1
    option_delta = 2
    option_full = 3
    default = 0


class RandomizeChapterRewards(Toggle):
    display_name = "Randomize Chapter Rewards"
    default = 1


class RandomizeShops(Toggle):
    display_name = "Randomize Shops"
    default = 1


class ProgressiveWeaponRanks(Toggle):
    display_name = "Progressive Weapon Ranks"
    default = 1


class GrowthBands(Toggle):
    display_name = "Growth Bands"
    default = 1


class SkillScrolls(Toggle):
    display_name = "Skill Scrolls"
    default = 1


class RemoveAshnardBlessing(Toggle):
    display_name = "Remove Ashnard Blessed Armor"
    default = 0


@dataclass
class FE9Options(PerGameCommonOptions):
    campaign_difficulty: CampaignDifficulty
    goal: Goal
    randomize_enemy_classes: RandomizeEnemyClasses
    randomize_playable_classes: RandomizePlayableClasses
    growth_randomization: GrowthRandomization
    randomize_chapter_rewards: RandomizeChapterRewards
    randomize_shops: RandomizeShops
    progressive_weapon_ranks: ProgressiveWeaponRanks
    growth_bands: GrowthBands
    skill_scrolls: SkillScrolls
    remove_ashnard_blessing: RemoveAshnardBlessing
