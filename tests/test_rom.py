import json
import shutil
import zipfile
from types import SimpleNamespace

import pytest

from worlds.fe9 import rom


def test_randomizer_yaml_settings_become_java_properties(monkeypatch):
    calls = []
    monkeypatch.setattr(
        rom.subprocess,
        "run",
        lambda command, **kwargs: calls.append((command, kwargs))
        or SimpleNamespace(stdout="", stderr="", returncode=0),
    )
    rom.run_seed_randomizer(
        "clean.iso",
        "output.iso",
        "SEED",
        "java17",
        {
            "enemy_classes": False,
            "playable_classes": True,
            "growths": "delta",
            "chapter_rewards": False,
            "weapon_and_item_shops": False,
            "remove_ashnard_blessing": True,
        },
    )
    command = calls[0][0]
    assert command[0] == "java17"
    assert "-Dfe9.ap.enemyClasses=false" in command
    assert "-Dfe9.ap.playerClasses=true" in command
    assert "-Dfe9.ap.growthMode=delta" in command
    assert "-Dfe9.ap.chapterRewards=false" in command
    assert "-Dfe9.ap.shops=false" in command
    assert "-Dfe9.ap.removeAshnardBlessing=true" in command


def test_seed_tagger_verifies_and_preserves_payload(tmp_path, monkeypatch):
    clean = tmp_path / "clean.iso"
    clean.write_bytes(b"GFEE01" + b"\0" * 250)
    monkeypatch.setattr(rom, "BASE_ROM_SIZE", 256)
    monkeypatch.setattr(rom, "BASE_ROM_CRC32", rom.crc32_file(str(clean)))

    seed = tmp_path / "player.apfe9"
    payload = {
        "protocol": 5,
        "seed_token": "ABC123",
        "rom_title": "FE9 ARCHIPELAGO ABC123",
        "randomizer_seed": "DETERMINISTIC-SEED",
    }
    with zipfile.ZipFile(seed, "w") as archive:
        archive.writestr("client.json", json.dumps(payload))

    output = tmp_path / "patched.iso"
    monkeypatch.setattr(
        rom,
        "run_seed_randomizer",
        lambda source, target, _seed, _java=None, _settings=None: shutil.copyfile(source, target),
    )
    hook_calls = []
    monkeypatch.setattr(
        rom,
        "patch_receive_hook",
        lambda path, force_difficulty=None: hook_calls.append((path, force_difficulty)),
    )
    assert rom.patch_rom(str(seed), str(clean), str(output)) == payload
    assert len(hook_calls) == 1
    assert hook_calls[0][0].startswith(str(output.parent / ".fe9-ap-"))
    assert hook_calls[0][1] is None
    assert output.read_bytes()[0x20:0x60].rstrip(b"\0") == b"FE9 ARCHIPELAGO ABC123"
    assert clean.read_bytes()[0x20:0x60] == b"\0" * 64


def test_seed_tagger_passes_forced_difficulty_to_hook(tmp_path, monkeypatch):
    clean = tmp_path / "clean.iso"
    clean.write_bytes(b"GFEE01" + b"\0" * 250)
    monkeypatch.setattr(rom, "BASE_ROM_SIZE", 256)
    monkeypatch.setattr(rom, "BASE_ROM_CRC32", rom.crc32_file(str(clean)))

    seed = tmp_path / "player.apfe9"
    payload = {
        "protocol": 7,
        "seed_token": "ABC123",
        "rom_title": "FE9 ARCHIPELAGO ABC123",
        "randomizer_seed": "DETERMINISTIC-SEED",
        "forced_difficulty": 2,
    }
    with zipfile.ZipFile(seed, "w") as archive:
        archive.writestr("client.json", json.dumps(payload))

    monkeypatch.setattr(
        rom,
        "run_seed_randomizer",
        lambda source, target, _seed, _java=None, _settings=None: shutil.copyfile(source, target),
    )
    calls = []
    monkeypatch.setattr(
        rom,
        "patch_receive_hook",
        lambda path, force_difficulty=None: calls.append(force_difficulty),
    )
    rom.patch_rom(str(seed), str(clean), str(tmp_path / "output.iso"))
    assert calls == [2]


def test_seed_rom_identity_reads_only_header(tmp_path):
    image = tmp_path / "seed.iso"
    image.write_bytes(
        b"GFEE01"
        + b"\0" * (0x20 - 6)
        + b"FE9 ARCHIPELAGO ABC123".ljust(0x40, b"\0")
    )
    assert rom.is_seed_rom(str(image), "FE9 ARCHIPELAGO ABC123")
    assert not rom.is_seed_rom(str(image), "FE9 ARCHIPELAGO DIFFERENT")


def test_seed_tagger_rejects_in_place_patch(tmp_path, monkeypatch):
    clean = tmp_path / "clean.iso"
    clean.write_bytes(b"GFEE01" + b"\0" * 250)
    seed = tmp_path / "player.apfe9"
    with zipfile.ZipFile(seed, "w") as archive:
        archive.writestr("client.json", json.dumps({
            "protocol": 4,
            "seed_token": "ABC123",
            "rom_title": "FE9 AP ABC123",
            "randomizer_seed": "DETERMINISTIC-SEED",
        }))
    monkeypatch.setattr(rom, "BASE_ROM_SIZE", 256)
    monkeypatch.setattr(rom, "BASE_ROM_CRC32", rom.crc32_file(str(clean)))
    with pytest.raises(ValueError, match="different"):
        rom.patch_rom(str(seed), str(clean), str(clean))


def test_failed_randomizer_cleans_both_temporary_images(tmp_path, monkeypatch):
    clean = tmp_path / "clean.iso"
    clean.write_bytes(b"GFEE01" + b"\0" * 250)
    seed = tmp_path / "player.apfe9"
    with zipfile.ZipFile(seed, "w") as archive:
        archive.writestr("client.json", json.dumps({
            "protocol": 4,
            "seed_token": "ABC123",
            "rom_title": "FE9 AP ABC123",
            "randomizer_seed": "DETERMINISTIC-SEED",
        }))
    monkeypatch.setattr(rom, "BASE_ROM_SIZE", 256)
    monkeypatch.setattr(rom, "BASE_ROM_CRC32", rom.crc32_file(str(clean)))

    def fail_with_nested_temporary(_source, target, _seed, _java=None, _settings=None):
        open(target, "wb").close()
        open(target + ".loadout-fix.tmp", "wb").close()
        raise RuntimeError("simulated Java failure")

    monkeypatch.setattr(rom, "run_seed_randomizer", fail_with_nested_temporary)
    with pytest.raises(RuntimeError, match="simulated"):
        rom.patch_rom(str(seed), str(clean), str(tmp_path / "output.iso"))
    assert not list(tmp_path.glob(".fe9-ap-*"))
