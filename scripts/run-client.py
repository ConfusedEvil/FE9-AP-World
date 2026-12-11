#!/usr/bin/env python3
"""Development launcher that loads only the FE9 Archipelago world."""

import os
import sys
import unittest  # Archipelago uses this marker to honor AP_TEST_WORLDS.

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("AP_TEST_WORLDS", "fe9")
os.environ.setdefault("SKIP_REQUIREMENTS_UPDATE", "1")
os.environ.setdefault("DME_DOLPHIN_PROCESS_NAME", "ld-linux-x86-64")
sys.path.insert(0, os.path.join(PROJECT_ROOT, "vendor", "archipelago"))

from worlds.fe9.client import main


if __name__ == "__main__":
    main(*sys.argv[1:])
