"""Stable game data shared by generation and the Dolphin client."""

from dataclasses import dataclass

GAME_NAME = "Fire Emblem: Path of Radiance"
GAME_ID = b"GFEE01"
PATCH_PROTOCOL = 13
SUPPORTED_PATCH_PROTOCOLS = frozenset((4, 5, 6, 7, 8, 9, 10, 11, 12, PATCH_PROTOCOL))
ITEM_ID_BASE = 0xFE_8000
LOCATION_ID_BASE = 0xFE_9000


@dataclass(frozen=True)
class Chapter:
    key: str
    title: str
    map_name: str

    @property
    def display_name(self) -> str:
        return f"{self.key}: {self.title}"


@dataclass(frozen=True)
class Recruitment:
    """One optional/manual playable-character recruitment check."""

    chapter_index: int
    character: str
    pid: str


CHAPTERS = (
    Chapter("Prologue", "Mercenaries", "bmap01"),
    Chapter("Chapter 1", "The Battle Begins", "bmap02"),
    Chapter("Chapter 2", "Rescue", "bmap03"),
    Chapter("Chapter 3", "Pirates Aground", "bmap04"),
    Chapter("Chapter 4", "Roadside Battle", "bmap05"),
    Chapter("Chapter 5", "Flight!", "bmap06"),
    Chapter("Chapter 6", "A Brief Diversion", "bmap07"),
    Chapter("Chapter 7", "Shades of Evil", "bmap08"),
    Chapter("Chapter 8", "Despair and Hope", "bmap09"),
    Chapter("Chapter 9", "Gallia", "bmap10"),
    Chapter("Chapter 10", "Prisoner Release", "bmap11"),
    Chapter("Chapter 11", "Blood Runs Red", "bmap12"),
    Chapter("Chapter 12", "A Strange Land", "bmap13"),
    Chapter("Chapter 13", "A Guiding Wind", "bmap14"),
    Chapter("Chapter 14", "Training", "bmap15"),
    Chapter("Chapter 15", "The Feral Frontier", "bmap16"),
    Chapter("Chapter 16", "The Atonement", "bmap17"),
    Chapter("Chapter 17", "Day Breaks", "bmap18"),
    Chapter("Chapter 18", "Crimea Marches", "bmap19"),
    Chapter("Chapter 19", "Entrusted", "bmap20"),
    Chapter("Chapter 20", "Defending Talrega", "bmap21"),
    Chapter("Chapter 21", "Without a King", "bmap22"),
    Chapter("Chapter 22", "Solo", "bmap23"),
    Chapter("Chapter 23", "The Great Bridge", "bmap24"),
    Chapter("Chapter 24", "Battle Reunion", "bmap25"),
    Chapter("Chapter 25", "Strange Lands", "bmap26"),
    Chapter("Chapter 26", "Clash!", "bmap27"),
    Chapter("Chapter 27", "Moment of Fate", "bmap28"),
    Chapter("Chapter 27 BK", "The Black Knight", "bmap29"),
    Chapter("Chapter 28", "Twisted Tower", "bmap30"),
    Chapter("Endgame", "Repatriation", "bmap31"),
)

# FE9 keeps all four Day Breaks maps under bmap18, but records the completed
# sub-map in a separate campaign-state byte. Keep CHAPTERS as the legacy
# 31-map ABI (and therefore preserve every pre-0.8.2 network ID), while using
# these appended stage definitions for the three additional AP milestones.
CHAPTER_17_EXTRA_STAGES = (
    Chapter("Chapter 17-2", "Day Breaks (Part 2)", "bmap18"),
    Chapter("Chapter 17-3", "Day Breaks (Part 3)", "bmap18"),
    Chapter("Chapter 17-4", "Day Breaks (Part 4)", "bmap18"),
)
CAMPAIGN_STAGES = CHAPTERS[:18] + CHAPTER_17_EXTRA_STAGES + CHAPTERS[18:]


def legacy_chapter_index(stage_index: int) -> int:
    """Map a 34-stage campaign index back to CHAPTERS' stable map index."""
    if not 0 <= stage_index < len(CAMPAIGN_STAGES):
        raise ValueError(f"invalid campaign stage index: {stage_index}")
    if stage_index <= 17:
        return stage_index
    if stage_index <= 20:
        return 17
    return stage_index - len(CHAPTER_17_EXTRA_STAGES)

