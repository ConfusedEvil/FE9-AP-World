import json
from dataclasses import dataclass

import pytest

from worlds.fe9.delivery import DeliveryLedger
from worlds.fe9.hook import (
    HOOK_MAILBOX_ADDRESS,
    STATE_INVOKED,
    STATE_PENDING,
)
from worlds.fe9.items import INVENTORY_REWARDS, ITEM_NAME_TO_ID
from worlds.fe9.memory import (
    CONVOY_SLOT_ADDRESSES,
    GOLD_ADDRESS,
    IKE_ITEM_SLOT_ADDRESSES,
    IKE_RECORD_ADDRESS,
    IKE_RECORD_ID,
    IKE_UNIT_ADDRESS,
    PLAYER_FACTION_ADDRESSES,
    PLAYER_UNIT_ARRAY_ADDRESS,
    PLAYER_UNIT_RECORD_COUNT,
    PLAYER_UNIT_RECORD_SIZE,
    UNIT_CHARACTER_POINTER_OFFSET,
    UNIT_CLASS_POINTER_OFFSET,
    UNIT_FACTION_POINTER_OFFSET,
    UNIT_WEAPON_RANK_OFFSET,
)

VANILLA_ITEM_TABLE_ADDRESS = 0x80933590


@dataclass
class FakeItem:
    item: int


def valid_ike_words():
    return {
        IKE_RECORD_ADDRESS: IKE_RECORD_ID,
        IKE_UNIT_ADDRESS + UNIT_CHARACTER_POINTER_OFFSET: 0x80928000,
        IKE_UNIT_ADDRESS + UNIT_CLASS_POINTER_OFFSET: 0x80930000,
        IKE_UNIT_ADDRESS + UNIT_FACTION_POINTER_OFFSET: PLAYER_FACTION_ADDRESSES[0],
    }


def resolved_ledger(path, token="TOKEN", slot="Ike"):
    ledger = DeliveryLedger(str(path), token, slot)
    ledger.item_table_address = VANILLA_ITEM_TABLE_ADDRESS
    ledger.inventory_validated = True
    return ledger


def test_sothe_assassin_promotion_is_disabled(tmp_path):
    ledger = DeliveryLedger(str(tmp_path / "ledger.json"), "TOKEN", "Ike")
    with pytest.raises(ValueError, match="Sothe promotion is disabled"):
        ledger.choose_assassin_target("sothe")
    ledger.choose_assassin_target("volke")
    assert ledger.assassin_target == "volke"


class SparseMemory:
    def __init__(self):
        self.data = {}

    def read(self, address, size):
        return bytes(self.data.get(address + offset, 0) for offset in range(size))

    def write(self, address, value):
        for offset, byte in enumerate(value):
            self.data[address + offset] = byte

    def u32(self, address, value):
        self.write(address, value.to_bytes(4, "big"))


def test_delivery_is_persistent_and_idempotent(tmp_path):
    memory = bytearray((5_000).to_bytes(4, "big"))

    def read(address, size):
        assert (address, size) == (GOLD_ADDRESS, 4)
        return bytes(memory)

    def write(address, value):
        assert address == GOLD_ADDRESS
        memory[:] = value

    path = tmp_path / "ledger.json"
    items = [FakeItem(ITEM_NAME_TO_ID["1,000 Gold"]), FakeItem(ITEM_NAME_TO_ID["5,000 Gold"])]
    ledger = DeliveryLedger(str(path), "TOKEN", "Ike")
    result = ledger.deliver(items, read, write)
    assert (result.delivered_count, result.gold_added, result.new_gold) == (2, 6_000, 11_000)
    assert json.loads(path.read_text())["next_index"] == 2

    restarted = DeliveryLedger(str(path), "TOKEN", "Ike")
    assert restarted.deliver(items, read, write).delivered_count == 0
    assert int.from_bytes(memory, "big") == 11_000


