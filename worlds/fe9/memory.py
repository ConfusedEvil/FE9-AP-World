"""Conservative Dolphin-memory inspection and campaign progress tracking."""

from collections.abc import Callable

from .data import (
    BONUS_CHAPTERS,
    CAMPAIGN_STAGES,
    CHAPTERS,
    GAME_ID,
    PHYSICAL_REWARD_SITES,
    RECRUITMENTS,
    bonus_location,
    clear_location,
    physical_location,
    recruitment_location,
    start_location,
)
from .locations import LOCATION_NAME_TO_ID

MEM1_START = 0x80000000
MEM1_SIZE = 0x01800000
CURRENT_MAP_NAME_ADDRESS = 0x80330C0C
CURRENT_MAP_NAME_SIZE = 8
CURRENT_TURN_ADDRESS = 0x8033071B
CHAPTER_17_PART_STATE_ADDRESS = 0x8033075C
GOLD_ADDRESS = 0x80330720
MAX_GOLD = 9_999_999
PLAYER_UNIT_ARRAY_ADDRESS = 0x802B14E4
PLAYER_UNIT_RECORD_SIZE = 0x280
PLAYER_UNIT_RECORD_COUNT = 159
UNIT_CHARACTER_POINTER_OFFSET = 0x188
UNIT_CLASS_POINTER_OFFSET = 0x18C
UNIT_FACTION_POINTER_OFFSET = 0x190
UNIT_INDEX_OFFSET = 0x198
UNIT_WEAPON_RANK_OFFSET = 0x20C
# FE9's active and non-deployed player factions in GFEE01.
PLAYER_FACTION_ADDRESSES = (0x802CA264, 0x802CA294)
IKE_UNIT_ADDRESS = PLAYER_UNIT_ARRAY_ADDRESS
IKE_RECORD_ADDRESS = IKE_UNIT_ADDRESS + UNIT_INDEX_OFFSET
IKE_RECORD_ID = 1
IKE_WEAPON_SLOT_ADDRESSES = tuple(0x802B16B0 + index * 8 for index in range(4))
IKE_ITEM_SLOT_ADDRESSES = tuple(0x802B16D0 + index * 8 for index in range(4))
CONVOY_SLOT_ADDRESSES = tuple(0x803200AC + index * 8 for index in range(200))
ITEM_TABLE_SEARCH_ADDRESS = 0x80500000
ITEM_TABLE_SEARCH_SIZE = 0x00600000
ITEM_TABLE_RECORD_SIZE = 0x48
ITEM_TABLE_RECORD_COUNT = 187
CLASS_TABLE_SEARCH_ADDRESS = 0x80500000
CLASS_TABLE_SEARCH_SIZE = 0x00600000
CLASS_TABLE_RECORD_SIZE = 0x64
UNIT_LEVEL_OFFSET = 0x19A
UNIT_EXPERIENCE_OFFSET = 0x19B
UNIT_MISC_ABILITY_OFFSET = 0x1BF
UNIT_WEAPON_SLOT_OFFSET = 0x1CC
UNIT_ITEM_SLOT_OFFSET = 0x1EC
AP_MARKER_ITEM_INDEX = 186

# FE9 uses cumulative weapon experience. These are the minimum values for
# D/C/B/A/S; the retail executable caps ordinary units at 0xFB.
PROGRESSIVE_WEAPON_RANK_THRESHOLDS = (0x01, 0x1F, 0x47, 0x79, 0xB5, 0xFB)