# Extra automatic network checks used to keep the expanded native reward pool
# one-for-one with randomized locations. Each fires alongside that map's Start
# check and therefore needs no additional in-game action from the player.
BONUS_CHAPTER_INDICES = (3, 7, 11, 15, 19, 23, 27, 30)
BONUS_CHAPTERS = tuple(CHAPTERS[index] for index in BONUS_CHAPTER_INDICES)


def clear_location(chapter: Chapter) -> str:
    return f"{chapter.display_name} - Clear"


def start_location(chapter: Chapter) -> str:
    return f"{chapter.display_name} - Start"


def bonus_location(chapter: Chapter) -> str:
    return f"{chapter.display_name} - Bonus"


# In script order. The hook marker is the tuple index, so this order is an ABI
# shared by Yune, the ISO hook, and the Dolphin client.
PHYSICAL_REWARD_SITE_COUNTS = (
    (1, "Village", 2),
    (3, "Village", 1),
    (7, "Chest", 3),
    (9, "Village", 2),
    (10, "Chest", 5),
    (11, "Village", 3),
    (13, "Chest", 7),
    (14, "Village", 3),
    (16, "Chest", 6),
    (18, "Chest", 3),
    (20, "Village", 2),
    (21, "Chest", 8),
    (22, "Chest", 6),
    (24, "Village", 2),
    (27, "Chest", 7),
)

PHYSICAL_REWARD_SITES = tuple(
    (CHAPTERS[chapter_index], kind, number)
    for chapter_index, kind, count in PHYSICAL_REWARD_SITE_COUNTS
    for number in range(1, count + 1)
)
assert len(PHYSICAL_REWARD_SITES) == 60


def physical_location(chapter: Chapter, kind: str, number: int) -> str:
    return f"{chapter.display_name} - {kind} {number}"


# These characters require a player action: a Talk command, hiring/Info choice,
# opening and preserving a prisoner, or Stefan's hidden tile. Story-automatic
# joins are intentionally absent. Gatrie and Shinon refer only to their later
# manual re-recruitments, not their automatic early-game service.
RECRUITMENTS = (
    Recruitment(8, "Ilyana", "PID_ELAICE"),
    Recruitment(9, "Marcia", "PID_MARCIA"),
    Recruitment(10, "Volke", "PID_VOKE"),
    Recruitment(10, "Kieran", "PID_KEVIN"),
    Recruitment(10, "Brom", "PID_CHAP"),
    Recruitment(10, "Nephenee", "PID_NEPENEE"),
    Recruitment(11, "Zihark", "PID_ZIHARK"),
    Recruitment(12, "Sothe", "PID_SOTHE"),
    Recruitment(12, "Jill", "PID_JILL"),
    Recruitment(13, "Astrid", "PID_STELLA"),
    Recruitment(13, "Gatrie", "PID_GATRIE"),
    Recruitment(14, "Makalov", "PID_MAKAROV"),
    Recruitment(15, "Stefan", "PID_SOANVALCKE"),
    Recruitment(16, "Devdan", "PID_DALAHOWE"),
    Recruitment(18, "Reyson", "PID_RIEUSION"),
    Recruitment(18, "Shinon", "PID_CHINON"),
    Recruitment(20, "Calill", "PID_CALILL"),
    Recruitment(21, "Tauroneo", "PID_TAURONEO"),
    Recruitment(23, "Haar", "PID_HAAR"),
    Recruitment(25, "Largo", "PID_LARGO"),
)
assert len(RECRUITMENTS) == 20


def recruitment_location(recruitment: Recruitment) -> str:
    chapter = CHAPTERS[recruitment.chapter_index]
    suffix = "Re-recruited" if recruitment.character in {"Gatrie", "Shinon"} else "Recruited"
    return f"{chapter.display_name} - {recruitment.character} {suffix}"


def boss_location(chapter: Chapter) -> str:
    """Legacy development name; no longer exposed as an AP location."""
    return f"{chapter.display_name} - Boss Defeated"


def completion_item(chapter: Chapter) -> str:
    return f"{chapter.display_name} Complete"