def test_chapter_restart_replays_only_rewards_from_discarded_attempt(tmp_path):
    memory = SparseMemory()
    for address, value in valid_ike_words().items():
        if address == IKE_RECORD_ADDRESS:
            memory.write(address, bytes((value,)))
        else:
            memory.u32(address, value)
    memory.u32(GOLD_ADDRESS, 5_000)

    path = tmp_path / "restart-ledger.json"
    ledger = resolved_ledger(path)
    master_seal = FakeItem(ITEM_NAME_TO_ID["Master Seal"])
    gold = FakeItem(ITEM_NAME_TO_ID["1,000 Gold"])
    spirit_dust = FakeItem(ITEM_NAME_TO_ID["Spirit Dust"])

    # This reward existed before the chapter-start snapshot and must not be
    # duplicated when the current attempt is discarded.
    ledger.deliver([master_seal], memory.read, memory.write)
    assert not ledger.observe_chapter_attempt(5, 1)

    received = [master_seal, gold, spirit_dust]
    delivered = ledger.deliver(received, memory.read, memory.write)
    assert delivered.delivered_count == 2
    assert int.from_bytes(memory.read(GOLD_ADDRESS, 4), "big") == 6_000
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[0], 4), "big") == 0x80935CA8
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[1], 4), "big") == 0x80935A68

    # Restart Chapter restores FE9's battle-start state: the mid-attempt gold
    # and Spirit Dust vanish, while the earlier Master Seal remains.
    memory.u32(GOLD_ADDRESS, 5_000)
    memory.write(IKE_ITEM_SLOT_ADDRESSES[1], bytes(8))
    assert not ledger.observe_chapter_attempt(None, None)
    assert not ledger.observe_chapter_attempt(None, None)
    assert ledger.observe_chapter_attempt(5, 1)

    recovered = ledger.deliver(received, memory.read, memory.write)
    assert recovered.recovered_count == 2
    assert recovered.delivered_count == 2
    assert recovered.gold_added == 1_000
    assert recovered.inventory_items == ("Spirit Dust",)
    assert int.from_bytes(memory.read(GOLD_ADDRESS, 4), "big") == 6_000
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[0], 4), "big") == 0x80935CA8
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[1], 4), "big") == 0x80935A68
    assert ledger.next_index == 3


def test_loading_save_that_already_contains_reward_never_duplicates_it(tmp_path):
    memory = SparseMemory()
    for address, value in valid_ike_words().items():
        if address == IKE_RECORD_ADDRESS:
            memory.write(address, bytes((value,)))
        else:
            memory.u32(address, value)

    path = tmp_path / "retained-save-ledger.json"
    ledger = resolved_ledger(path)
    received = [FakeItem(ITEM_NAME_TO_ID["Spirit Dust"])]
    assert not ledger.observe_chapter_attempt(5, 1)
    delivered = ledger.deliver(received, memory.read, memory.write)
    assert delivered.delivered_count == 1
    pointer = INVENTORY_REWARDS["Spirit Dust"].pointer
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[0], 4), "big") == pointer

    # Loading a turn-one save made after receipt leaves the item present. The
    # ledger must reconcile that receipt instead of adding another copy.
    assert not ledger.observe_chapter_attempt(5, 4)
    assert not ledger.observe_chapter_attempt(None, None)
    assert not ledger.observe_chapter_attempt(None, None)
    assert ledger.observe_chapter_attempt(5, 1)
    reconciled = ledger.deliver(received, memory.read, memory.write)
    assert reconciled.delivered_count == 0
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[1], 4), "big") == 0

    # The same retained save can be loaded repeatedly without creating copies.
    assert not ledger.observe_chapter_attempt(5, 4)
    assert ledger.observe_chapter_attempt(5, 1)
    assert ledger.deliver(received, memory.read, memory.write).delivered_count == 0
    assert int.from_bytes(memory.read(IKE_ITEM_SLOT_ADDRESSES[1], 4), "big") == 0


def test_loading_later_save_after_consuming_reward_does_not_restore_it(tmp_path):
    memory = SparseMemory()
    for address, value in valid_ike_words().items():
        if address == IKE_RECORD_ADDRESS:
            memory.write(address, bytes((value,)))
        else:
            memory.u32(address, value)

    ledger = resolved_ledger(tmp_path / "consumed-save-ledger.json")
    received = [FakeItem(ITEM_NAME_TO_ID["Spirit Dust"])]
    assert not ledger.observe_chapter_attempt(5, 2)
    assert ledger.deliver(
        received, memory.read, memory.write, current_turn=2
    ).delivered_count == 1

    # The player used the booster and made a later-turn save. Loading that
    # save rolls back the observed turn but must not recreate the consumed item.
    memory.write(IKE_ITEM_SLOT_ADDRESSES[0], bytes(8))
    assert not ledger.observe_chapter_attempt(5, 5)
    assert ledger.observe_chapter_attempt(5, 3)
    reconciled = ledger.deliver(
        received, memory.read, memory.write, current_turn=3
    )
    assert reconciled.delivered_count == 0
    assert memory.read(IKE_ITEM_SLOT_ADDRESSES[0], 8) == bytes(8)

