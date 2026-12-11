from worlds.fe9.data import (
    BONUS_CHAPTERS,
    CAMPAIGN_STAGES,
    CHAPTERS,
    bonus_location,
    clear_location,
    physical_location,
    start_location,
)
from worlds.fe9.locations import LOCATION_NAME_TO_ID
import pytest

from worlds.fe9.memory import (
    AP_MARKER_ITEM_INDEX,
    CLASS_TABLE_SEARCH_ADDRESS,
    CLASS_TABLE_SEARCH_SIZE,
    GOLD_ADDRESS,
    CONVOY_SLOT_ADDRESSES,
    CURRENT_MAP_NAME_ADDRESS,
    CURRENT_MAP_NAME_SIZE,
    CURRENT_TURN_ADDRESS,
    CHAPTER_17_PART_STATE_ADDRESS,
    IKE_ITEM_SLOT_ADDRESSES,
    IKE_RECORD_ADDRESS,
    IKE_RECORD_ID,
    IKE_UNIT_ADDRESS,
    IKE_WEAPON_SLOT_ADDRESSES,
    PLAYER_FACTION_ADDRESSES,
    PLAYER_UNIT_ARRAY_ADDRESS,
    PLAYER_UNIT_RECORD_SIZE,
    UNIT_ITEM_SLOT_OFFSET,
    UNIT_LEVEL_OFFSET,
    UNIT_MISC_ABILITY_OFFSET,
    UNIT_WEAPON_RANK_OFFSET,
    UNIT_CHARACTER_POINTER_OFFSET,
    UNIT_CLASS_POINTER_OFFSET,
    UNIT_FACTION_POINTER_OFFSET,
    CampaignTracker,
    add_gold,
    add_convoy_item,
    add_inventory_item,
    apply_party_weapon_rank,
    clear_invalid_inventory_items,
    find_loaded_chapter,
    find_item_table,
    item_pointer,
    move_ike_item_to_convoy,
    promote_player_unit,
    remove_ap_marker_items,
    read_current_turn,
    read_player_unit_pids,
    validate_game,
)


def valid_ike_words():
    return {
        IKE_RECORD_ADDRESS: IKE_RECORD_ID,
        IKE_UNIT_ADDRESS + UNIT_CHARACTER_POINTER_OFFSET: 0x80928000,
        IKE_UNIT_ADDRESS + UNIT_CLASS_POINTER_OFFSET: 0x80930000,
        IKE_UNIT_ADDRESS + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0],
    }


def valid_ike_blobs():
    return {
        IKE_RECORD_ADDRESS: bytes((IKE_RECORD_ID,)),
        IKE_UNIT_ADDRESS + UNIT_CHARACTER_POINTER_OFFSET: (0x80928000).to_bytes(4, "big"),
        IKE_UNIT_ADDRESS + UNIT_CLASS_POINTER_OFFSET: (0x80930000).to_bytes(4, "big"),
        IKE_UNIT_ADDRESS + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0].to_bytes(4, "big"),
    }


class FakeMemory:
    def __init__(self, blobs=None):
        self.blobs = blobs or {}

    def read(self, address, size):
        data = bytearray(size)
        for blob_address, blob in self.blobs.items():
            start = max(address, blob_address)
            end = min(address + size, blob_address + len(blob))
            if start < end:
                data[start - address:end - address] = blob[start - blob_address:end - blob_address]
        return bytes(data)


def test_disc_validation():
    memory = FakeMemory({0x80000000: b"GFEE01"})
    assert validate_game(memory.read)


def test_chapter_detector_reads_authoritative_current_map_buffer():
    memory = FakeMemory({CURRENT_MAP_NAME_ADDRESS: b"bmap12\0"})
    assert find_loaded_chapter(memory.read) == 11


def test_chapter_detector_ignores_stale_map_name_tables():
    table = b"\0".join(chapter.map_name.encode("ascii") for chapter in CHAPTERS)
    memory = FakeMemory({
        0x80100000: table,
        CURRENT_MAP_NAME_ADDRESS: bytes(CURRENT_MAP_NAME_SIZE),
    })
    assert find_loaded_chapter(memory.read) is None


