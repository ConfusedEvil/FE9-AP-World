"""First-run configuration and one-click launching for the FE9 client."""

from __future__ import annotations

import glob
import json
import logging
import os
import shutil
import urllib.parse
import zipfile
from dataclasses import dataclass
from pathlib import Path

import Utils

from .rom import is_seed_rom, patch_rom

SETTINGS_CATEGORY = "fe9"
logger = logging.getLogger("Client")


class SetupCancelled(Exception):
    """The player closed a required first-run file picker."""


@dataclass(frozen=True)
class LaunchPlan:
    seed_file: str
    rom: str
    dolphin: str


def saved_setting(key: str) -> str | None:
    value = Utils.persistent_load().get(SETTINGS_CATEGORY, {}).get(key)
    return value if isinstance(value, str) and value else None


def save_setting(key: str, value: str) -> None:
    Utils.persistent_store(SETTINGS_CATEGORY, key, os.path.abspath(value))


def parse_connection_uri(uri: str) -> tuple[str, str | None, str | None]:
    parsed = urllib.parse.urlparse(uri)
    if parsed.scheme != "archipelago" or not parsed.hostname:
        raise ValueError("invalid Archipelago connection link")
    host = parsed.hostname
    if parsed.port:
        host = f"{host}:{parsed.port}"
    query = urllib.parse.parse_qs(parsed.query)
    player_name = query.get("name", [None])[0]
    password = urllib.parse.unquote(parsed.password) if parsed.password else None
    return host, player_name, password


def resolve_seed_for_uri(player_name: str | None = None) -> str:
    saved = saved_setting("last_seed_file")
    if saved and os.path.isfile(saved):
        try:
            with zipfile.ZipFile(saved) as archive:
                payload = json.loads(archive.read("client.json"))
            if not player_name or payload.get("slot_name") == player_name:
                return saved
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            pass
    selected = Utils.open_filename(
        "Select the .apfe9 file downloaded for this room",
        (("Path of Radiance player file", ("*.apfe9",)),),
    )
    if not selected:
        raise SetupCancelled
    return os.path.abspath(selected)


def remember_seed(seed_file: str) -> None:
    save_setting("last_seed_file", seed_file)


def find_seed_rom(seed_file: str, rom_title: str) -> str | None:
    """Find this seed's already-built image without reading whole ISO files."""
    directory = Path(seed_file).resolve().parent
    preferred = directory / f"{Path(seed_file).stem}.iso"
    candidates = [preferred]
    try:
        candidates.extend(path for path in directory.glob("*.iso") if path != preferred)
    except OSError:
        pass
    for candidate in candidates:
        if is_seed_rom(str(candidate), rom_title):
            return str(candidate)
    return None


def unused_output_path(seed_file: str) -> str:
    directory = Path(seed_file).resolve().parent
    stem = Path(seed_file).stem
    candidate = directory / f"{stem}.iso"
    suffix = 2
    while candidate.exists():
        candidate = directory / f"{stem}-{suffix}.iso"
        suffix += 1
    return str(candidate)


def _first_file(candidates: list[str | None]) -> str | None:
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return os.path.abspath(candidate)
    return None


def find_dolphin() -> str | None:
    candidates: list[str | None] = [saved_setting("dolphin")]
    candidates.extend(shutil.which(name) for name in ("Dolphin.exe", "dolphin-emu", "dolphin"))
    if os.name == "nt":
        program_files = [
            os.environ.get("ProgramFiles"),
            os.environ.get("ProgramFiles(x86)"),
            os.environ.get("LOCALAPPDATA"),
        ]
        for root in program_files:
            if root:
                candidates.extend(
                    [
                        os.path.join(root, "Dolphin", "Dolphin.exe"),
                        os.path.join(root, "Dolphin-x64", "Dolphin.exe"),
                        os.path.join(root, "Dolphin Emulator", "Dolphin.exe"),
                    ]
                )
    else:
        home = os.path.expanduser("~")
        candidates.extend(
            [
                "/usr/bin/dolphin-emu",
                "/usr/local/bin/dolphin-emu",
                *sorted(glob.glob(os.path.join(home, "Applications", "Dolphin*.AppImage"))),
                *sorted(glob.glob(os.path.join(home, ".local", "bin", "dolphin*"))),
            ]
        )
    return _first_file(candidates)