def test_turn_rollback_detects_restart_after_client_relaunch(tmp_path):
    path = tmp_path / "restart-ledger.json"
    ledger = DeliveryLedger(str(path), "TOKEN", "Ike")
    assert not ledger.observe_chapter_attempt(8, 1)
    assert not ledger.observe_chapter_attempt(8, 4)

    relaunched = DeliveryLedger(str(path), "TOKEN", "Ike")
    assert relaunched.observe_chapter_attempt(8, 1)
    assert relaunched.recovery_index == relaunched.attempt_start_index


def test_sustained_unload_restart_survives_client_relaunch(tmp_path):
    path = tmp_path / "restart-ledger.json"
    ledger = DeliveryLedger(str(path), "TOKEN", "Ike")
    assert not ledger.observe_chapter_attempt(8, 1)
    assert not ledger.observe_chapter_attempt(None, None)
    assert not ledger.observe_chapter_attempt(None, None)
    assert json.loads(path.read_text())["attempt_unloaded"] is True

    relaunched = DeliveryLedger(str(path), "TOKEN", "Ike")
    assert relaunched.observe_chapter_attempt(8, 1)
    assert not json.loads(path.read_text())["attempt_unloaded"]


def test_short_same_turn_map_gap_does_not_trigger_recovery(tmp_path):
    ledger = DeliveryLedger(str(tmp_path / "ledger.json"), "TOKEN", "Ike")
    assert not ledger.observe_chapter_attempt(0, 1)
    assert not ledger.observe_chapter_attempt(None, None)
    assert not ledger.observe_chapter_attempt(0, 1)
    assert ledger.recovery_index is None


def test_ten_thousand_gold_reward_delivers_full_value(tmp_path):
    memory = bytearray((2_500).to_bytes(4, "big"))

    def read(address, size):
        assert (address, size) == (GOLD_ADDRESS, 4)
        return bytes(memory)

    def write(address, value):
        assert address == GOLD_ADDRESS
        memory[:] = value

    ledger = DeliveryLedger(str(tmp_path / "ledger.json"), "TOKEN", "Ike")
    result = ledger.deliver([FakeItem(ITEM_NAME_TO_ID["10,000 Gold"])], read, write)
    assert (result.delivered_count, result.gold_added, result.new_gold) == (1, 10_000, 12_500)


def test_progression_items_advance_ledger_without_changing_gold(tmp_path):
    memory = bytearray((5_000).to_bytes(4, "big"))
    writes = []
    item = FakeItem(ITEM_NAME_TO_ID["Prologue: Mercenaries Complete"])
    ledger = DeliveryLedger(str(tmp_path / "ledger.json"), "TOKEN", "Ike")
    result = ledger.deliver([item], lambda _address, _size: bytes(memory), lambda *args: writes.append(args))
    assert (result.delivered_count, result.gold_added, result.new_gold) == (1, 0, None)
    assert writes == []


def test_native_item_delivery_writes_inventory_and_advances_ledger(tmp_path):
    words = valid_ike_words()

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        words[address] = int.from_bytes(value, "big")

    ledger = resolved_ledger(tmp_path / "ledger.json")
    result = ledger.deliver([FakeItem(ITEM_NAME_TO_ID["Master Seal"])], read, write)
    slot = IKE_ITEM_SLOT_ADDRESSES[0]
    assert result.inventory_items == ("Master Seal",)
    assert result.blocked_item is None
    assert words[slot] == 0x80935CA8
    assert words[slot + 4] == 0x01000000
    assert ledger.next_index == 1


