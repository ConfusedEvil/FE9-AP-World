#!/usr/bin/env python3
"""Build only FE9 with Archipelago's canonical APWorld packager."""

import os
import sys
import unittest  # Archipelago honors AP_TEST_WORLDS while importing worlds.

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AP_ROOT = os.path.join(PROJECT_ROOT, "vendor", "archipelago")
os.environ.setdefault("AP_TEST_WORLDS", "fe9")
os.environ.setdefault("SKIP_REQUIREMENTS_UPDATE", "1")
sys.path.insert(0, AP_ROOT)
os.chdir(AP_ROOT)

from worlds.LauncherComponents import components


def main() -> None:
    builder = next(component for component in components if component.display_name == "Build APWorlds")
    assert builder.func is not None
    builder.func("Fire Emblem: Path of Radiance", "--skip_open_folder")


if __name__ == "__main__":
    main()