def select_dolphin(force: bool = False) -> str:
    dolphin = None if force else find_dolphin()
    if not dolphin:
        executable_filter = ("*.exe",) if os.name == "nt" else ("*",)
        dolphin = Utils.open_filename(
            "Select the Dolphin executable (this choice will be remembered)",
            (
                ("Dolphin executable", executable_filter),
                ("All files", ("*",)),
            ),
            saved_setting("dolphin") or "",
        )
    if not dolphin:
        raise SetupCancelled
    dolphin = os.path.abspath(dolphin)
    if not os.path.isfile(dolphin):
        raise ValueError(f"Dolphin executable was not found: {dolphin}")
    save_setting("dolphin", dolphin)
    return dolphin


def find_java() -> str | None:
    candidates: list[str | None] = [
        saved_setting("java"),
        os.environ.get("FE9_AP_JAVA"),
        shutil.which("java"),
        shutil.which("java.exe"),
    ]
    if os.name == "nt":
        for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
            if not root:
                continue
            for pattern in (
                os.path.join(root, "Eclipse Adoptium", "jdk-*", "bin", "java.exe"),
                os.path.join(root, "Java", "jdk-*", "bin", "java.exe"),
                os.path.join(root, "Microsoft", "jdk-*", "bin", "java.exe"),
            ):
                candidates.extend(sorted(glob.glob(pattern), reverse=True))
    return _first_file(candidates)


def select_java() -> str:
    java = find_java()
    if not java:
        executable_filter = ("java.exe", "*.exe") if os.name == "nt" else ("java", "*")
        java = Utils.open_filename(
            "Select Java 17 or newer",
            (
                ("Java executable", executable_filter),
                ("All files", ("*",)),
            ),
            saved_setting("java") or "",
        )
    if not java:
        raise SetupCancelled
    java = os.path.abspath(java)
    if not os.path.isfile(java):
        raise ValueError(f"Java executable was not found: {java}")
    save_setting("java", java)
    return java


def select_clean_iso(force: bool = False) -> str:
    clean_iso = None if force else saved_setting("clean_iso")
    if clean_iso and not os.path.isfile(clean_iso):
        clean_iso = None
    if not clean_iso:
        clean_iso = Utils.open_filename(
            "Select your clean North American Path of Radiance ISO",
            (("GameCube ISO", ("*.iso",)),),
            saved_setting("clean_iso") or "",
        )
    if not clean_iso:
        raise SetupCancelled
    return os.path.abspath(clean_iso)


def prepare_launch(
    seed_file: str,
    rom_title: str,
    *,
    force_configure: bool = False,
) -> LaunchPlan:
    """Resolve first-run settings, build when necessary, and return launch paths."""
    seed_file = os.path.abspath(seed_file)
    dolphin = select_dolphin(force_configure)
    existing_rom = None if force_configure else find_seed_rom(seed_file, rom_title)
    if existing_rom:
        logger.info("Using existing randomized ISO %s.", existing_rom)
        return LaunchPlan(seed_file, existing_rom, dolphin)

    clean_iso = select_clean_iso(force_configure)
    java = select_java()
    output_rom = unused_output_path(seed_file)
    Utils.messagebox(
        "Building Path of Radiance seed",
        "Archipelago will now create the randomized ISO. This can take several minutes. "
        "The clean ISO will not be changed.",
    )
    try:
        payload = patch_rom(seed_file, clean_iso, output_rom, java)
    except ValueError:
        # A moved or incorrect saved ISO should lead back to a useful picker on the
        # next attempt instead of permanently poisoning one-click startup.
        Utils.persistent_store(SETTINGS_CATEGORY, "clean_iso", "")
        raise
    save_setting("clean_iso", clean_iso)
    logger.info("Created randomized ISO %s (%s).", output_rom, payload["seed_token"])
    return LaunchPlan(seed_file, output_rom, dolphin)
