"""Automated campaign-clear locations."""

from BaseClasses import Location

from .data import (
    BONUS_CHAPTERS,
    CAMPAIGN_STAGES,
    CHAPTERS,
    CHAPTER_17_EXTRA_STAGES,
    GAME_NAME,
    LOCATION_ID_BASE,
    PHYSICAL_REWARD_SITES,
    RECRUITMENTS,
    bonus_location,
    clear_location,
    physical_location,
    recruitment_location,
    start_location,
)


class FE9Location(Location):
    game = GAME_NAME


LOCATION_NAME_TO_ID: dict[str, int] = {}
for index, chapter in enumerate(CHAPTERS):
    LOCATION_NAME_TO_ID[start_location(chapter)] = LOCATION_ID_BASE + index * 2
    LOCATION_NAME_TO_ID[clear_location(chapter)] = LOCATION_ID_BASE + index * 2 + 1
for index, chapter in enumerate(BONUS_CHAPTERS):
    LOCATION_NAME_TO_ID[bonus_location(chapter)] = LOCATION_ID_BASE + len(CHAPTERS) * 2 + index
for index, (chapter, kind, number) in enumerate(PHYSICAL_REWARD_SITES):
    LOCATION_NAME_TO_ID[physical_location(chapter, kind, number)] = (
        LOCATION_ID_BASE + len(CHAPTERS) * 2 + len(BONUS_CHAPTERS) + index
    )
for index, recruitment in enumerate(RECRUITMENTS):
    LOCATION_NAME_TO_ID[recruitment_location(recruitment)] = (
        LOCATION_ID_BASE
        + len(CHAPTERS) * 2
        + len(BONUS_CHAPTERS)
        + len(PHYSICAL_REWARD_SITES)
        + index
    )
# Preserve all established IDs above, then append the six Day Breaks part
# start/clear locations introduced by protocol 11.
_legacy_location_count = len(LOCATION_NAME_TO_ID)
for index, chapter in enumerate(CHAPTER_17_EXTRA_STAGES):
    LOCATION_NAME_TO_ID[start_location(chapter)] = (
        LOCATION_ID_BASE + _legacy_location_count + index * 2
    )
    LOCATION_NAME_TO_ID[clear_location(chapter)] = (
        LOCATION_ID_BASE + _legacy_location_count + index * 2 + 1
    )


# Published through Archipelago's data package so Universal Tracker can show
# all chapter-local checks, including both Chapter 1 villages.
LOCATION_NAME_GROUPS: dict[str, set[str]] = {}
for chapter in CAMPAIGN_STAGES:
    names = {start_location(chapter), clear_location(chapter)}
    if chapter in BONUS_CHAPTERS:
        names.add(bonus_location(chapter))
    names.update(
        physical_location(site_chapter, kind, number)
        for site_chapter, kind, number in PHYSICAL_REWARD_SITES
        if site_chapter == chapter
    )
    names.update(
        recruitment_location(recruitment)
        for recruitment in RECRUITMENTS
        if CHAPTERS[recruitment.chapter_index] == chapter
    )
    LOCATION_NAME_GROUPS[chapter.display_name] = names
LOCATION_NAME_GROUPS["Villages"] = {
    physical_location(chapter, kind, number)
    for chapter, kind, number in PHYSICAL_REWARD_SITES
    if kind == "Village"
}
LOCATION_NAME_GROUPS["Chests"] = {
    physical_location(chapter, kind, number)
    for chapter, kind, number in PHYSICAL_REWARD_SITES
    if kind == "Chest"
}


def create_locations(world) -> None:
    for chapter_index, chapter in enumerate(CAMPAIGN_STAGES):
        region = world.get_region(chapter.display_name)
        region.add_locations(
            {
                start_location(chapter): LOCATION_NAME_TO_ID[start_location(chapter)],
                clear_location(chapter): LOCATION_NAME_TO_ID[clear_location(chapter)],
            },
            FE9Location,
        )
        if chapter in BONUS_CHAPTERS:
            region.add_locations(
                {bonus_location(chapter): LOCATION_NAME_TO_ID[bonus_location(chapter)]},
                FE9Location,
            )
        physical = {
            physical_location(site_chapter, kind, number):
                LOCATION_NAME_TO_ID[physical_location(site_chapter, kind, number)]
            for site_chapter, kind, number in PHYSICAL_REWARD_SITES
            if site_chapter == chapter
        }
        if physical:
            region.add_locations(physical, FE9Location)
        recruitments = {
            recruitment_location(recruitment):
                LOCATION_NAME_TO_ID[recruitment_location(recruitment)]
            for recruitment in RECRUITMENTS
            if CHAPTERS[recruitment.chapter_index] == chapter
        }
        if recruitments:
            region.add_locations(recruitments, FE9Location)
        world.get_location(clear_location(chapter)).place_locked_item(
            world.create_item(f"{chapter.display_name} Complete")
        )
