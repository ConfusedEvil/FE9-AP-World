from worlds.fe9 import launcher


def write_seed_header(path, title):
    path.write_bytes(b"GFEE01" + b"\0" * (0x20 - 6) + title.encode("ascii").ljust(0x40, b"\0"))


def test_parse_freecord_connection_uri():
    host, player, password = launcher.parse_connection_uri(
        "archipelago://archipelago.gg:38877?game=Fire%20Emblem%3A%20Path%20of%20Radiance&name=ConfusedEvil"
    )
    assert host == "archipelago.gg:38877"
    assert player == "ConfusedEvil"
    assert password is None


def test_finds_matching_existing_iso_next_to_player_file(tmp_path):
    seed = tmp_path / "P1_Test.apfe9"
    seed.touch()
    clean = tmp_path / "Fire Emblem - Path of Radiance (USA).iso"
    write_seed_header(clean, "Fire Emblem: Path of Radiance")
    randomized = tmp_path / "FE9-AP-Test.iso"
    write_seed_header(randomized, "FE9 ARCHIPELAGO ABC123")

    assert launcher.find_seed_rom(str(seed), "FE9 ARCHIPELAGO ABC123") == str(randomized)


def test_unused_output_never_overwrites_existing_file(tmp_path):
    seed = tmp_path / "P1_Test.apfe9"
    seed.touch()
    (tmp_path / "P1_Test.iso").touch()
    (tmp_path / "P1_Test-2.iso").touch()

    assert launcher.unused_output_path(str(seed)) == str(tmp_path / "P1_Test-3.iso")
