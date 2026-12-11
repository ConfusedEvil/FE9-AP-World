"""Legal clean-image verification and seed tagging for GFEE01."""

import binascii
import json
import os
import subprocess
import tempfile
import zipfile
from collections.abc import Callable
from collections.abc import Mapping
from importlib.resources import as_file, files

from .data import PATCH_PROTOCOL, SUPPORTED_PATCH_PROTOCOLS
from .hook import patch_receive_hook

GAME_ID = b"GFEE01"
BASE_ROM_SIZE = 1_459_978_240
BASE_ROM_CRC32 = 0xF24CB38A
DISC_TITLE_OFFSET = 0x20
DISC_TITLE_SIZE = 0x40


def crc32_file(path: str, progress: Callable[[int], None] | None = None) -> int:
    checksum = 0
    processed = 0
    with open(path, "rb") as stream:
        while chunk := stream.read(8 * 1024 * 1024):
            checksum = binascii.crc32(chunk, checksum)
            processed += len(chunk)
            if progress:
                progress(processed)
    return checksum & 0xFFFFFFFF


def read_client_payload(seed_file: str) -> dict:
    with zipfile.ZipFile(seed_file) as archive:
        payload = json.loads(archive.read("client.json"))
    if payload.get("protocol") not in SUPPORTED_PATCH_PROTOCOLS or not payload.get("seed_token"):
        raise ValueError(
            "this patcher requires a supported FE9 .apfe9 protocol "
            f"({', '.join(map(str, sorted(SUPPORTED_PATCH_PROTOCOLS)))})"
        )
    return payload


def verify_clean_rom(path: str) -> None:
    if os.path.getsize(path) != BASE_ROM_SIZE:
        raise ValueError(f"clean GFEE01 image must be {BASE_ROM_SIZE} bytes")
    with open(path, "rb") as stream:
        if stream.read(len(GAME_ID)) != GAME_ID:
            raise ValueError("input image is not the North American GFEE01 release")
    checksum = crc32_file(path)
    if checksum != BASE_ROM_CRC32:
        raise ValueError(
            f"clean image CRC32 is {checksum:08X}; expected {BASE_ROM_CRC32:08X}"
        )


def is_seed_rom(path: str, expected_title: str) -> bool:
    """Return whether *path* is the randomized image for this player seed."""
    try:
        with open(path, "rb") as stream:
            if stream.read(len(GAME_ID)) != GAME_ID:
                return False
            stream.seek(DISC_TITLE_OFFSET)
            title = stream.read(DISC_TITLE_SIZE).split(b"\0", 1)[0].decode("ascii")
    except (OSError, UnicodeDecodeError):
        return False
    return title == expected_title


def run_seed_randomizer(
    clean_rom: str,
    output_rom: str,
    seed: str,
    java_executable: str | None = None,
    randomization: Mapping[str, object] | None = None,
) -> None:
    java = java_executable or os.environ.get("FE9_AP_JAVA", "java")
    settings = randomization or {}
    java_properties = [
        f"-Dfe9.ap.enemyClasses={str(bool(settings.get('enemy_classes', True))).lower()}",
        f"-Dfe9.ap.playerClasses={str(bool(settings.get('playable_classes', False))).lower()}",
        f"-Dfe9.ap.growthMode={settings.get('growths', 'vanilla')}",
        f"-Dfe9.ap.chapterRewards={str(bool(settings.get('chapter_rewards', True))).lower()}",
        f"-Dfe9.ap.shops={str(bool(settings.get('weapon_and_item_shops', True))).lower()}",
        f"-Dfe9.ap.removeAshnardBlessing={str(bool(settings.get('remove_ashnard_blessing', False))).lower()}",
    ]
    jar_resource = files(__package__).joinpath("yune", "fe9-randomizer.jar")
    try:
        with as_file(jar_resource) as jar_path:
            completed = subprocess.run(
                [java, *java_properties, "-jar", str(jar_path), clean_rom, output_rom, seed],
                check=False,
                capture_output=True,
                text=True,
            )
    except FileNotFoundError as error:
        raise RuntimeError(
            "Java 17 or newer is required to build the randomized FE9 ISO; "
            "set FE9_AP_JAVA to its java executable"
        ) from error
    if completed.stdout.strip():
        __import__("logging").getLogger("Client").info(completed.stdout.strip())
    if completed.returncode:
        details = completed.stderr.strip() or completed.stdout.strip()
        if len(details) > 3000:
            details = details[-3000:]
        message = f"FE9 seed randomizer failed with exit code {completed.returncode}"
        if details:
            message += f":\n\n{details}"
        raise RuntimeError(message)


def patch_rom(
    seed_file: str,
    clean_rom: str,
    output_rom: str,
    java_executable: str | None = None,
) -> dict:
    payload = read_client_payload(seed_file)
    verify_clean_rom(clean_rom)
    if os.path.abspath(clean_rom) == os.path.abspath(output_rom):
        raise ValueError("output image must be different from the clean input image")
    os.makedirs(os.path.dirname(os.path.abspath(output_rom)), exist_ok=True)
    randomizer_seed = payload.get("randomizer_seed")
    if not randomizer_seed:
        raise ValueError("generated FE9 player file has no randomizer seed")
    title = payload["rom_title"].encode("ascii")
    if len(title) >= DISC_TITLE_SIZE:
        raise ValueError("generated disc title does not fit the GameCube header")

    output_directory = os.path.dirname(os.path.abspath(output_rom))
    descriptor, temporary_output = tempfile.mkstemp(
        prefix=".fe9-ap-", suffix=".partial.iso", dir=output_directory
    )
    os.close(descriptor)
    os.unlink(temporary_output)
    try:
        run_seed_randomizer(
            clean_rom,
            temporary_output,
            randomizer_seed,
            java_executable,
            payload.get("randomization"),
        )
        patch_receive_hook(
            temporary_output,
            force_difficulty=payload.get("forced_difficulty"),
        )
        with open(temporary_output, "r+b") as stream:
            stream.seek(DISC_TITLE_OFFSET)
            stream.write(title.ljust(DISC_TITLE_SIZE, b"\0"))
        os.replace(temporary_output, output_rom)
    finally:
        for leftover in (temporary_output, temporary_output + ".loadout-fix.tmp"):
            try:
                os.unlink(leftover)
            except FileNotFoundError:
                pass
    return payload