def find_loaded_chapter(read: Callable[[int, int], bytes]) -> int | None:
    """Return the campaign map in GFEE01's authoritative current-map buffer.

    Full-memory string scans are unsafe here: FE9 keeps multiple tables and
    stale script copies of ``bmapNN`` names in MEM1. The supported executable
    reads this fixed buffer from its map loader, chapter label, and battle UI.
    """
    raw_name = read(CURRENT_MAP_NAME_ADDRESS, CURRENT_MAP_NAME_SIZE)
    map_name = raw_name.split(b"\0", 1)[0]
    for index, chapter in enumerate(CHAPTERS):
        if map_name == chapter.map_name.encode("ascii"):
            if index == 17:
                # Complete18 writes 5/6/7 before loading Parts 2/3/4.
                part_state = read(CHAPTER_17_PART_STATE_ADDRESS, 1)
                if len(part_state) != 1:
                    raise RuntimeError("could not read FE9 Chapter 17 part state")
                return 17 + {5: 1, 6: 2, 7: 3}.get(part_state[0], 0)
            return index + (3 if index > 17 else 0)
    return None


def read_current_turn(read: Callable[[int, int], bytes]) -> int:
    """Read FE9's one-byte battle turn counter."""
    raw = read(CURRENT_TURN_ADDRESS, 1)
    if len(raw) != 1:
        raise RuntimeError("could not read FE9's current turn")
    return raw[0]


class CampaignTracker:
    """Turn monotonic chapter observations into idempotent AP checks."""

    def __init__(self) -> None:
        self.highest_started = -1
        self.endgame_missing_observations = 0
        self.endgame_reported = False

    @staticmethod
    def completed_stage_checks(chapter) -> set[int]:
        """Return every check that becomes guaranteed when a map is cleared."""
        checks = {LOCATION_NAME_TO_ID[clear_location(chapter)]}
        checks.update(
            LOCATION_NAME_TO_ID[physical_location(site_chapter, kind, number)]
            for site_chapter, kind, number in PHYSICAL_REWARD_SITES
            if site_chapter == chapter
        )
        checks.update(
            LOCATION_NAME_TO_ID[recruitment_location(recruitment)]
            for recruitment in RECRUITMENTS
            if CHAPTERS[recruitment.chapter_index] == chapter
        )
        return checks

    def observe(self, chapter_index: int | None) -> set[int]:
        if chapter_index is None:
            if self.highest_started == len(CAMPAIGN_STAGES) - 1 and not self.endgame_reported:
                self.endgame_missing_observations += 1
                if self.endgame_missing_observations >= 3:
                    self.endgame_reported = True
                    return self.completed_stage_checks(CAMPAIGN_STAGES[-1])
            return set()
        if chapter_index < 0 or chapter_index >= len(CAMPAIGN_STAGES):
            raise ValueError(f"invalid chapter index: {chapter_index}")
        self.endgame_missing_observations = 0
        if chapter_index <= self.highest_started:
            return set()
        # Once attached to a campaign, accept only its direct successor. FE9
        # briefly writes later bmap names while loading some intermission/event
        # assets; treating those as real progression can falsely clear several
        # chapters at once. A fresh watcher may still attach to any save and
        # perform the intended catch-up below.
        if self.highest_started >= 0 and chapter_index != self.highest_started + 1:
            return set()

        newly_completed: set[int] = set()
        # A map is complete once a later map is observed. Include the previous
        # highest-started map; it was not complete when it was first seen.
        for index in range(max(0, self.highest_started), chapter_index):
            chapter = CAMPAIGN_STAGES[index]
            newly_completed.update(self.completed_stage_checks(chapter))
        for index in range(self.highest_started + 1, chapter_index + 1):
            chapter = CAMPAIGN_STAGES[index]
            newly_completed.add(LOCATION_NAME_TO_ID[start_location(chapter)])
            if chapter in BONUS_CHAPTERS:
                newly_completed.add(LOCATION_NAME_TO_ID[bonus_location(chapter)])
        self.highest_started = chapter_index
        return newly_completed


def validate_game(read: Callable[[int, int], bytes]) -> bool:
    return read(MEM1_START, len(GAME_ID)) == GAME_ID


def read_gold(read: Callable[[int, int], bytes]) -> int:
    return int.from_bytes(read(GOLD_ADDRESS, 4), "big")