def test_chapter_detector_rejects_unknown_current_map():
    memory = FakeMemory({CURRENT_MAP_NAME_ADDRESS: b"title\0\0\0"})
    assert find_loaded_chapter(memory.read) is None


@pytest.mark.parametrize("state, expected", [(0, 17), (5, 18), (6, 19), (7, 20)])
def test_chapter_17_detector_distinguishes_all_four_parts(state, expected):
    memory = FakeMemory({
        CURRENT_MAP_NAME_ADDRESS: b"bmap18\0",
        CHAPTER_17_PART_STATE_ADDRESS: bytes((state,)),
    })
    assert find_loaded_chapter(memory.read) == expected


def test_current_turn_reads_authoritative_battle_counter():
    memory = FakeMemory({CURRENT_TURN_ADDRESS: b"\x07"})
    assert read_current_turn(memory.read) == 7


def test_player_pid_scan_only_reports_playable_factions_and_uses_cache():
    player = PLAYER_UNIT_ARRAY_ADDRESS
    enemy = player + PLAYER_UNIT_RECORD_SIZE
    player_character = 0x80928000
    enemy_character = 0x80928100
    # FE9 packs identifier strings without word alignment. These deliberately
    # mirror the unaligned live PID pointers observed in Dolphin.
    player_pid = 0x80929003
    enemy_pid = 0x80929101
    memory = FakeMemory({
        player + UNIT_CHARACTER_POINTER_OFFSET: player_character.to_bytes(4, "big"),
        player + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0].to_bytes(4, "big"),
        player_character: player_pid.to_bytes(4, "big"),
        player_pid: b"PID_ELAICE\0",
        enemy + UNIT_CHARACTER_POINTER_OFFSET: enemy_character.to_bytes(4, "big"),
        enemy + UNIT_FACTION_POINTER_OFFSET: (0x802CA2C4).to_bytes(4, "big"),
        enemy_character: enemy_pid.to_bytes(4, "big"),
        enemy_pid: b"PID_ZIHARK\0",
    })
    cache = {}

    assert read_player_unit_pids(memory.read, cache) == frozenset({"PID_ELAICE"})
    assert cache == {player_character: "PID_ELAICE"}


def test_item_table_is_resolved_from_identifiers_after_seed_relocation():
    table = 0x809337B0
    memory = FakeMemory({
        0x8078FFDD: b"IID_IRONSWORD\0",
        0x807901E4: b"IID_PRACTICESWORD\0",
        0x80790220: b"IID_SLIMSWORD\0",
        table: (0x8078FFDD).to_bytes(4, "big"),
        table + 0x48: (0x807901E4).to_bytes(4, "big"),
        table + 0x90: (0x80790220).to_bytes(4, "big"),
    })
    assert find_item_table(memory.read) == table
    assert item_pointer(table, 54) == 0x809346E0


def test_receive_repair_clears_misaligned_old_pointer_but_keeps_valid_items():
    table = 0x809337B0
    valid_slot = IKE_WEAPON_SLOT_ADDRESSES[0]
    broken_slot = IKE_ITEM_SLOT_ADDRESSES[0]
    memory = FakeMemory({
        **valid_ike_blobs(),
        valid_slot: table.to_bytes(4, "big") + b"\x2e\0\0\0",
        broken_slot: (0x80935A68).to_bytes(4, "big") + b"\x01\0\0\0",
    })

    def write(address, value):
        memory.blobs[address] = value

    assert clear_invalid_inventory_items(memory.read, write, table) == 1
    assert memory.read(valid_slot, 8) == table.to_bytes(4, "big") + b"\x2e\0\0\0"
    assert memory.read(broken_slot, 8) == bytes(8)


