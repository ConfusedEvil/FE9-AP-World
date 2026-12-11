"""Installation and runtime mailbox ABI for FE9's native receive hook."""

from collections.abc import Callable
from importlib.resources import as_file, files


HOOK_VIRTUAL_ADDRESS = 0x80004BE0
HOOK_DOL_OFFSET = 0x1BE0
HOOK_CALLSITE_ADDRESS = 0x80014E64
HOOK_CALLSITE_DOL_OFFSET = 0x11DC4
HOOK_MAILBOX_ADDRESS = 0x80004F80
HOOK_DIFFICULTY_CONFIG_OFFSET = 0x39C
ITEM_HOOK_ADDRESS = 0x80004FA0
ITEM_GET_FUNCTION_ADDRESS = 0x800BA69C
ITEM_GET_FUNCTION_DOL_OFFSET = 0xB75FC
ITEM_GET_ORIGINAL = bytes.fromhex("9421FFE0")
CHECK_DATA_ADDRESS = 0x80005050
CHECK_SIGNATURE = b"APCK"
CHECK_BITS_ADDRESS = CHECK_DATA_ADDRESS + 4
CHECK_BITS_SIZE = 8
IKE_PROMOTION_USABLE_ADDRESS = 0x80005070

# The repurposed Arms Scroll keeps its unique IID and inventory icon, but its
# use-effect table is redirected to an Ike-only predicate and FE9's retail
# Master Seal effect. These are data pointers inside the supported boot.dol.
ARMS_SCROLL_UFX_TABLE_DOL_OFFSET = 0x293764
ARMS_SCROLL_USABLE_ORIGINAL = bytes.fromhex("80196268")
ARMS_SCROLL_USABLE_PATCH = IKE_PROMOTION_USABLE_ADDRESS.to_bytes(4, "big")
ARMS_SCROLL_EFFECT_DOL_OFFSET = 0x293770
ARMS_SCROLL_EFFECT_ORIGINAL = bytes.fromhex("80196194")
MASTER_SEAL_EFFECT = bytes.fromhex("80196704")

EARLY_CONVOY_ADDRESS = 0x8014D8E0
EARLY_CONVOY_DOL_OFFSET = 0x14A840
EARLY_CONVOY_ORIGINAL = bytes.fromhex("38600000")
EARLY_CONVOY_PATCH = bytes.fromhex("38600001")

HOOK_MAGIC = b"APF9"
HOOK_ORIGINAL_CALL = bytes.fromhex("4BFF18F1")

MAILBOX_STATE_OFFSET = 0x04
MAILBOX_IID_POINTER_OFFSET = 0x08
MAILBOX_SEQUENCE_OFFSET = 0x0C
MAILBOX_DELIVERY_READY_OFFSET = 0x18
MAILBOX_SIZE = 0x20

STATE_EMPTY = 0
STATE_PENDING = 1
STATE_RUNNING = 2
STATE_INVOKED = 3
STATE_REJECTED = 4


def encode_branch(source: int, target: int, link: bool = True) -> bytes:
    """Encode a relative PowerPC branch within the 26-bit branch range."""
    displacement = target - source
    if source % 4 or target % 4 or not -(1 << 25) <= displacement < (1 << 25):
        raise ValueError("PowerPC branch target is unaligned or out of range")
    instruction = 0x48000000 | (displacement & 0x03FFFFFC) | int(link)
    return instruction.to_bytes(4, "big")


HOOK_BRANCH = encode_branch(HOOK_CALLSITE_ADDRESS, HOOK_VIRTUAL_ADDRESS)
ITEM_HOOK_BRANCH = encode_branch(
    ITEM_GET_FUNCTION_ADDRESS, ITEM_HOOK_ADDRESS, link=False
)


def _hook_payload(force_difficulty: int | None = None) -> bytes:
    resource = files(__package__).joinpath("hooks", "receive_hook.bin")
    with as_file(resource) as path:
        payload = bytearray(path.read_bytes())
    if force_difficulty is not None:
        if force_difficulty not in range(4):
            raise ValueError("forced FE9 difficulty must be 0 (Normal) through 3 (Easy)")
        payload[HOOK_DIFFICULTY_CONFIG_OFFSET] = force_difficulty
    return bytes(payload)