def add_gold(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    amount: int,
) -> int:
    if amount < 0:
        raise ValueError("gold delivery must not be negative")
    current = read_gold(read)
    if current > MAX_GOLD:
        raise RuntimeError(f"refusing to modify implausible FE9 gold value {current}")
    updated = min(MAX_GOLD, current + amount)
    write(GOLD_ADDRESS, updated.to_bytes(4, "big"))
    return updated


def read_u32(read: Callable[[int, int], bytes], address: int) -> int:
    return int.from_bytes(read(address, 4), "big")


def _plausible_pointer(pointer: int) -> bool:
    return MEM1_START <= pointer < MEM1_START + MEM1_SIZE and pointer % 4 == 0


def _plausible_address(address: int) -> bool:
    """Return whether an arbitrary byte address is inside GameCube MEM1.

    FE9's structure pointers are word-aligned, but its PID/JID C strings are
    packed and commonly begin at unaligned addresses.  Treating string
    addresses as structure pointers silently discarded most live unit PIDs.
    """
    return MEM1_START <= address < MEM1_START + MEM1_SIZE


def find_item_table(read: Callable[[int, int], bytes]) -> int:
    """Find FE9's seed-dependent loaded ItemData table by its first records."""
    memory = read(ITEM_TABLE_SEARCH_ADDRESS, ITEM_TABLE_SEARCH_SIZE)
    if len(memory) != ITEM_TABLE_SEARCH_SIZE:
        raise RuntimeError("could not read FE9's loaded item-data search range")

    iron_identifier = b"IID_IRONSWORD\0"
    practice_identifier = b"IID_PRACTICESWORD\0"
    slim_identifier = b"IID_SLIMSWORD\0"
    identifier_offset = 0
    while (identifier_offset := memory.find(iron_identifier, identifier_offset)) >= 0:
        identifier_address = ITEM_TABLE_SEARCH_ADDRESS + identifier_offset
        reference = identifier_address.to_bytes(4, "big")
        reference_offset = 0
        while (reference_offset := memory.find(reference, reference_offset)) >= 0:
            candidate = ITEM_TABLE_SEARCH_ADDRESS + reference_offset
            second_offset = reference_offset + ITEM_TABLE_RECORD_SIZE
            third_offset = second_offset + ITEM_TABLE_RECORD_SIZE
            if third_offset + 4 <= len(memory):
                second_identifier = int.from_bytes(memory[second_offset:second_offset + 4], "big")
                third_identifier = int.from_bytes(memory[third_offset:third_offset + 4], "big")

                def identifier_matches(pointer: int, expected: bytes) -> bool:
                    offset = pointer - ITEM_TABLE_SEARCH_ADDRESS
                    return 0 <= offset <= len(memory) - len(expected) and memory[
                        offset:offset + len(expected)
                    ] == expected

                if (
                    candidate % 4 == 0
                    and identifier_matches(second_identifier, practice_identifier)
                    and identifier_matches(third_identifier, slim_identifier)
                ):
                    return candidate
            reference_offset += 1
        identifier_offset += 1
    raise RuntimeError("FE9's loaded item table is not available yet")


def item_pointer(item_table_address: int, item_index: int) -> int:
    if not _plausible_pointer(item_table_address):
        raise ValueError(f"invalid FE9 item-table address: {item_table_address:#x}")
    if not 0 <= item_index < ITEM_TABLE_RECORD_COUNT:
        raise ValueError(f"invalid FE9 item-table index: {item_index}")
    return item_table_address + item_index * ITEM_TABLE_RECORD_SIZE