def test_tracker_reports_completed_maps_once():
    tracker = CampaignTracker()
    assert tracker.observe(0) == {LOCATION_NAME_TO_ID[start_location(CHAPTERS[0])]}
    # Ignore FE9's transient future-map buffer values rather than mass-clearing.
    assert tracker.observe(2) == set()
    expected = {
        LOCATION_NAME_TO_ID[clear_location(CHAPTERS[0])],
        LOCATION_NAME_TO_ID[start_location(CHAPTERS[1])],
    }
    assert tracker.observe(1) == expected
    expected = {
        LOCATION_NAME_TO_ID[clear_location(CHAPTERS[1])],
        LOCATION_NAME_TO_ID[start_location(CHAPTERS[2])],
        LOCATION_NAME_TO_ID[physical_location(CHAPTERS[1], "Village", 1)],
        LOCATION_NAME_TO_ID[physical_location(CHAPTERS[1], "Village", 2)],
    }
    assert tracker.observe(2) == expected
    assert tracker.observe(1) == set()


def test_chapter_clear_sweeps_missed_villages_and_recruitments():
    from worlds.fe9.data import PHYSICAL_REWARD_SITES, RECRUITMENTS, physical_location, recruitment_location

    tracker = CampaignTracker()
    tracker.observe(1)
    checks = tracker.observe(2)
    chapter_one_villages = {
        LOCATION_NAME_TO_ID[physical_location(chapter, kind, number)]
        for chapter, kind, number in PHYSICAL_REWARD_SITES
        if chapter == CHAPTERS[1] and kind == "Village"
    }
    chapter_one_recruits = {
        LOCATION_NAME_TO_ID[recruitment_location(recruitment)]
        for recruitment in RECRUITMENTS
        if recruitment.chapter_index == 1
    }
    assert len(chapter_one_villages) == 2
    assert chapter_one_villages <= checks
    assert chapter_one_recruits <= checks


def test_tracker_can_attach_to_a_later_save_and_catch_up_once():
    tracker = CampaignTracker()
    checks = tracker.observe(4)
    assert LOCATION_NAME_TO_ID[clear_location(CHAPTERS[0])] in checks
    assert LOCATION_NAME_TO_ID[start_location(CHAPTERS[4])] in checks
    assert tracker.observe(6) == set()


def test_tracker_reports_bonus_checks_with_selected_map_starts():
    tracker = CampaignTracker()
    bonus_chapter = BONUS_CHAPTERS[0]
    chapter_index = CHAPTERS.index(bonus_chapter)
    checks = tracker.observe(chapter_index)
    assert LOCATION_NAME_TO_ID[bonus_location(bonus_chapter)] in checks
    assert tracker.observe(chapter_index) == set()


def test_tracker_reports_each_chapter_17_part_once():
    tracker = CampaignTracker()
    tracker.observe(17)
    for stage_index in range(18, 21):
        checks = tracker.observe(stage_index)
        assert checks == {
            LOCATION_NAME_TO_ID[clear_location(CAMPAIGN_STAGES[stage_index - 1])],
            LOCATION_NAME_TO_ID[start_location(CAMPAIGN_STAGES[stage_index])],
        }
        assert tracker.observe(stage_index) == set()


def test_tracker_reports_endgame_after_map_unloads_stably():
    tracker = CampaignTracker()
    tracker.observe(len(CAMPAIGN_STAGES) - 1)
    assert tracker.observe(None) == set()
    assert tracker.observe(None) == set()
    assert tracker.observe(None) == {LOCATION_NAME_TO_ID[clear_location(CHAPTERS[-1])]}
    assert tracker.observe(None) == set()


def test_gold_delivery_is_big_endian_and_capped():
    data = bytearray((9_999_500).to_bytes(4, "big"))

    def read(address, size):
        assert (address, size) == (GOLD_ADDRESS, 4)
        return bytes(data)

    def write(address, value):
        assert address == GOLD_ADDRESS
        data[:] = value

    assert add_gold(read, write, 1_000) == 9_999_999
    assert int.from_bytes(data, "big") == 9_999_999


