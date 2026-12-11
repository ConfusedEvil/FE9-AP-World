# Third-party software and credits

This project is an independent fan-made integration. Nintendo, Intelligent
Systems, Fire Emblem, Path of Radiance, GameCube, and related names and assets
belong to their respective owners. This repository contains no ROM, extracted
game filesystem, movie, model, texture, audio, memory-card save, or decryption
key. Users must provide their own legally obtained North American `GFEE01`
disc image locally.

## Software used by the project

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago), MIT License,
  copyright its listed contributors. The integration targets Archipelago Core
  0.6.7 or newer. The development bootstrap pins commit
  `1e1efa3f5c8fd0a63df0d0f95ec6c824e413318a`.
- [Universal FE Randomizer (Yune)](https://github.com/lushen124/Universal-FE-Randomizer),
  MIT License, copyright 2019 Shen Lu. The bundled headless randomizer is based
  on commit `f0784e93c7455393a7dca5e3fff5af02d2f74568`. Every modified source file
  is published under `third_party/yune/overrides/`; AP-specific entry points
  and audit utilities are under `third_party/yune/headless-src/`. Its license
  is included at `third_party/yune/LICENSE` and inside the APWorld.
- [Dolphin Memory Engine](https://github.com/aldelaro5/dolphin-memory-engine),
  MIT License, copyright 2017 aldelaro5. The Python package is a runtime
  dependency used to read and write the user's locally running Dolphin memory.
- [Dolphin Emulator](https://dolphin-emu.org/) is launched or attached to but
  is not redistributed by this repository.

## Design references and community credit

- CT075's Sacred Stones Archipelago world and FE8 base patch were studied as
  design references for progression, promotion items, legendary weapons, and
  ordered delivery. No FE8 game assets are included.
- Archipelago's Wind Waker/Dolphin integrations and community documentation
  informed client and launcher behavior.
- Ghidra and the GameCube loader were used locally for executable analysis;
  neither is distributed here.

Please preserve all license notices when redistributing a release or a fork.
