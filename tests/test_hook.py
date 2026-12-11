from worlds.fe9 import hook


def test_branch_to_receive_hook_has_expected_machine_code():
    assert hook.HOOK_BRANCH == bytes.fromhex("4BFEFD7D")


def test_patch_receive_hook_updates_boot_dol(tmp_path):
    image_path = tmp_path / "generated.iso"
    boot_dol_offset = 0x1000
    image = bytearray(
        boot_dol_offset
        + max(
            hook.HOOK_CALLSITE_DOL_OFFSET,
            hook.EARLY_CONVOY_DOL_OFFSET,
            hook.ARMS_SCROLL_EFFECT_DOL_OFFSET,
        )
        + 4
    )
    image[0x420:0x424] = boot_dol_offset.to_bytes(4, "big")
    callsite = boot_dol_offset + hook.HOOK_CALLSITE_DOL_OFFSET
    image[callsite:callsite + 4] = hook.HOOK_ORIGINAL_CALL
    convoy = boot_dol_offset + hook.EARLY_CONVOY_DOL_OFFSET
    image[convoy:convoy + 4] = hook.EARLY_CONVOY_ORIGINAL
    item_hook = boot_dol_offset + hook.ITEM_GET_FUNCTION_DOL_OFFSET
    image[item_hook:item_hook + 4] = hook.ITEM_GET_ORIGINAL
    promotion_usable = boot_dol_offset + hook.ARMS_SCROLL_UFX_TABLE_DOL_OFFSET
    image[promotion_usable:promotion_usable + 4] = hook.ARMS_SCROLL_USABLE_ORIGINAL
    promotion_effect = boot_dol_offset + hook.ARMS_SCROLL_EFFECT_DOL_OFFSET
    image[promotion_effect:promotion_effect + 4] = hook.ARMS_SCROLL_EFFECT_ORIGINAL
    image_path.write_bytes(image)

    hook.patch_receive_hook(str(image_path), force_difficulty=2)

    patched = image_path.read_bytes()
    cave = boot_dol_offset + hook.HOOK_DOL_OFFSET
    assert patched[callsite:callsite + 4] == hook.HOOK_BRANCH
    assert patched[convoy:convoy + 4] == hook.EARLY_CONVOY_PATCH
    assert patched[item_hook:item_hook + 4] == hook.ITEM_HOOK_BRANCH
    assert patched[promotion_usable:promotion_usable + 4] == hook.ARMS_SCROLL_USABLE_PATCH
    assert patched[promotion_effect:promotion_effect + 4] == hook.MASTER_SEAL_EFFECT
    assert patched[cave + 0x3A0:cave + 0x3A4] == hook.HOOK_MAGIC
    assert patched[cave + hook.HOOK_DIFFICULTY_CONFIG_OFFSET] == 2


def test_physical_check_bitfield_decodes_all_words():
    blobs = {
        hook.CHECK_DATA_ADDRESS: hook.CHECK_SIGNATURE,
        hook.CHECK_BITS_ADDRESS: (1 << 3).to_bytes(4, "big") + (1 << 9).to_bytes(4, "big"),
    }

    def read(address, size):
        return blobs.get(address, bytes(size))

    assert hook.read_physical_check_markers(read) == {3, 41}


def test_hook_defaults_to_game_difficulty_choice_and_waits_for_turn_one():
    payload = hook._hook_payload()
    assert payload[hook.HOOK_DIFFICULTY_CONFIG_OFFSET] == 0xFF
    # lis r11,0x8033 / lbz r0,0x071b(r11) / cmplwi r0,0
    assert bytes.fromhex("3D608033880B071B28000000") in payload
    # The selected-unit pointer must be null for three quiet seconds. It stays
    # populated throughout movement and combat animation resolution.
    assert bytes.fromhex("3D608033616B07B8800B000028000000") in payload
    # Ike-only predicate compares the candidate UnitData pointer to Ike's slot,
    # then requires the current class to expose a promotion target.
    assert bytes.fromhex("3C80802B608414E47C032000") in payload


def test_forced_difficulty_rejects_invalid_values():
    import pytest

    with pytest.raises(ValueError, match="difficulty"):
        hook._hook_payload(4)


def test_runtime_mailbox_queues_state_last():
    memory = bytearray(0x20)
    writes = []

    def write(address, value):
        offset = address - hook.HOOK_MAILBOX_ADDRESS
        memory[offset:offset + len(value)] = value
        writes.append((offset, bytes(value)))

    memory[:4] = hook.HOOK_MAGIC
    hook.queue_native_item(write, 0x80901234, 7)
    assert writes[-1] == (4, hook.STATE_PENDING.to_bytes(4, "big"))
    assert int.from_bytes(memory[8:12], "big") == 0x80901234
    assert int.from_bytes(memory[12:16], "big") == 7


def test_delivery_ready_is_hook_owned_and_survives_request_clear():
    memory = bytearray(0x20)
    memory[:4] = hook.HOOK_MAGIC
    memory[hook.MAILBOX_DELIVERY_READY_OFFSET:hook.MAILBOX_DELIVERY_READY_OFFSET + 4] = (
        1
    ).to_bytes(4, "big")

    def read(address, size):
        offset = address - hook.HOOK_MAILBOX_ADDRESS
        return bytes(memory[offset:offset + size])

    def write(address, value):
        offset = address - hook.HOOK_MAILBOX_ADDRESS
        memory[offset:offset + len(value)] = value

    assert hook.read_delivery_ready(read)
    hook.clear_mailbox(write)
    assert hook.read_delivery_ready(read)


def test_native_hook_requires_live_player_phase_process():
    payload = hook._hook_payload()
    # lis/ori r3, 0x8026:F643 loads the retail E_BMapPlph process name.
    assert bytes.fromhex("3C6080266063F643") in payload