def test_inventory_delivery_uses_first_free_slot_and_publishes_pointer_last():
    words = {
        **valid_ike_words(),
        IKE_WEAPON_SLOT_ADDRESSES[0]: 0x80933590,
    }
    writes = []

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        writes.append((address, value))
        words[address] = int.from_bytes(value, "big")

    slot = add_inventory_item(read, write, 0x80933AA0, "weapon", 0)
    assert slot == IKE_WEAPON_SLOT_ADDRESSES[1]
    assert writes == [
        (slot + 4, b"\0\0\0\0"),
        (slot, (0x80933AA0).to_bytes(4, "big")),
    ]


def test_inventory_delivery_waits_when_matching_inventory_is_full():
    words = valid_ike_words()
    words.update({slot: 0x80935000 + index * 4 for index, slot in enumerate(IKE_ITEM_SLOT_ADDRESSES)})
    writes = []

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    assert add_inventory_item(read, lambda *args: writes.append(args), 0x80935CA8, "item", 1) is None
    assert writes == []


def test_inventory_delivery_refuses_when_ike_record_is_absent():
    with pytest.raises(RuntimeError, match="Ike"):
        add_inventory_item(lambda _address, size: bytes(size), lambda *_args: None, 0x80935CA8, "item", 1)


def test_convoy_delivery_uses_first_free_of_200_slots_and_publishes_pointer_last():
    words = {CONVOY_SLOT_ADDRESSES[0]: 0x80933590}
    writes = []

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        writes.append((address, value))
        words[address] = int.from_bytes(value, "big")

    slot = add_convoy_item(read, write, 0x80934868, 20)
    assert slot == CONVOY_SLOT_ADDRESSES[1]
    assert writes == [
        (slot + 4, b"\x14\0\0\0"),
        (slot, (0x80934868).to_bytes(4, "big")),
    ]


def test_move_ike_item_to_convoy_preserves_full_record_and_clears_source():
    source = IKE_ITEM_SLOT_ADDRESSES[1]
    record = (0x80935CA8).to_bytes(4, "big") + b"\x01\x02\x03\x04"
    memory = FakeMemory({
        **valid_ike_blobs(),
        source: record,
    })
    writes = []

    def write(address, value):
        writes.append((address, value))
        memory.blobs[address] = value

    destination = move_ike_item_to_convoy(memory.read, write, "item", 2)
    assert destination == CONVOY_SLOT_ADDRESSES[0]
    assert writes == [
        (destination + 4, record[4:]),
        (destination, record[:4]),
        (source, bytes(4)),
        (source + 4, bytes(4)),
    ]


def test_move_ike_item_to_convoy_rejects_equipped_weapon():
    source = IKE_WEAPON_SLOT_ADDRESSES[0]
    memory = FakeMemory({
        **valid_ike_blobs(),
        source: (0x80933590).to_bytes(4, "big") + b"\x28\x80\0\0",
    })
    with pytest.raises(ValueError, match="unequip"):
        move_ike_item_to_convoy(memory.read, lambda *_args: None, "weapon", 1)


def test_party_weapon_rank_starts_at_e_and_demotes_existing_ranks():
    unit = PLAYER_UNIT_ARRAY_ADDRESS
    memory = FakeMemory({
        unit + UNIT_CHARACTER_POINTER_OFFSET: (0x80928000).to_bytes(4, "big"),
        unit + UNIT_CLASS_POINTER_OFFSET: (0x80930000).to_bytes(4, "big"),
        unit + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0].to_bytes(4, "big"),
        unit + UNIT_WEAPON_RANK_OFFSET: bytes((0xB5, 0, 0x47, 0, 0, 0, 0, 0)),
    })

    def write(address, value):
        memory.blobs[address] = value

    assert apply_party_weapon_rank(memory.read, write, 0) == 1
    assert memory.read(unit + UNIT_WEAPON_RANK_OFFSET, 8) == bytes((1, 0, 1, 0, 0, 0, 0, 0))


