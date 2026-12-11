# Branches and releases

## Branch policy

- `main` is the most recent stable, published build. It should always contain
  its matching reviewed `dist/fe9.apworld` and checksum.
- `beta` is ongoing development and prerelease testing. Normal changes and pull
  requests target `beta` first.
- Stable releases are tagged `vMAJOR.MINOR.PATCH`; beta snapshots may be tagged
  `vMAJOR.MINOR.PATCH-beta.N` and marked prerelease on GitHub.

"Stable" means it passed the documented release gates and is the recommended
build; it does not mean bug-free. A beta should never silently replace the
stable download.

## Release gates

1. Update version/protocol metadata, example YAML, setup guide, check/item list,
   release notes, and support compatibility notes.
2. Run `scripts/bootstrap-dev.sh` in a clean checkout.
3. Run `scripts/make-release.sh` and `scripts/audit-publication.py`.
4. Generate a room with Archipelago 0.6.7 and patch a verified clean GFEE01
   image on at least one supported platform.
5. Audit enemy/player equipment, required story patches, delivery hook, and
   absence of free/duplicate special rewards.
6. Perform an in-game smoke test. Risky campaign/state changes require targeted
   chapter tests or a full playthrough before promotion to stable.
7. Merge the reviewed beta commit to `main`, tag that exact commit, and attach
   the already-reviewed APWorld and checksum. Do not rebuild from another tree.

No release may contain or link to a ROM or extracted Nintendo-owned asset.
