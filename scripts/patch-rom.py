#!/usr/bin/env python3
"""Create a seed-randomized FE9 ISO from a verified clean GFEE01 image."""

import argparse
import os
import sys
import unittest  # Archipelago honors AP_TEST_WORLDS while importing worlds.

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("AP_TEST_WORLDS", "fe9")
os.environ.setdefault("SKIP_REQUIREMENTS_UPDATE", "1")
sys.path.insert(0, os.path.join(PROJECT_ROOT, "vendor", "archipelago"))

from worlds.fe9.rom import patch_rom


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed_file", help="generated .apfe9 player file")
    parser.add_argument("clean_rom", help="verified clean GFEE01 ISO")
    parser.add_argument("output_rom", help="new seed-randomized ISO to create")
    args = parser.parse_args()
    payload = patch_rom(args.seed_file, args.clean_rom, args.output_rom)
    print(f"Created {args.output_rom}")
    print(f"Seed token: {payload['seed_token']}")


if __name__ == "__main__":
    main()