def test_targeted_sothe_promotion_uses_assassin_class_without_global_code():
    unit = PLAYER_UNIT_ARRAY_ADDRESS
    character = 0x80928000
    current_class = 0x80930000
    pid_string = 0x80780000
    current_jid_string = 0x80780100
    target_jid_string = CLASS_TABLE_SEARCH_ADDRESS + 0x300
    target_class = CLASS_TABLE_SEARCH_ADDRESS + 0x800
    class_search = bytearray(CLASS_TABLE_SEARCH_SIZE)
    string_offset = target_jid_string - CLASS_TABLE_SEARCH_ADDRESS
    class_offset = target_class - CLASS_TABLE_SEARCH_ADDRESS
    class_search[string_offset:string_offset + len(b"JID_ASSASSIN\0")] = b"JID_ASSASSIN\0"
    class_search[class_offset:class_offset + 8] = (
        target_jid_string.to_bytes(4, "big") + (0x80780200).to_bytes(4, "big")
    )
    memory = FakeMemory({
        CLASS_TABLE_SEARCH_ADDRESS: bytes(class_search),
        unit + UNIT_CHARACTER_POINTER_OFFSET: character.to_bytes(4, "big"),
        unit + UNIT_CLASS_POINTER_OFFSET: current_class.to_bytes(4, "big"),
        unit + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0].to_bytes(4, "big"),
        unit + UNIT_LEVEL_OFFSET: b"\x14\x63",
        unit + UNIT_MISC_ABILITY_OFFSET: b"\x10",
        character: pid_string.to_bytes(4, "big"),
        pid_string: b"PID_SOTHE\0",
        current_class: current_jid_string.to_bytes(4, "big"),
        current_jid_string: b"JID_THIEF\0",
    })

    def write(address, value):
        memory.blobs[address] = value

    assert promote_player_unit(memory.read, write, "PID_SOTHE", "JID_ASSASSIN")
    assert memory.read(unit + UNIT_CLASS_POINTER_OFFSET, 4) == target_class.to_bytes(4, "big")
    assert memory.read(unit + UNIT_LEVEL_OFFSET, 2) == b"\x01\x00"
    assert memory.read(unit + UNIT_MISC_ABILITY_OFFSET, 1) == b"\x14"


def test_ap_marker_cleanup_removes_party_and_convoy_copies():
    item_table = 0x809337B0
    marker = item_table + AP_MARKER_ITEM_INDEX * 0x48
    unit = PLAYER_UNIT_ARRAY_ADDRESS
    unit_slot = unit + UNIT_ITEM_SLOT_OFFSET
    convoy_slot = CONVOY_SLOT_ADDRESSES[0]
    memory = FakeMemory({
        unit + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0].to_bytes(4, "big"),
        unit_slot: marker.to_bytes(4, "big") + b"\x01\0\0\0",
        convoy_slot: marker.to_bytes(4, "big") + b"\x01\0\0\0",
    })

    def write(address, value):
        memory.blobs[address] = value

    assert remove_ap_marker_items(memory.read, write, item_table) == 2
    assert memory.read(unit_slot, 8) == bytes(8)
    assert memory.read(convoy_slot, 8) == bytes(8)


def test_ap_marker_cleanup_removes_enemy_held_copy_before_it_can_drop():
    item_table = 0x809337B0
    marker = item_table + AP_MARKER_ITEM_INDEX * 0x48
    enemy = PLAYER_UNIT_ARRAY_ADDRESS + PLAYER_UNIT_RECORD_SIZE
    enemy_slot = enemy + UNIT_ITEM_SLOT_OFFSET
    memory = FakeMemory({
        enemy + UNIT_FACTION_POINTER_OFFSET: (0x802CA2C4).to_bytes(4, "big"),
        enemy_slot: marker.to_bytes(4, "big") + b"\x01\0\0\0",
    })

    def write(address, value):
        memory.blobs[address] = value

    assert remove_ap_marker_items(memory.read, write, item_table) == 1
    assert memory.read(enemy_slot, 8) == bytes(8)