def patch_receive_hook(image_path: str, force_difficulty: int | None = None) -> None:
    """Install the GFEE01 hook into boot.dol inside a generated disc image."""
    payload = _hook_payload(force_difficulty)
    if (
        len(payload) != 0x4C0
        or payload[0x3A0:0x3A4] != HOOK_MAGIC
        or payload[0x470:0x474] != CHECK_SIGNATURE
    ):
        raise RuntimeError("packaged FE9 receive hook has an invalid ABI")

    with open(image_path, "r+b") as image:
        image.seek(0x420)
        boot_dol_offset = int.from_bytes(image.read(4), "big")
        if boot_dol_offset <= 0:
            raise RuntimeError("generated image has no valid boot.dol offset")

        image.seek(boot_dol_offset + HOOK_CALLSITE_DOL_OFFSET)
        current_call = image.read(4)
        if current_call not in {HOOK_ORIGINAL_CALL, HOOK_BRANCH}:
            raise RuntimeError(
                "generated GFEE01 executable does not match the supported revision "
                f"at receive-hook callsite ({current_call.hex().upper()})"
            )

        image.seek(boot_dol_offset + EARLY_CONVOY_DOL_OFFSET)
        current_convoy = image.read(4)
        if current_convoy not in {EARLY_CONVOY_ORIGINAL, EARLY_CONVOY_PATCH}:
            raise RuntimeError(
                "generated GFEE01 executable does not match the supported revision "
                f"at early-convoy patch ({current_convoy.hex().upper()})"
            )

        image.seek(boot_dol_offset + ITEM_GET_FUNCTION_DOL_OFFSET)
        current_item_hook = image.read(4)
        if current_item_hook not in {ITEM_GET_ORIGINAL, ITEM_HOOK_BRANCH}:
            raise RuntimeError(
                "generated GFEE01 executable does not match the supported revision "
                f"at AP item-hook callsite ({current_item_hook.hex().upper()})"
            )

        image.seek(boot_dol_offset + ARMS_SCROLL_UFX_TABLE_DOL_OFFSET)
        current_usable = image.read(4)
        if current_usable not in {ARMS_SCROLL_USABLE_ORIGINAL, ARMS_SCROLL_USABLE_PATCH}:
            raise RuntimeError(
                "generated GFEE01 executable does not match the supported revision "
                f"at Ike-promotion predicate ({current_usable.hex().upper()})"
            )
        image.seek(boot_dol_offset + ARMS_SCROLL_EFFECT_DOL_OFFSET)
        current_effect = image.read(4)
        if current_effect not in {ARMS_SCROLL_EFFECT_ORIGINAL, MASTER_SEAL_EFFECT}:
            raise RuntimeError(
                "generated GFEE01 executable does not match the supported revision "
                f"at Ike-promotion effect ({current_effect.hex().upper()})"
            )

        image.seek(boot_dol_offset + HOOK_DOL_OFFSET)
        current_hook = image.read(len(payload))
        if current_hook != payload and any(current_hook):
            raise RuntimeError("GFEE01 receive-hook code cave is not empty")

        image.seek(boot_dol_offset + HOOK_DOL_OFFSET)
        image.write(payload)
        image.seek(boot_dol_offset + HOOK_CALLSITE_DOL_OFFSET)
        image.write(HOOK_BRANCH)
        image.seek(boot_dol_offset + EARLY_CONVOY_DOL_OFFSET)
        image.write(EARLY_CONVOY_PATCH)
        image.seek(boot_dol_offset + ITEM_GET_FUNCTION_DOL_OFFSET)
        image.write(ITEM_HOOK_BRANCH)
        image.seek(boot_dol_offset + ARMS_SCROLL_UFX_TABLE_DOL_OFFSET)
        image.write(ARMS_SCROLL_USABLE_PATCH)
        image.seek(boot_dol_offset + ARMS_SCROLL_EFFECT_DOL_OFFSET)
        image.write(MASTER_SEAL_EFFECT)
        image.flush()


def validate_receive_hook(read: Callable[[int, int], bytes]) -> bool:
    """Return whether the running game exposes the expected mailbox ABI."""
    return read(HOOK_MAILBOX_ADDRESS, len(HOOK_MAGIC)) == HOOK_MAGIC


def read_mailbox_state(read: Callable[[int, int], bytes]) -> int:
    if not validate_receive_hook(read):
        raise RuntimeError("the running ISO does not contain the FE9 receive hook")
    return int.from_bytes(
        read(HOOK_MAILBOX_ADDRESS + MAILBOX_STATE_OFFSET, 4), "big"
    )


def read_delivery_ready(read: Callable[[int, int], bytes]) -> bool:
    """Return whether FE9 is at a quiet, interactive player-phase map state."""
    if not validate_receive_hook(read):
        return False
    return int.from_bytes(
        read(HOOK_MAILBOX_ADDRESS + MAILBOX_DELIVERY_READY_OFFSET, 4), "big"
    ) == 1


def read_physical_check_markers(read: Callable[[int, int], bytes]) -> set[int]:
    if read(CHECK_DATA_ADDRESS, len(CHECK_SIGNATURE)) != CHECK_SIGNATURE:
        return set()
    raw = read(CHECK_BITS_ADDRESS, CHECK_BITS_SIZE)
    if len(raw) != CHECK_BITS_SIZE:
        raise RuntimeError("could not read FE9 physical-check bitfield")
    words = (int.from_bytes(raw[:4], "big"), int.from_bytes(raw[4:], "big"))
    return {
        index
        for index in range(60)
        if words[index // 32] & (1 << (index % 32))
    }


def clear_mailbox(write: Callable[[int, bytes], None]) -> None:
    # Preserve the hook-owned delivery-ready word at +0x18. The external
    # client owns only state, request, sequence, and quiet-frame fields.
    write(HOOK_MAILBOX_ADDRESS + MAILBOX_STATE_OFFSET, bytes(0x10))


def queue_native_item(
    write: Callable[[int, bytes], None], iid_pointer: int, sequence: int
) -> None:
    """Publish one item request; state is written last as the commit word."""
    # FE9's packed string pool does not align every IID identifier.
    if not 0x80000000 <= iid_pointer < 0x81800000:
        raise ValueError(f"invalid loaded FE9 IID pointer: {iid_pointer:#x}")
    if not 0 <= sequence <= 0xFFFFFFFF:
        raise ValueError(f"invalid FE9 receive sequence: {sequence}")
    write(
        HOOK_MAILBOX_ADDRESS + MAILBOX_IID_POINTER_OFFSET,
        iid_pointer.to_bytes(4, "big") + sequence.to_bytes(4, "big"),
    )
    write(
        HOOK_MAILBOX_ADDRESS + MAILBOX_STATE_OFFSET,
        STATE_PENDING.to_bytes(4, "big"),
    )
