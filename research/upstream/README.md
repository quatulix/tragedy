# Original Warzone 2100 materials

The `4.7.0/` directory contains 195 unmodified files from the stable release of April 7, 2026. GitHub marked it as “Latest” on December 10, 2026. The annotated tag `4.7.0` points to commit `7d3d8e51a61ceee89e6bf672a41337e1a9cd7392`. Relative paths under `4.7.0/` match the original project tree. [Release](https://github.com/Warzone2100/warzone2100/releases/tag/4.7.0) · [Pinned source revision](https://github.com/Warzone2100/warzone2100/tree/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392) · [Changes in 4.7](https://wz2100.net/news/version-4-7-0/)

| Topic | Local references |
|---|---|
| Skirmish runtime, events and object fields | [Scripting](4.7.0/doc/Scripting.md), [functions](4.7.0/doc/js-functions.md), [events](4.7.0/doc/js-events.md), [objects](4.7.0/doc/js-objects.md), [globals](4.7.0/doc/js-globals.md), [engine bindings](4.7.0/src/wzapi.cpp) |
| Openings, production plans and decisions of built-in opponents | [All built-in scripts, descriptors and includes](4.7.0/data/mp/multiplay/skirmish/) |
| Multiplayer rules, values and unlocks | [Multiplayer stats](4.7.0/data/mp/stats/), [multiplayer load list](4.7.0/data/mp/wrf/stats.wrf), [shared terrain and feature data](4.7.0/data/base/stats/) |
| Starting conditions, difficulty bonuses and victory | [Rule scripts](4.7.0/data/mp/multiplay/script/rules/), [Original and Ultimate Scavengers](4.7.0/data/mp/multiplay/script/scavengers/) |
| Where does a decision take effect in the game? | [Power](4.7.0/src/power.cpp), [research](4.7.0/src/research.cpp), [combat](4.7.0/src/combat.cpp), [projectile damage](4.7.0/src/projectile.cpp), [stat loading](4.7.0/src/stats.cpp) |
| Reference maps and starting positions | [Level names and variants](4.7.0/data/mp/addon.lev), [object files and generator scripts for ten maps](4.7.0/data/mp/multiplay/maps/) |
| Match tests and result formats | [Three original test configurations](4.7.0/data/mp/tests/), [autohost format](4.7.0/doc/hosting/AutohostConfig.md), [command interface](4.7.0/doc/CmdInterface.md), [game history logger](4.7.0/src/gamehistorylogger.cpp), [command-line parser](4.7.0/src/clparse.cpp) |
| Player's perspective | [Quick Start Guide in plain text](4.7.0/doc/quickstartguide.asciidoc) |

## Verify provenance and integrity

Each file was checked against its Git blob ID in the commit above when downloaded. `SHA256SUMS` records the SHA-256 hash of each original file for offline verification. Git preserves these bytes even on Windows. Run the following in Git Bash or on Linux to check the entire collection. [Checksums](SHA256SUMS)

```sh
cd research/upstream
sha256sum --check SHA256SUMS
```

In PowerShell, run this equivalent check from the repository root.

```powershell
Get-Content research/upstream/SHA256SUMS | ForEach-Object {
    $hash, $file = $_ -split '  ', 2
    $local = Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path 'research/upstream' $file) -ErrorAction Stop
    if ($local.Hash -ne $hash) { throw "Checksum mismatch in $file" }
}
```

When updating to another release, put the new files in a separate version directory. First check for changes to data, setup rules, JavaScript bindings and match reports. Then recompute the derived tables and rerun the documented tests. [Project multiplayer balance process](4.7.0/doc/MPBalanceChangeProcess.md)

## Credits and reuse

The Warzone 2100 Project and the contributors named in each file supplied these materials. License texts and the list of authors accompany the originals. Individual bots may include their own notices. This research collection contains only part of the engine source tree and cannot be installed as a game. [COPYING](4.7.0/COPYING) · [Release terms](4.7.0/COPYING.README) · [Exceptions](4.7.0/COPYING.NONGPL) · [Authors](4.7.0/AUTHORS)
