# Economy, research and unit design

Skirmish in 4.7.0 uses multiplayer stats and the setup script. The 15 multiplayer stat files include 390 research topics, 120 weapons, 43 bodies, 11 propulsion systems and 165 structures. These counts include auxiliary components and Scavenger equipment. Unlocks, factory capabilities and game settings determine which entries TRAGEDY can use in a match. [Multiplayer stats](../upstream/4.7.0/data/mp/stats/) · [Load list](../upstream/4.7.0/data/mp/wrf/stats.wrf) · [Initialization](../upstream/4.7.0/data/mp/multiplay/script/rules/events/gameinit.js)

## Economy and opening

| Decision | What the game data shows | What to measure in play |
|---|---|---|
| Build a derrick or a generator | One generator serves up to four derricks. A derrick costs 0 power and 100 build points. A generator costs 50 power and 500 build points. The truck still needs time to travel and build a derrick. | Measure the time from departure to first income. Record connected resources and spare generator capacity. |
| Second lab or second factory | Each basic structure costs 100 power and 500 build points. A lab starts with 14 research points and a vehicle factory with 10 production points. Their orders draw on the same economy. | Record when the first group is ready and how long critical orders wait for power. |
| Module or outpost | Researching `R-Struc-PowerModuleMk1` already grants a `PowerPoints` bonus and unlocks the module. Installing it is a separate event. | Compare output before research, after research and after installation with the same number of connected derricks. |
| Expand under pressure | The balance alone omits committed power. The engine queues outstanding requests by structure. | Log `playerPower(me)` and `queuedPower(me)` together. Count lost trucks and sites still awaiting their first income separately. |

Structure stats are base values. Consult the engine and research data for production rates and payment order. [Structures](../upstream/4.7.0/data/mp/stats/structure.json) · [Research](../upstream/4.7.0/data/mp/stats/research.json) · [Power calculation](../upstream/4.7.0/src/power.cpp) · [Game guide on power](../upstream/4.7.0/doc/quickstartguide.asciidoc) · [Script functions](../upstream/4.7.0/doc/js-functions.md)

**Starting conditions affect opponent comparisons.** At medium power, the income modifier is 100% for a normal AI, 160% for Hard and 215% for Insane. With “No bases,” each player starts with 1,300 power. Insane can retain existing derricks and defenses during setup, among other advantages. The game applies the tech level afterward. Use equal difficulty for both slots when comparing strategies. Evaluate a deliberate handicap as a separate stress test. [Income rules](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/powermodifier.js) · [Base rules](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/base.js) · [Tech levels](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/techlevel.js)