def test_ike_promotion_is_delivered_as_a_native_consumable(tmp_path):
    words = valid_ike_words()

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        words[address] = int.from_bytes(value, "big")

    ledger = resolved_ledger(tmp_path / "ledger.json")
    result = ledger.deliver([FakeItem(ITEM_NAME_TO_ID["Ike's Promotion"])], read, write)
    slot = IKE_ITEM_SLOT_ADDRESSES[0]
    assert result.inventory_items == ("Ike's Promotion",)
    assert result.promoted_units == ()
    assert words[slot] == 0x80935F30
    assert words[slot + 4] == 0x01000000


def test_full_inventory_pauses_delivery_in_receive_order(tmp_path):
    words = {**valid_ike_words(), GOLD_ADDRESS: 5_000}
    words.update({slot: 0x80935000 + index * 4 for index, slot in enumerate(IKE_ITEM_SLOT_ADDRESSES)})

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        words[address] = int.from_bytes(value, "big")

    items = [
        FakeItem(ITEM_NAME_TO_ID["Master Seal"]),
        FakeItem(ITEM_NAME_TO_ID["1,000 Gold"]),
    ]
    ledger = resolved_ledger(tmp_path / "ledger.json")
    blocked = ledger.deliver(items, read, write)
    assert blocked.delivered_count == 0
    assert blocked.blocked_item == "Master Seal"
    assert blocked.blocked_reason == "convoy_locked"
    assert words[GOLD_ADDRESS] == 5_000
    assert ledger.next_index == 0

    words[IKE_ITEM_SLOT_ADDRESSES[2]] = 0
    delivered = ledger.deliver(items, read, write)
    assert delivered.delivered_count == 2
    assert delivered.inventory_items == ("Master Seal",)
    assert delivered.gold_added == 1_000
    assert words[GOLD_ADDRESS] == 6_000


def test_full_ike_inventory_falls_back_to_convoy_after_chapter_7(tmp_path):
    words = valid_ike_words()
    words.update({slot: 0x80935000 + index * 4 for index, slot in enumerate(IKE_ITEM_SLOT_ADDRESSES)})

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        words[address] = int.from_bytes(value, "big")

    ledger = resolved_ledger(tmp_path / "ledger.json")
    result = ledger.deliver(
        [FakeItem(ITEM_NAME_TO_ID["Master Seal"])],
        read,
        write,
        convoy_unlocked=True,
    )
    slot = CONVOY_SLOT_ADDRESSES[0]
    assert result.delivered_count == 1
    assert result.inventory_items == ()
    assert result.convoy_items == ("Master Seal",)
    assert result.blocked_item is None
    assert words[slot] == 0x80935CA8
    assert words[slot + 4] == 0x01000000


def test_convoy_preference_uses_convoy_first_and_falls_back_to_ike(tmp_path):
    words = valid_ike_words()

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        words[address] = int.from_bytes(value, "big")

    first = resolved_ledger(tmp_path / "first.json")
    result = first.deliver(
        [FakeItem(ITEM_NAME_TO_ID["Master Seal"])],
        read,
        write,
        convoy_unlocked=True,
        delivery_target="convoy",
    )
    assert result.convoy_items == ("Master Seal",)
    assert words[CONVOY_SLOT_ADDRESSES[0]] == 0x80935CA8

    words.update({slot: 0x80935000 + index * 4 for index, slot in enumerate(CONVOY_SLOT_ADDRESSES)})
    second = resolved_ledger(tmp_path / "second.json")
    result = second.deliver(
        [FakeItem(ITEM_NAME_TO_ID["Master Seal"])],
        read,
        write,
        convoy_unlocked=True,
        delivery_target="convoy",
    )
    assert result.inventory_items == ("Master Seal",)
    assert words[IKE_ITEM_SLOT_ADDRESSES[0]] == 0x80935CA8