def count_item_instances(
    read: Callable[[int, int], bytes], pointer: int
) -> tuple[int, int]:
    """Count one loaded ItemData pointer in Ike's pack and in the convoy."""
    if not validate_ike_unit(read):
        raise RuntimeError("Ike's live unit record is not available")
    if not _plausible_pointer(pointer):
        raise ValueError(f"invalid FE9 item pointer: {pointer:#x}")

    ike_data = read(IKE_WEAPON_SLOT_ADDRESSES[0], 8 * 8)
    convoy_data = read(CONVOY_SLOT_ADDRESSES[0], len(CONVOY_SLOT_ADDRESSES) * 8)
    if len(ike_data) != 64 or len(convoy_data) != len(CONVOY_SLOT_ADDRESSES) * 8:
        raise RuntimeError("could not read FE9 inventory records")

    def count(records: bytes) -> int:
        return sum(
            int.from_bytes(records[offset:offset + 4], "big") == pointer
            for offset in range(0, len(records), 8)
        )

    return count(ike_data), count(convoy_data)


def count_party_item_instances(
    read: Callable[[int, int], bytes], pointer: int
) -> int:
    """Count an item across every loaded player unit and the convoy."""
    if not _plausible_pointer(pointer):
        raise ValueError(f"invalid FE9 item pointer: {pointer:#x}")
    total = 0
    for index in range(PLAYER_UNIT_RECORD_COUNT):
        unit = PLAYER_UNIT_ARRAY_ADDRESS + index * PLAYER_UNIT_RECORD_SIZE
        if read_u32(read, unit + UNIT_FACTION_POINTER_OFFSET) not in PLAYER_FACTION_ADDRESSES:
            continue
        for base in (UNIT_WEAPON_SLOT_OFFSET, UNIT_ITEM_SLOT_OFFSET):
            for slot_index in range(4):
                total += read_u32(read, unit + base + slot_index * 8) == pointer
    total += sum(read_u32(read, slot) == pointer for slot in CONVOY_SLOT_ADDRESSES)
    return total


def clear_invalid_inventory_items(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    item_table_address: int,
) -> int:
    """Remove malformed records produced by pre-0.5.1 fixed-pointer delivery."""
    if not validate_ike_unit(read):
        raise RuntimeError("Ike's live unit record is not available")
    table_end = item_table_address + ITEM_TABLE_RECORD_COUNT * ITEM_TABLE_RECORD_SIZE
    cleared = 0
    for slot in (*IKE_WEAPON_SLOT_ADDRESSES, *IKE_ITEM_SLOT_ADDRESSES, *CONVOY_SLOT_ADDRESSES):
        pointer = read_u32(read, slot)
        if pointer and not (
            item_table_address <= pointer < table_end
            and (pointer - item_table_address) % ITEM_TABLE_RECORD_SIZE == 0
        ):
            write(slot, bytes(4))
            write(slot + 4, bytes(4))
            cleared += 1
    return cleared


def validate_ike_unit(read: Callable[[int, int], bytes]) -> bool:
    """Validate Ike's fixed player-unit slot without relying on volatile map coordinates."""
    character = read_u32(read, IKE_UNIT_ADDRESS + UNIT_CHARACTER_POINTER_OFFSET)
    unit_class = read_u32(read, IKE_UNIT_ADDRESS + UNIT_CLASS_POINTER_OFFSET)
    faction = read_u32(read, IKE_UNIT_ADDRESS + UNIT_FACTION_POINTER_OFFSET)
    index = read(IKE_UNIT_ADDRESS + UNIT_INDEX_OFFSET, 1)
    return (
        _plausible_pointer(character)
        and _plausible_pointer(unit_class)
        and faction in PLAYER_FACTION_ADDRESSES
        and index == bytes((IKE_RECORD_ID,))
    )