**What experienced players try.** The historical low-oil guide describes the trade-off between another lab and an army able to contest oil. The high-oil opening uses several construction crews in parallel and plans modules for many generators. Two ideas to test are early escorts on scarce-oil maps and quickly funding idle production capacity on oil-rich maps. The timings and counts in these guides come from earlier versions. [Low Oil T1 Guide](https://forums.wz2100.net/viewtopic.php?t=12173) · [High Oil Multiplayer Base Building](https://forums.wz2100.net/viewtopic.php?p=134035)

## How much does a technology cost to unlock?

The table starts with no completed research and sums the target and all distinct ancestors in `requiredResearch`. Shared prerequisites count once. Totals cover research alone. Actual timing depends on lab construction, structure unlocks, active orders, technologies already granted and parallel lab work. [Multiplayer research tree](../upstream/4.7.0/data/mp/stats/research.json) · [Starting research](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/research.js)

| Target | Research ID | Topics including target | Total power | Total research points |
|---|---|---:|---:|---:|
| Twin Machinegun | `R-Wpn-MG2Mk1` | 4 | 93 | 3,060 |
| Power Module | `R-Struc-PowerModuleMk1` | 3 | 111 | 3,600 |
| Mortar | `R-Wpn-Mortar01Lt` | 5 | 187 | 6,060 |
| Heavy Machinegun | `R-Wpn-MG3Mk1` | 6 | 205 | 6,660 |
| Hover propulsion | `R-Vehicle-Prop-Hover` | 7 | 429 | 13,800 |
| Lancer | `R-Wpn-Rocket01-LtAT` | 7 | 447 | 14,400 |
| VTOL Factory | `R-Struc-VTOLFactory` | 10 | 841 | 27,000 |
| Hurricane AA Turret | `R-Wpn-AAGun03` | 14 | 859 | 27,660 |

The local tool also handles multiple targets together. Run it from the repository root with Python 3.9 or later. `--completed` subtracts a normally completed branch and its prerequisites. A scenario that grants a technology individually can behave differently. The output also lists `requiredStructures` and `disabledWhen`. [Tool](research_tree.py)

```powershell
python research/02-game-mechanics/research_tree.py R-Struc-VTOLFactory R-Struc-VTOLPad
python research/02-game-mechanics/research_tree.py R-Wpn-MG3Mk1 --completed R-Wpn-MG2Mk1
```

The Machinegun Guard Tower `R-Defense-Tower01` also requires an `A0CommandCentre`. To field effective VTOLs, schedule propulsion, a compatible weapon and rearming alongside the factory. At runtime, `enumResearch()` and `findResearch()` report your current research state. [Research data](../upstream/4.7.0/data/mp/stats/research.json) · [API](../upstream/4.7.0/doc/js-functions.md)

## Which game weapons suit each target?

These percentages come from both modifier tables for each `weaponEffect`. Vehicles use their propulsion type and structures use their recorded strength class. The modifiers are one step in the damage calculation. [Vehicle modifiers](../upstream/4.7.0/data/mp/stats/weaponmodifier.json) · [Structure modifiers](../upstream/4.7.0/data/mp/stats/structuremodifier.json) · [Engine function calcDamage](../upstream/4.7.0/src/projectile.cpp)

| Effect | Wheels | Tracks | Legs | Hover | Bunker | Hard structure |
|---|---:|---:|---:|---:|---:|---:|
| ANTI PERSONNEL | 100 | 40 | 150 | 110 | 50 | 40 |
| ANTI TANK | 130 | 120 | 30 | 90 | 60 | 25 |
| ALL ROUNDER | 125 | 105 | 65 | 120 | 75 | 100 |
| ARTILLERY ROUND | 90 | 30 | 130 | 110 | 20 | 100 |
| BUNKER BUSTER | 30 | 50 | 30 | 20 | 400 | 300 |
| FLAMER | 110 | 90 | 130 | 130 | 300 | 10 |

An MG gets 150% against legs and 40% against tracks. The Lancer gets 30% and 120% respectively. Production decisions also depend on accuracy, range, bursts, reloading, armor, minimum damage, area damage, upgrades and the cost of the complete vehicle. For example, the Lancer has two shots per burst and a separate `reloadTime` field. Using `damage / firePause` would greatly overestimate its performance. [Weapons](../upstream/4.7.0/data/mp/stats/weapons.json) · [Bodies](../upstream/4.7.0/data/mp/stats/body.json) · [Combat calculations](../upstream/4.7.0/src/combat.cpp)

**Sensors, artillery and VTOLs.** The light mortar has a maximum range of 2,304 world units, the built-in vehicle sensor `DefaultSensor1Mk1` reaches 1,024 and the assignable mobile sensor turret `SensorTurret1Mk1` reaches 1,536. Measure how much range mortars use against a spotted target with an assigned sensor. Counter-battery fire has dedicated CB sensors. For VTOLs, measure the interval between effective attacks, including travel, the queue for a pad and rearming. For air defense, check `AirOnly` and `ShootAir` in the weapon profile. [Weapons](../upstream/4.7.0/data/mp/stats/weapons.json) · [Sensors](../upstream/4.7.0/data/mp/stats/sensor.json) · [Game guide on artillery and sensors](../upstream/4.7.0/doc/quickstartguide.asciidoc)

**Movement and reinforcement.** Propulsion, terrain and a viable return route determine when a unit reaches combat or returns after repairs. Hover has a terrain factor of 150 on Sand and 80 on Sandy Brush. According to the API, `droidCanReach` and `propulsionCanReach` check basic accessibility but ignore player-built obstacles. Compare a successful route check with actual progress. [Terrain](../upstream/4.7.0/data/base/stats/terraintable.json) · [Propulsion](../upstream/4.7.0/data/mp/stats/propulsion.json) · [Path queries](../upstream/4.7.0/doc/js-functions.md) · [Map sample](maps.md)
