# Support policy

The maintainer supports the current stable release on `main` and accepts
reproducible beta reports from `beta` while actively involved with the project.
This is a volunteer project and has no guaranteed response-time SLA.

Before opening an issue:

1. Read `INSTALL.md` and the current `RELEASE_NOTES.md`.
2. Confirm Archipelago 0.6.7+, Java 17+, a supported clean `GFEE01` image, and a
   current Dolphin build.
3. Confirm the `.apfe9`, randomized ISO, room, and slot name all came from the
   same generation.
4. Run `sha256sum -c SHA256SUMS` where available.
5. Reproduce without Gecko codes, save states, unrelated patches, or cheats.

A useful bug report includes:

- stable or beta, APWorld version, and checksum;
- Archipelago, Java, Dolphin, and operating-system versions;
- chapter, turn, difficulty, YAML options, and delivery target;
- exact client log/error text and minimal steps;
- whether the problem reproduces from an in-game save.

Never attach a ROM, extracted game data, memory card, copyrighted screenshot
dump, server password, private key, or private multiworld archive. Small normal
screenshots showing a UI symptom are acceptable when permitted by the host's
rules.
