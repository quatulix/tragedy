# Maps for expansion, pathfinding and cross-checks

The object files contain 14 distinct oil sites on **HighGround** and 32 on **Roughness**. Both maps have two player slots. This makes it possible to test on the same engine whether an opening depends on resource density. Simply adding `OilResource` entries and existing derricks would incorrectly give HighGround 24 sites. [Data for both maps](../upstream/4.7.0/data/mp/multiplay/maps/) · [Map names and player counts](../upstream/4.7.0/data/mp/addon.lev)

## Static maps

The table covers all fixed maps in the snapshot. “Sites” counts unique world coordinates `(x,y)` across `OilResource` in `feature.json` and `A0ResourceExtractor` in `struct.json`. Derrick counts come from the map files before base and Scavenger rules apply. The count excludes collectible `OilDrum` barrels and the separate `OilTower` object type. These figures describe the layout. Terrain, opponents and starting options determine how many resources a player can actually hold. [Object data](../upstream/4.7.0/data/mp/multiplay/maps/) · [Setup rules](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/base.js)

| Map | Slots | OilResource | Derricks | Sites | Scavenger-owned derricks | Experiment |
|---|---:|---:|---:|---:|---:|---|
| [HighGround](../upstream/4.7.0/data/mp/multiplay/maps/2c-highground/) | 2 | 14 | 10 | 14 | 2 | Measure the cost of losing and rebuilding an outlying derrick. |
| [Roughness](../upstream/4.7.0/data/mp/multiplay/maps/2c-Roughness/) | 2 | 32 | 12 | 32 | 4 | Track failed routes to building sites and escort losses separately from nominal oil supply. |
| [Startup](../upstream/4.7.0/data/mp/multiplay/maps/2c-startup/) | 2 | 11 | 9 | 19 | 1 | Check a search routine that recognizes only one of the two oil object types. |
| [UrbanChasm](../upstream/4.7.0/data/mp/multiplay/maps/2c-urbanchasm/) | 2 | 15 | 13 | 15 | 5 | Compare the same opening with and without Scavengers from both starts. |
| [Vision](../upstream/4.7.0/data/mp/multiplay/maps/2c-Vision/) | 2 | 10 | 10 | 20 | 4 | Check whether target selection distinguishes drums, bare resources and occupied sites. |
| [Gamma](../upstream/4.7.0/data/mp/multiplay/maps/3c-Gamma/) | 3 | 15 | 15 | 27 | 3 | Reference for the tested bot duel. Swap the two active starts and assign position 0 to the observer. |
| [Rush](../upstream/4.7.0/data/mp/multiplay/maps/4c-rush/) | 4 | 29 | 21 | 29 | 5 | Check for allied trucks heading to the same site. Record team composition and positions. |
| [MizaMaze](../upstream/4.7.0/data/mp/multiplay/maps/8c-mizamaze/) | 8 | 49 | 33 | 49 | 1 | Stress-test visibility queries, group control and event processing with many players. |

These counts are for offline analysis. A bot with restricted vision can select targets only from observations allowed during play. Switching maps thus remains a meaningful test of scouting. [Visibility and script events](../01-scripting/README.md)

## Generated maps

- **DustyMaze** generates a maze and places some oil in dead ends. Use several layouts to test for reliance on fixed routes. Count trips into dead ends, stuck trucks and time to the first contested resource in each match. [Generator](../upstream/4.7.0/data/mp/multiplay/maps/2c-DustyMaze/game.js)
- **WaterLoop** generates water, land and cliffs and places player objects. Check whether the bot recognizes which targets its current propulsion can reach. Weigh the cost of researching hover against delaying a ground attack. Identify the actual layout played from the run or replay. [Generator](../upstream/4.7.0/data/mp/multiplay/maps/10c-WaterLoop/game.js)

## Two additional high-oil maps

**NTWFor2** and **Water_Drama** each offer 80 resources for two players. The first map starts with every site developed and the second with every site open. Both complete CC0 maps are archived locally. A spectator host for a true duel on a two-player map needs a slot outside the two active positions. The tested offline example uses the three-player map Gamma for this purpose. [Community maps and original packages](community-maps/README.md) · [Test setup and limitations](../04-testing/README.md)

For further checks, filter the map database by player count, oil per player, Scavengers, size and map type. Record the exact map version and checksum for comparison. The local object files and generator scripts are reference material. Warzone supplies the playable built-in maps. [Official map database](https://maps.wz2100.net/) · [Original map directories](https://github.com/Warzone2100/warzone2100/tree/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/maps)
