# Contributing

Thank you for helping improve the FE9 APWorld. By submitting a contribution,
you confirm that you have the right to provide it under the repository's MIT
license and that it contains no Nintendo/game data, secrets, or incompatible
third-party code.

## Workflow

1. Target `beta`, not `main`.
2. Explain the player-visible behavior and why the change is safe.
3. Add or update automated tests and documentation.
4. Run `scripts/audit-publication.py` and `scripts/test.sh`.
5. For randomizer changes, run `scripts/build-yune-headless.sh`, rebuild a test
   ISO locally, and report the audits performed without sharing that ISO.
6. Disclose copied/adapted code and AI assistance in the pull request.

Do not submit ROMs, ISOs, extracted files, videos, audio, textures, models,
memory cards, save states, keys, proprietary SDK material, or reverse-engineer
database files. Do not disguise such data in archives or generated binaries.

## Review expectations

The maintainer must be able to explain and support accepted behavior. Changes
may be declined when they cannot be tested, understood, licensed, maintained,
or made safe for existing saves and multiworlds. Be courteous during review;
technical disagreement is welcome, personal hostility is not.