def apply_party_weapon_rank(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    stage: int,
) -> int:
    """Set every loaded player's compatible weapon types to the shared AP rank.

    The call is idempotent and is intentionally repeated by the client so units
    recruited after an Archipelago rank item receive the same party upgrade.
    """
    threshold = PROGRESSIVE_WEAPON_RANK_THRESHOLDS[
        min(max(stage, 0), len(PROGRESSIVE_WEAPON_RANK_THRESHOLDS) - 1)
    ]
    size = PLAYER_UNIT_RECORD_SIZE * PLAYER_UNIT_RECORD_COUNT
    records = read(PLAYER_UNIT_ARRAY_ADDRESS, size)
    if len(records) != size:
        raise RuntimeError("could not read FE9 player unit records")

    changed_units = 0
    for index in range(PLAYER_UNIT_RECORD_COUNT):
        start = index * PLAYER_UNIT_RECORD_SIZE
        character = int.from_bytes(
            records[start + UNIT_CHARACTER_POINTER_OFFSET:start + UNIT_CHARACTER_POINTER_OFFSET + 4],
            "big",
        )
        unit_class = int.from_bytes(
            records[start + UNIT_CLASS_POINTER_OFFSET:start + UNIT_CLASS_POINTER_OFFSET + 4],
            "big",
        )
        faction = int.from_bytes(
            records[start + UNIT_FACTION_POINTER_OFFSET:start + UNIT_FACTION_POINTER_OFFSET + 4],
            "big",
        )
        if (
            faction not in PLAYER_FACTION_ADDRESSES
            or not _plausible_pointer(character)
            or not _plausible_pointer(unit_class)
        ):
            continue
        rank_start = start + UNIT_WEAPON_RANK_OFFSET
        ranks = records[rank_start:rank_start + 8]
        updated = bytes(threshold if rank else 0 for rank in ranks)
        if updated != ranks:
            write(PLAYER_UNIT_ARRAY_ADDRESS + rank_start, updated)
            changed_units += 1
    return changed_units


def _read_c_string(
    read: Callable[[int, int], bytes], address: int, limit: int = 32
) -> bytes:
    if not _plausible_address(address):
        return b""
    return read(address, limit).split(b"\0", 1)[0]


def find_class_record(read: Callable[[int, int], bytes], jid: str) -> int:
    """Resolve one relocated JobData record by its JID string."""
    memory = read(CLASS_TABLE_SEARCH_ADDRESS, CLASS_TABLE_SEARCH_SIZE)
    encoded = jid.encode("ascii") + b"\0"
    offset = memory.find(encoded)
    while offset >= 0:
        string_address = CLASS_TABLE_SEARCH_ADDRESS + offset
        reference = string_address.to_bytes(4, "big")
        reference_offset = memory.find(reference)
        while reference_offset >= 0:
            candidate = CLASS_TABLE_SEARCH_ADDRESS + reference_offset
            if candidate % 4 == 0:
                name_pointer = int.from_bytes(
                    memory[reference_offset + 4:reference_offset + 8], "big"
                )
                if _plausible_pointer(name_pointer):
                    return candidate
            reference_offset = memory.find(reference, reference_offset + 1)
        offset = memory.find(encoded, offset + 1)
    raise RuntimeError(f"could not resolve loaded FE9 class {jid}")


def find_player_unit_by_pid(
    read: Callable[[int, int], bytes], pid: str
) -> int | None:
    expected = pid.encode("ascii")
    for index in range(PLAYER_UNIT_RECORD_COUNT):
        address = PLAYER_UNIT_ARRAY_ADDRESS + index * PLAYER_UNIT_RECORD_SIZE
        faction = read_u32(read, address + UNIT_FACTION_POINTER_OFFSET)
        character = read_u32(read, address + UNIT_CHARACTER_POINTER_OFFSET)
        if faction not in PLAYER_FACTION_ADDRESSES or not _plausible_pointer(character):
            continue
        pid_pointer = read_u32(read, character)
        if _read_c_string(read, pid_pointer) == expected:
            return address
    return None


