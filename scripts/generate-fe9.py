#!/usr/bin/env python3
"""Run Archipelago generation with only FE9 and test fixture worlds loaded."""

import os
import sys
import unittest  # Archipelago uses this marker to honor AP_TEST_WORLDS.

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AP_ROOT = os.path.join(PROJECT_ROOT, "vendor", "archipelago")
os.environ.setdefault("AP_TEST_WORLDS", "fe9")
os.environ.setdefault("SKIP_REQUIREMENTS_UPDATE", "1")
sys.path.insert(0, AP_ROOT)
os.chdir(AP_ROOT)

import Generate
from Main import main as generate_multiworld


if __name__ == "__main__":
    args, seed = Generate.main()
    generate_multiworld(args, seed)
