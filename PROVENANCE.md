# Source provenance and maintainer responsibility

## Ownership and review

The project maintainer accepts responsibility for the code, releases, support,
and server/community compliance of this project. That remains true regardless
of whether a change was written manually, adapted from permissively licensed
software, suggested by a contributor, or generated with an AI tool.

Substantial parts of the project were developed or refined with OpenAI coding
agents and large-language-model assistance under maintainer direction. AI
output is treated as an untrusted draft: it must be reviewed, tested, licensed,
and accepted by the maintainer before publication. AI assistance does not
transfer responsibility to OpenAI, a model, a forum post, or another project.

## Original work

Original project work includes the Archipelago world definition, campaign and
location logic, Dolphin client, delivery ledger, memory validation, PowerPC
mailbox/check hook, tests, launch workflow, documentation, and the headless
randomizer orchestration and FE9-specific modifications published here.

## Adapted work

The Java randomizer is a modified build of MIT-licensed Yune. The exact base
revision, complete modified files, AP entry points, and upstream license are
public in this repository. Other dependencies and design references are listed
in `THIRD_PARTY_NOTICES.md` and `RESOURCE_MANIFEST.md`.

## Reverse engineering and game data

Runtime addresses, structure layouts, identifiers, and behavior were derived
through testing and reverse engineering of a legally sourced North American
copy. They are facts needed for interoperability; the repository does not
contain the underlying copyrighted game files. The patcher verifies the user's
local image and creates a new randomized image locally. It never uploads or
bundles that image.

## Release/source equivalence

`scripts/audit-publication.py` verifies that:

- private/game-data directories and prohibited disc/game formats are excluded;
- likely credentials are absent;
- `dist/fe9.apworld` contains exactly the files published under `worlds/fe9`,
  with byte-identical payloads and only Archipelago's canonical manifest
  metadata transformation;
- the APWorld checksum is current; and
- all local Yune Java modifications are represented by public source files.

The audit runs in CI and is required by the release process.
