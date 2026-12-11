#!/usr/bin/env python3
"""Fail if the public tree or APWorld contains private/copyrighted game data."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_ROOTS = {"rom", "work", "tools", "vendor", "output", ".venv"}
FORBIDDEN_SUFFIXES = {
    ".iso", ".gcm", ".rvz", ".wbfs", ".wia", ".nkit", ".dol", ".rel",
    ".thp", ".cmp", ".cms", ".arc", ".7z", ".sav", ".raw", ".gci", ".dtm",
}
MAX_PUBLIC_FILE = 20 * 1024 * 1024
SECRET_PATTERNS = {
    "private key": re.compile(r"BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY"),
    "GitHub token": re.compile(r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    "embedded LAN credential": re.compile(r"192\.168\.\d+\.\d+.*(?:pass|password)", re.I),
}


def candidate_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return sorted(ROOT / raw.decode() for raw in result.stdout.split(b"\0") if raw)


def audit_paths(paths: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in paths:
        relative = path.relative_to(ROOT)
        if relative.parts[0] in FORBIDDEN_ROOTS:
            errors.append(f"forbidden private path is publishable: {relative}")
        if path.suffix.lower() in FORBIDDEN_SUFFIXES or ".nkit" in path.name.lower():
            errors.append(f"forbidden game/disc file is publishable: {relative}")
        if path.is_file() and path.stat().st_size > MAX_PUBLIC_FILE:
            errors.append(f"public file exceeds 20 MiB review limit: {relative}")
        if not path.is_file() or path.suffix.lower() in {".jar", ".apworld", ".bin"}:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(content):
                errors.append(f"possible {label} in {relative}")
    return errors


def audit_release() -> list[str]:
    errors: list[str] = []
    release = ROOT / "dist" / "fe9.apworld"
    checksums = ROOT / "dist" / "SHA256SUMS"
    if not release.is_file() or not checksums.is_file():
        return ["dist/fe9.apworld and dist/SHA256SUMS must both be present"]

    expected_checksum = checksums.read_text(encoding="utf-8").split()[0]
    actual_checksum = hashlib.sha256(release.read_bytes()).hexdigest()
    if expected_checksum != actual_checksum:
        errors.append("dist/SHA256SUMS does not match dist/fe9.apworld")

    source_root = ROOT / "worlds" / "fe9"
    source_files = {
        path.relative_to(source_root).as_posix(): path
        for path in source_root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    with zipfile.ZipFile(release) as archive:
        archive_files = {
            name.removeprefix("fe9/"): name
            for name in archive.namelist()
            if name.startswith("fe9/") and not name.endswith("/")
        }
        if set(archive_files) != set(source_files):
            errors.append(
                "APWorld file list differs from worlds/fe9 source: "
                f"missing={sorted(set(source_files) - set(archive_files))}, "
                f"extra={sorted(set(archive_files) - set(source_files))}"
            )
        for relative in set(archive_files) & set(source_files):
            packaged = archive.read(archive_files[relative])
            source = source_files[relative].read_bytes()
            if relative == "archipelago.json":
                # Archipelago's canonical packager compacts this manifest and
                # appends its own package format fields. Require all published
                # source fields to survive unchanged and permit only those two
                # generated fields.
                source_manifest = json.loads(source)
                packaged_manifest = json.loads(packaged)
                generated = {"compatible_version", "version"}
                unexpected = set(packaged_manifest) - set(source_manifest) - generated
                mismatch = any(packaged_manifest.get(key) != value for key, value in source_manifest.items())
                if mismatch or unexpected or not generated.issubset(packaged_manifest):
                    errors.append("APWorld manifest differs from public source beyond canonical package metadata")
            elif packaged != source:
                errors.append(f"APWorld content differs from public source: {relative}")
            suffix = Path(relative).suffix.lower()
            if suffix in FORBIDDEN_SUFFIXES or ".nkit" in relative.lower():
                errors.append(f"forbidden game/disc file inside APWorld: {relative}")
    return errors


def audit_yune_overrides() -> list[str]:
    errors: list[str] = []
    override_root = ROOT / "third_party" / "yune" / "overrides"
    headless_root = ROOT / "third_party" / "yune" / "headless-src"
    if not (ROOT / "third_party" / "yune" / "LICENSE").is_file():
        errors.append("Yune MIT license is missing")
    if not list(override_root.rglob("*.java")) or not list(headless_root.glob("*.java")):
        errors.append("modified Yune and headless Java sources must be public")

    local_yune = ROOT / "vendor" / "yune"
    if (local_yune / ".git").is_dir():
        for override in override_root.rglob("*"):
            if not override.is_file():
                continue
            target = local_yune / override.relative_to(override_root)
            if not target.is_file() or target.read_bytes() != override.read_bytes():
                errors.append(f"public Yune override differs from local build input: {override.relative_to(override_root)}")
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=local_yune,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        published = {path.relative_to(override_root).as_posix() for path in override_root.rglob("*") if path.is_file()}
        for line in status:
            changed = line[3:].strip().strip('"')
            if changed.endswith(".java") and changed not in published:
                errors.append(f"local Yune Java modification is not published: {changed}")
    return errors


def main() -> int:
    errors = audit_paths(candidate_files()) + audit_release() + audit_yune_overrides()
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Publication audit passed: no game assets/secrets; APWorld matches public source.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