def test_progressive_weapon_rank_updates_party_and_future_recruits(tmp_path):
    memory = bytearray(PLAYER_UNIT_RECORD_COUNT * PLAYER_UNIT_RECORD_SIZE)

    def configure_unit(index, faction, ranks):
        start = index * PLAYER_UNIT_RECORD_SIZE
        memory[start + UNIT_CHARACTER_POINTER_OFFSET:start + UNIT_CHARACTER_POINTER_OFFSET + 4] = (0x80928000 + index * 4).to_bytes(4, "big")
        memory[start + UNIT_CLASS_POINTER_OFFSET:start + UNIT_CLASS_POINTER_OFFSET + 4] = (0x80930000 + index * 4).to_bytes(4, "big")
        memory[start + UNIT_FACTION_POINTER_OFFSET:start + UNIT_FACTION_POINTER_OFFSET + 4] = faction.to_bytes(4, "big")
        memory[start + UNIT_WEAPON_RANK_OFFSET:start + UNIT_WEAPON_RANK_OFFSET + 8] = bytes(ranks)

    configure_unit(0, PLAYER_FACTION_ADDRESSES[0], [1, 0, 0, 0, 0, 0, 0, 0])
    configure_unit(1, PLAYER_FACTION_ADDRESSES[1], [0, 1, 0, 0, 0, 0, 0, 1])

    def read(address, size):
        start = address - PLAYER_UNIT_ARRAY_ADDRESS
        return bytes(memory[start:start + size])

    def write(address, value):
        start = address - PLAYER_UNIT_ARRAY_ADDRESS
        memory[start:start + len(value)] = value

    items = [FakeItem(ITEM_NAME_TO_ID["Progressive Weapon Rank"])] * 2
    ledger = DeliveryLedger(str(tmp_path / "ledger.json"), "TOKEN", "Ike")
    result = ledger.deliver(items, read, write)
    assert result.weapon_rank_stage == 2
    assert memory[UNIT_WEAPON_RANK_OFFSET] == 0x47
    second = PLAYER_UNIT_RECORD_SIZE + UNIT_WEAPON_RANK_OFFSET
    assert memory[second + 1] == 0x47
    assert memory[second + 7] == 0x47

    # A recruit appearing after delivery receives the persistent party rank.
    configure_unit(2, PLAYER_FACTION_ADDRESSES[1], [0, 0, 1, 0, 0, 0, 0, 0])
    assert ledger.deliver(items, read, write).rank_units_updated == 1
    third = PLAYER_UNIT_RECORD_SIZE * 2 + UNIT_WEAPON_RANK_OFFSET
    assert memory[third + 2] == 0x47


def test_format_one_migration_replays_native_items_without_duplicating_gold(tmp_path):
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({
        "format": 1,
        "seed_token": "TOKEN",
        "slot_name": "Ike",
        "next_index": 2,
    }))
    words = {**valid_ike_words(), GOLD_ADDRESS: 9_000}

    def read(address, size):
        return words.get(address, 0).to_bytes(size, "big")

    def write(address, value):
        words[address] = int.from_bytes(value, "big")

    ledger = resolved_ledger(path)
    received = [
        FakeItem(ITEM_NAME_TO_ID["1,000 Gold"]),
        FakeItem(ITEM_NAME_TO_ID["Spirit Dust"]),
    ]
    result = ledger.deliver(received, read, write, convoy_unlocked=True)
    assert result.delivered_count == 1
    assert result.gold_added == 0
    assert words[GOLD_ADDRESS] == 9_000
    assert words[IKE_ITEM_SLOT_ADDRESSES[0]] == 0x80935A68
    saved = json.loads(path.read_text())
    assert saved["format"] == 6
    assert saved["replay_index"] == 2


