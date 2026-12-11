# Security policy

## Supported versions

Security and data-loss fixes are provided for the current release on `main`
and the current prerelease line on `beta`. Older releases may be asked to
upgrade before receiving support.

## Reporting a vulnerability

Use GitHub's private **Report a vulnerability** / Security Advisory feature.
Do not post working exploits, credentials, private room data, or copyrighted
game files in a public issue. Include the APWorld version, operating system,
Archipelago version, Dolphin version, reproduction steps, and expected impact.

If private reporting is unavailable, open a public issue containing no secret
details and ask the maintainer for a private contact channel. Expect an
acknowledgement when the maintainer next actively maintains the project; no
fixed response-time SLA is promised for this volunteer project.

## Trust boundaries

The FE9 client:

- opens a user-selected local ISO and writes a separate randomized ISO;
- runs the bundled Java randomizer as a child process;
- connects only to the Archipelago server address selected by the user or
  embedded in that player's generated `.apfe9` metadata;
- reads and writes the memory of the locally running Dolphin process;
- stores remembered paths in Archipelago persistent settings; and
- stores an item-delivery ledger beside the `.apfe9` under `.fe9-ap-state`.

It contains no telemetry, updater, shell download hook, credential collector,
ROM uploader, or code that contacts this repository. Do not run untrusted
`.apfe9`, `.apworld`, ISO, YAML, Java executable, or Dolphin executable files.
