# Two high-oil maps for future 1v1 tests

Both community maps have two starting positions, 80 oil resources and no Scavengers. **NTWFor2** tests how quickly the AI can put extensive existing production facilities to work. **Water_Drama** offers the same amount of oil on undeveloped tiles. The bot must build up its own income. The figures come from the official catalog and were checked against both map archives on December 10, 2026.

| Map file property | NTWFor2 | Water_Drama |
|---|---:|---:|
| Author | Subsentient | r3d3s |
| License in the embedded `level.json` | CC0-1.0 | CC0-1.0 |
| Dimensions in tiles | 45 × 170 | 79 × 160 |
| Total oil resources | 80 | 80 |
| Existing derricks per start | 40 | 0 |
| Generators per start | 10 | 0 |
| Vehicle factories / cyborg factories per start | 5 / 5 | 0 / 0 |
| Research labs / trucks per start | 5 / 10 | 0 / 4 |

All 80 oil sites on NTWFor2 coincide with the 80 derrick tiles. On Water_Drama, `struct.json` contains only the two headquarters. Each archive contains seven map files covering terrain, units, structures and features, with no extra rules or scripts. [NTWFor2 catalog entry](https://maps.wz2100.net/#/map/2p/NTWFor2/) · [NTWFor2 data](https://maps-assets.wz2100.net/v1/maps/ec5ff19aa2b0f49cb0361b5033827c78e1caebc6276edad8bcae5ad83cda8309.json) · [Water_Drama catalog entry](https://maps.wz2100.net/#/map/2p/Water_Drama/) · [Water_Drama data](https://maps-assets.wz2100.net/v1/maps/1aa78773bd1caa19ce019e4b6aa2257461cd5d912512259338ed39103568e77a.json)

## Files and integrity

- **NTWFor2** is stored as the original `.wz` file. The SHA-256 hash of its 11,893 bytes matches the catalog value `ec5ff19aa2b0f49cb0361b5033827c78e1caebc6276edad8bcae5ad83cda8309`. To try it locally, copy the file to the `maps` subdirectory of the game profile. [Local map](2p-NTWFor2.wz) · [Original download](https://github.com/Warzone2100/maps-2p/releases/download/v2/2p-NTWFor2.wz) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Water_Drama** is also unmodified. The verified download is 28,807 bytes with SHA-256 `1aa78773bd1caa19ce019e4b6aa2257461cd5d912512259338ed39103568e77a`. [Local map](2p-Water_Drama.wz) · [Original download](https://github.com/Warzone2100/maps-2p/releases/download/v3/2p-Water_Drama.wz) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

## Proposed test on NTWFor2

Reserve NTWFor2 for a final test and freeze the AI version before running it. Use **Advanced Bases** and the same difficulty in both slots. Advanced Bases preserves the structures in the map file. Other base and difficulty settings change the starting assets. Alternate starting positions and log each side's generators, derricks and factories at game start. Alongside the result, measure time to the first combat unit and utilization of all five labs to see how the AI handles an advanced start. This check covers map data and integrity. A test match was still pending at this stage. [Local 4.7.0 setup rules](../../upstream/4.7.0/data/mp/multiplay/script/rules/setup/base.js)