def read_player_unit_pids(
    read: Callable[[int, int], bytes],
    character_cache: dict[int, str] | None = None,
) -> frozenset[str]:
    """Return the PIDs currently belonging to FE9's playable factions.

    Enemy and partner records can exist in the same global unit array, so the
    faction pointer is required. The optional cache avoids rereading immutable
    CharacterData identifiers on every watcher poll.
    """
    size = PLAYER_UNIT_RECORD_SIZE * PLAYER_UNIT_RECORD_COUNT
    records = read(PLAYER_UNIT_ARRAY_ADDRESS, size)
    if len(records) != size:
        raise RuntimeError("could not read FE9 player unit records")

    cache = character_cache if character_cache is not None else {}
    pids: set[str] = set()
    for index in range(PLAYER_UNIT_RECORD_COUNT):
        start = index * PLAYER_UNIT_RECORD_SIZE
        faction = int.from_bytes(
            records[start + UNIT_FACTION_POINTER_OFFSET:start + UNIT_FACTION_POINTER_OFFSET + 4],
            "big",
        )
        character = int.from_bytes(
            records[start + UNIT_CHARACTER_POINTER_OFFSET:start + UNIT_CHARACTER_POINTER_OFFSET + 4],
            "big",
        )
        if faction not in PLAYER_FACTION_ADDRESSES or not _plausible_pointer(character):
            continue
        pid = cache.get(character)
        if pid is None:
            pid_pointer = read_u32(read, character)
            encoded = _read_c_string(read, pid_pointer)
            try:
                pid = encoded.decode("ascii")
            except UnicodeDecodeError:
                pid = ""
        if pid.startswith("PID_"):
            cache[character] = pid
            pids.add(pid)
    return frozenset(pids)


def promote_player_unit(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    pid: str,
    target_jid: str,
) -> bool:
    """Apply a targeted class change, including FE9's promoted-unit flag."""
    unit = find_player_unit_by_pid(read, pid)
    if unit is None:
        raise RuntimeError(f"{pid} is not in the loaded player roster")
    current_class = read_u32(read, unit + UNIT_CLASS_POINTER_OFFSET)
    if _plausible_pointer(current_class):
        current_jid_pointer = read_u32(read, current_class)
        if _read_c_string(read, current_jid_pointer) == target_jid.encode("ascii"):
            return False
    target_class = find_class_record(read, target_jid)
    write(unit + UNIT_CLASS_POINTER_OFFSET, target_class.to_bytes(4, "big"))
    write(unit + UNIT_LEVEL_OFFSET, b"\x01\x00")
    ability = read(unit + UNIT_MISC_ABILITY_OFFSET, 1)
    write(unit + UNIT_MISC_ABILITY_OFFSET, bytes(((ability[0] if ability else 0) | 0x04,)))
    return True


def remove_ap_marker_items(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    item_table_address: int,
) -> int:
    """Remove transient Coin records from every faction and the convoy.

    Enemy units can open chests and defeated carriers can transfer droppable
    inventory to the player. Clearing every live unit prevents that marker
    from escaping into a usable inventory while retaining the AP check bit.
    """
    marker = item_pointer(item_table_address, AP_MARKER_ITEM_INDEX)
    removed = 0
    for index in range(PLAYER_UNIT_RECORD_COUNT):
        unit = PLAYER_UNIT_ARRAY_ADDRESS + index * PLAYER_UNIT_RECORD_SIZE
        for base in (UNIT_WEAPON_SLOT_OFFSET, UNIT_ITEM_SLOT_OFFSET):
            for slot_index in range(4):
                slot = unit + base + slot_index * 8
                if read_u32(read, slot) == marker:
                    write(slot, bytes(8))
                    removed += 1
    for slot in CONVOY_SLOT_ADDRESSES:
        if read_u32(read, slot) == marker:
            write(slot, bytes(8))
            removed += 1
    return removed