def test_native_hook_waits_for_game_acceptance_and_survives_client_restart(tmp_path):
    memory = SparseMemory()
    for address, value in valid_ike_words().items():
        if address == IKE_RECORD_ADDRESS:
            memory.write(address, bytes((value,)))
        else:
            memory.u32(address, value)
    memory.write(HOOK_MAILBOX_ADDRESS, b"APF9")
    # A prior emulator/client session may leave an invoked request in MEM1.
    # A fresh ledger request must replace it atomically.
    memory.u32(HOOK_MAILBOX_ADDRESS + 4, STATE_INVOKED)
    memory.u32(HOOK_MAILBOX_ADDRESS + 8, 0x80780001)
    memory.u32(HOOK_MAILBOX_ADDRESS + 12, 99)
    memory.u32(HOOK_MAILBOX_ADDRESS + 16, 180)

    reward = INVENTORY_REWARDS["Spirit Dust"]
    item_record = VANILLA_ITEM_TABLE_ADDRESS + reward.item_index * 0x48
    memory.u32(item_record, 0x80790110)
    path = tmp_path / "native-hook.json"
    item = FakeItem(ITEM_NAME_TO_ID["Spirit Dust"])

    first = resolved_ledger(path)
    queued = first.deliver(
        [item], memory.read, memory.write, use_receive_hook=True
    )
    assert queued.delivered_count == 0
    assert queued.blocked_reason == "native_popup_pending"
    assert int.from_bytes(memory.read(HOOK_MAILBOX_ADDRESS + 4, 4), "big") == STATE_PENDING
    assert int.from_bytes(memory.read(HOOK_MAILBOX_ADDRESS + 8, 4), "big") == 0x80790110
    assert int.from_bytes(memory.read(HOOK_MAILBOX_ADDRESS + 12, 4), "big") == 0
    assert int.from_bytes(memory.read(HOOK_MAILBOX_ADDRESS + 16, 4), "big") == 0
    assert json.loads(path.read_text())["pending_native_index"] == 0

    # FE9 invokes its native item routine while the AP client is closed.
    memory.u32(IKE_ITEM_SLOT_ADDRESSES[0], item_record)
    memory.write(IKE_ITEM_SLOT_ADDRESSES[0] + 4, b"\x01\0\0\0")
    memory.u32(HOOK_MAILBOX_ADDRESS + 4, STATE_INVOKED)

    restarted = resolved_ledger(path)
    accepted = restarted.deliver(
        [item], memory.read, memory.write, use_receive_hook=True
    )
    assert accepted.delivered_count == 1
    assert accepted.inventory_items == ("Spirit Dust",)
    assert accepted.blocked_item is None
    assert restarted.next_index == 1
    assert int.from_bytes(memory.read(HOOK_MAILBOX_ADDRESS + 4, 4), "big") == 0
    assert "pending_native_index" not in json.loads(path.read_text())


def test_native_popup_reward_is_requeued_after_chapter_restart(tmp_path):
    memory = SparseMemory()
    for address, value in valid_ike_words().items():
        if address == IKE_RECORD_ADDRESS:
            memory.write(address, bytes((value,)))
        else:
            memory.u32(address, value)
    memory.write(HOOK_MAILBOX_ADDRESS, b"APF9")

    reward = INVENTORY_REWARDS["Spirit Dust"]
    item_record = VANILLA_ITEM_TABLE_ADDRESS + reward.item_index * 0x48
    memory.u32(item_record, 0x80790110)
    received = [FakeItem(ITEM_NAME_TO_ID["Spirit Dust"])]
    ledger = resolved_ledger(tmp_path / "restart-native.json")
    assert not ledger.observe_chapter_attempt(3, 1)

    queued = ledger.deliver(
        received, memory.read, memory.write, use_receive_hook=True
    )
    assert queued.blocked_reason == "native_popup_pending"
    memory.u32(IKE_ITEM_SLOT_ADDRESSES[0], item_record)
    memory.write(IKE_ITEM_SLOT_ADDRESSES[0] + 4, b"\x01\0\0\0")
    memory.u32(HOOK_MAILBOX_ADDRESS + 4, STATE_INVOKED)
    accepted = ledger.deliver(
        received, memory.read, memory.write, use_receive_hook=True
    )
    assert accepted.delivered_count == 1
    assert ledger.next_index == 1

    # The failed attempt is discarded and the original popup reward vanishes.
    memory.write(IKE_ITEM_SLOT_ADDRESSES[0], bytes(8))
    assert not ledger.observe_chapter_attempt(3, 4)
    assert ledger.observe_chapter_attempt(3, 1)
    requeued = ledger.deliver(
        received, memory.read, memory.write, use_receive_hook=True
    )
    assert requeued.blocked_reason == "native_popup_pending"
    assert ledger.recovery_index == 0
    assert ledger.next_index == 1

    memory.u32(IKE_ITEM_SLOT_ADDRESSES[0], item_record)
    memory.write(IKE_ITEM_SLOT_ADDRESSES[0] + 4, b"\x01\0\0\0")
    memory.u32(HOOK_MAILBOX_ADDRESS + 4, STATE_INVOKED)
    recovered = ledger.deliver(
        received, memory.read, memory.write, use_receive_hook=True
    )
    assert recovered.recovered_count == 1
    assert recovered.inventory_items == ("Spirit Dust",)
    assert ledger.recovery_index is None
    assert ledger.next_index == 1
