# Resource manifest

Prepared 2026-09-03; publication metadata reviewed 2026-12-11.

## Verified source image

- Region/revision: North America
- Disc ID: `GFEE01`
- Size: `1,459,978,240` bytes
- CRC32: `F24CB38A`
- MD5: `4098af6d672eeae8749f9da67309c537`
- SHA-256: `8bb6742de58d916f322ae5fe49c418302321200c21b1f50d569d9135d3ddd2a0`
- Yune expected clean CRC32: `F24CB38A`

The source archive and ISO are stored under git-ignored `rom/`. An extracted
working filesystem is stored under git-ignored `work/vanilla/`.

## Reference sources

- `vendor/archipelago`: current Archipelago source, including APQuest and the
  current Wind Waker Dolphin client implementation. Revision
  `1e1efa3f5c8fd0a63df0d0f95ec6c824e413318a`.
- `vendor/yune`: Yune/Universal FE Randomizer source and FE9 ISO/data handlers.
  Revision `f0784e93c7455393a7dca5e3fff5af02d2f74568`.
- `vendor/dolphin-memory-engine`: native memory research tool source.
  Revision `b776fab4f9261b346493f3d629488e14c101addd`.
- `vendor/tww-apworld`: additional GameCube APWorld/client reference.
  Revision `d6ba1d8447659200c192c3be00f0a2be2ee10498`.
- `vendor/ghidra-gamecube-loader`: source for the installed GameCube DOL/REL
  loader. Revision `921504c9ddba6e8d9b3655b665a60f1a33306220`.
- `vendor/dolphin`: official Dolphin source used to verify the named-pipe input
  protocol and controller behavior. Revision
  `ca8c6ee45e419296226e4da8c2b2adaaf54e0299`.
- `vendor/fe8-archipelago-world`: CT075's Sacred Stones APWorld stable branch,
  used as the design reference for progressive weapon access, legendary
  weapons, promotion items, and useful filler. Revision
  `631adce4fb4d4928da12b605bafac796e1369039`.
- `vendor/fe8-basepatch`: CT075's Sacred Stones runtime basepatch, used to
  compare ordered native-item delivery behavior. Revision
  `9be3a56dc15ac54540166d88c9d0ac291c4bc9d0`.

All repositories were fetched as shallow clones. Their exact revisions can be
recorded with `git -C <path> rev-parse HEAD`.

The complete modified Yune files used to create the bundled randomizer are
published under `third_party/yune/overrides/`. AP-specific Java entry points
are published under `third_party/yune/headless-src/`. Running
`scripts/bootstrap-dev.sh` checks out the pinned upstream revision and overlays
those public modifications; it does not fetch Nintendo-owned data.

## Local toolchain

- Python 3.12 virtual environment with Archipelago requirements, pytest,
  py7zr, and `dolphin-memory-engine==1.3.1`.
- Eclipse Temurin OpenJDK 17.0.20.1 under `tools/jdk17/`.
- Wiimm's ISO Tool 3.01a under `tools/wit-root/`.
- GNU PowerPC binutils 2.42 under `tools/powerpc-root/`.
- GNU PowerPC cross-compiler 13.3 under `tools/powerpc-root/`; a freestanding
  big-endian PowerPC 750 object compilation has been validated.
- Official Dolphin stable 2606a and its runtime under
  `tools/xdg-data/flatpak/`.
- Ghidra 12.1.3, Temurin JDK 21.0.12.1, and GameCube Loader 1.3.0 under
  `tools/ghidra/` and `tools/jdk21/`. A headless import of FE9 `main.dol` using
  the Gekko/Broadway language has been validated.

The container prevents Flatpak from creating its normal nested sandbox. The
`scripts/dolphin-local.sh` wrapper launches a project-local copy of the trusted
Dolphin binary directly against its downloaded runtime. Its compiled Flatpak
asset prefixes are mechanically redirected to the same project-local asset
tree. A project-local Xvfb 21.1.12 runtime and Mesa's software Vulkan driver
allow headless title boot. Live validation has read `GFEE01` from emulated MEM1,
reached the playable Prologue map, detected `bmap01`, reported its start to an
Archipelago 0.6.8 server, received the generated reward, and changed the live
gold total from 5,000 to 6,000 exactly once.

For 0.2.0, the clean game was also run to the playable Prologue and its live
Ike record was checked against the published NTSC-U modifier layout. Ragnell,
a Master Seal, and a Seraph Robe were inserted into empty weapon/item slots
without overwriting the Iron Sword or Vulnerary, and the map continued running.

For 0.3.x, `main.dol` analysis confirmed the convoy as 200 consecutive
eight-byte records beginning at `0x803200AC`. The bundled Java 17-compatible
headless Yune build produced a complete randomized ISO; reparsing that image
confirmed deterministic chapter reward/enemy changes and valid randomized
weapon/item shop pointer tables. A full deployment audit of the release seed
found 26 changed boss definitions, 1,864 changed generic deployments, no player
class changes, and zero incompatible weapons across 3,356 enemy weapon slots.
Yune is distributed under its MIT license.

For 0.5.1, live comparison proved that Yune relocated the randomized ISO's
ItemData base from the clean-disc address. The new runtime resolver identified
the relocated table at `0x809337B0`, resolved Brave Bow to `0x809346E0` and
Spirit Dust (`IID_MAGICDROP`) to `0x80935C88`, and successfully delivered the
latter into Ike's live item inventory. Automated tests also cover removal and
one-time replay of malformed pre-0.5.1 deliveries without repeating gold.

For 0.6.0, static DOL analysis identified FE9's native
`UnitGetItemShowing` event function at `0x800BA69C` and a retail once-per-frame
callsite at `0x80014E64`. Live Dolphin testing confirmed that the installed
mailbox hook delivers Spirit Dust and Brave Bow as valid randomized ItemData
records, while a full four-slot weapon inventory opens FE9's native pack-full
screen showing Ragnell. Event-flag testing confirmed that requests remain
queued during dialogue; the release hook additionally requires 180 consecutive
quiet frames before invocation. The hook occupies a verified zero-filled
960-byte boot-DOL code cave beginning at `0x80004BE0` and preserves the retail
frame-tail call it replaces.

For 0.6.1, live testing confirmed the preparation guard independently: a
queued Spirit Dust remained in mailbox state 1 for more than six seconds while
the battle turn at `0x8033071B` was zero, then reached invoked state 3 after
Turn 1 was restored. GFEE01 static references located the North American
Extras/playthrough work buffer at `0x80331FC8`; its live 36-byte value was
verified as the full unlock sequence, and the title screen exposed
Illustrations, Sound Room, Theater, and Connect GBA. The early-convoy patch is
the GFEE01 counterpart at `0x8014D8E0`, separate from the base-availability
helper. A protocol-7 Maniac test image held difficulty value 2 and booted into
the playable Prologue. The APWorld also completed generation under an exact
Archipelago Core 0.6.7 checkout.