def add_inventory_item(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    pointer: int,
    slot_kind: str,
    uses: int,
) -> int | None:
    """Add a native item to Ike's first free slot without overwriting data."""
    if not validate_ike_unit(read):
        raise RuntimeError("Ike's live unit record is not available")
    if not MEM1_START <= pointer < MEM1_START + MEM1_SIZE or pointer % 4:
        raise ValueError(f"invalid FE9 item pointer: {pointer:#x}")
    if slot_kind == "weapon":
        slots = IKE_WEAPON_SLOT_ADDRESSES
    elif slot_kind == "item":
        slots = IKE_ITEM_SLOT_ADDRESSES
    else:
        raise ValueError(f"invalid FE9 inventory slot kind: {slot_kind}")
    if not 0 <= uses <= 0x7F:
        raise ValueError(f"invalid FE9 item uses: {uses}")

    for slot in slots:
        current = read_u32(read, slot)
        if current and not MEM1_START <= current < MEM1_START + MEM1_SIZE:
            raise RuntimeError(f"refusing implausible inventory pointer {current:#x} at {slot:#x}")
        if current == 0:
            # Publish the definition pointer only after its metadata is ready.
            write(slot + 4, bytes((uses, 0, 0, 0)))
            write(slot, pointer.to_bytes(4, "big"))
            return slot
    return None


def add_convoy_item(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    pointer: int,
    uses: int,
) -> int | None:
    """Add a native item to the first free record in FE9's 200-slot convoy."""
    if not MEM1_START <= pointer < MEM1_START + MEM1_SIZE or pointer % 4:
        raise ValueError(f"invalid FE9 item pointer: {pointer:#x}")
    if not 0 <= uses <= 0x7F:
        raise ValueError(f"invalid FE9 item uses: {uses}")

    for slot in CONVOY_SLOT_ADDRESSES:
        current = read_u32(read, slot)
        if current and not MEM1_START <= current < MEM1_START + MEM1_SIZE:
            raise RuntimeError(f"refusing implausible convoy pointer {current:#x} at {slot:#x}")
        if current == 0:
            write(slot + 4, bytes((uses, 0, 0, 0)))
            write(slot, pointer.to_bytes(4, "big"))
            return slot
    return None


def move_ike_item_to_convoy(
    read: Callable[[int, int], bytes],
    write: Callable[[int, bytes], None],
    slot_kind: str,
    slot_number: int,
) -> int:
    """Move one of Ike's four weapon/item slots into the first free convoy slot.

    ``slot_number`` is one-based to match the order shown in FE9's inventory.
    Equipped weapons are deliberately rejected because removing one while the
    map engine is using it can leave the unit in an invalid battle state.
    """
    if not validate_ike_unit(read):
        raise RuntimeError("Ike's live unit record is not available")
    if slot_kind == "weapon":
        slots = IKE_WEAPON_SLOT_ADDRESSES
    elif slot_kind == "item":
        slots = IKE_ITEM_SLOT_ADDRESSES
    else:
        raise ValueError("slot kind must be weapon or item")
    if not 1 <= slot_number <= len(slots):
        raise ValueError("slot number must be between 1 and 4")

    source = slots[slot_number - 1]
    record = read(source, 8)
    if len(record) != 8:
        raise RuntimeError("could not read Ike's inventory slot")
    pointer = int.from_bytes(record[:4], "big")
    if pointer == 0:
        raise ValueError(f"Ike's {slot_kind} slot {slot_number} is empty")
    if not _plausible_pointer(pointer):
        raise RuntimeError(f"refusing implausible inventory pointer {pointer:#x}")
    if slot_kind == "weapon" and record[5] & 0x80:
        raise ValueError("unequip that weapon in FE9 before sending it to the convoy")

    destination = next(
        (slot for slot in CONVOY_SLOT_ADDRESSES if read_u32(read, slot) == 0),
        None,
    )
    if destination is None:
        raise RuntimeError("the FE9 convoy is full")

    # Publish the destination first so an interrupted write cannot destroy the
    # item. Then hide the source pointer before clearing its remaining bytes.
    write(destination + 4, record[4:])
    write(destination, record[:4])
    write(source, bytes(4))
    write(source + 4, bytes(4))
    return destination
