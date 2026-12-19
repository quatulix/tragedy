# TRAGEDY v1 acceptance tests in Warzone 2100 4.7.0

[Current Elo standings](elo-current.svg) · [Complete history](elo-history.md)

The tested archives are `dist/TRAGEDY.wz` and `dist/TRAGEDY-Fixed.wz` at commit `1948cbc`. Their SHA-256 checksums are `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3` and `0c41ca61eadfef5fae7f3be5521b5fede177353a1bed8e66b7f8ac74e6176f0a`. Both run in the native Windows ARM64 engine. Each scored game uses its own profile. The AI and input budget both use game time. [Current build evaluation](early-oil-2026-12-11.md)

[Playing strength tables](playing-strength.md) · [Machine-readable match records](matches.json) · [Files and checksums for both packages](release-manifest.json)

**Match results.** The adaptive AI played 100 scored games against other published bots, including FFA and team games. It won two, remained active at the time limit in 33 and lost 65. The wins came against NullBot on Gamma and Nexus on Monocot. These results fall short of consistently above-average play.

In matched tests against SemperFi, Cobra and NullBot on Gamma and Nexus on Monocot, TRAGEDY earned 17 of 88 possible points. The fixed baseline earned 16. The difference came from Gamma. Both scored 15 of 40 on the held-out map Monocot. This comparison provides no strong evidence of an overall advantage for the adaptive strategy.

**Release coverage.** All 68 JavaScript tests and the reproducibility checks for both packages passed. The original engine completed 204 scored matches without a technical failure. The adaptive AI played 100 against published opponents, the fixed baseline played 88 against SemperFi, Cobra, NullBot and Nexus, and the two variants played 16 head-to-head duels. All 16 duels reached the agreed limit of 30 game minutes. Across scored matches, the audit checked 1,102,315 virtual inputs from the two TRAGEDY variants. Peaks were ten in a rolling second and 300 in a rolling minute. The multiplayer scenarios ran locally. These tests did not assess synchronization across computers or strength against human players.

## Functional evidence

| Area | What the tests verified |
|---|---|
| Recognition and strategy | Controlled observation sequences for all nine profiles, contradictory evidence, hybrid profiles, hysteresis, two fronts, accessibility, deduplicated sightings and separate air and ground defenses. In the native scenario, the AI identified two VTOLs and a pad, requested air defense and then activated the air profile. [Module tests](../tests/strategy.test.js) · [Native air defense scene](../tests/field/air-profile.json) |
| Fair play | Tests compared the production adapter in separate player contexts with native saves. A fully visible enemy gets a target ticket. It expires when the observer disappears, even as the model fades. Radar and ECM yield anonymous map regions. A derrick removed in fog becomes a building target only after visual confirmation of free oil. Saves record native visibility at the sample times. [Scenes, measurements and limits](../tests/visibility/README.md) |
| Controls | Unit and engine tests count actual virtual inputs including selection, camera, menus and failed attempts. An independent checker recomputes rolling windows, intervals and fatigue from the log. Every scored TRAGEDY slot must pass. [Input tests](../tests/fairplay.test.js) · [Log checker](../research/04-testing/audit_inputs.py) |
| Unit control | A damaged ground droid and VTOL received service and returned to duty in the engine. Two groups kept their different departure schedules despite losing sight. Their first MG shots were 4.6 game seconds apart. [Field tests and records](../tests/field/README.md) |
| Economy and loading | Tests check for double booking of power, parallel orders and research. In the native recovery test the last cyborg factory produced an engineer who built a regular vehicle factory. A paid factory order kept its template across save and load and completed exactly once. The 100 ms timer remained registered once. [Economy](../tests/economy.test.js) · [Recovery](../tests/field/recovery.json) · [Native save/load data](../tests/savegame/README.md) |
| Radar scouting | A VTOL identified an initially anonymous radar contact in the engine. The movement input at 8.902 s was followed by a stop, camera focus and the first visual target ticket at 14.502 s. In the control, the ground scout made no progress, aborted the mission and issued no ticket. [Native measurements](../tests/recon_field/README.md) · [Decision tests](../tests/recon.test.js) |
| Packaging | Both archives rebuild byte for byte from source. They contain the bot, descriptor and provenance notices. Test instrumentation stays outside the playable mod. [Package check](../tests/test_package.py) |

## Changes during development

On one Gamma start, the first factory order initially took over three game minutes. The bot now reserves the first usable factory slot, distributes early construction tasks and uses regular resource reports. In a pair of native games it produced 13 droids by five minutes while holding seven and eight derricks respectively. It still trailed SemperFi economically.

Earlier half-tracks were tested in four pairs with swapped starts against four control pairs. Mean kills rose from 7.5 to 26.25 at start 1 and from 23 to 28.5 at start 2. Each variant lost all eight games. A second adopted change let the AI recall surviving control group members and pay separately to add reinforcements. Native replays against NullBot Turtle confirm substantially more group orders actually issued. All four games reached the time limit. [Measurements for both development comparisons](development-comparisons.json)

In a separate two-factory opening, seven trucks were ready after 155 and 161 game seconds respectively. Yet at six minutes TRAGEDY held just five derricks against SemperFi's 21 and 20. An earlier second lab shortened the research path to the Mini-Pod, but none was delivered in the first eight minutes. Another experiment on Startup saved power specifically for it. First delivery came 21.8 seconds earlier on one side, while total anti-tank production fell on both sides. These small trials yielded no reproducible win advantage. [Production, funding and oil observations](development-comparisons.json)

## A closer look at a win

Across all **48 adaptive AI games on Gamma**, the median at four minutes was seven friendly derricks against 14 enemy derricks. In 15-second samples the planner reported an immediate capability need of at least 0.35 in 27 games, mostly for defense. Only one game activated a persistent opponent profile, for mass cyborgs. The bot can therefore respond before settling on a profile. Strict visibility and confirmation requirements limit how often full counterstrategies take effect in ordinary duels.

TRAGEDY won its eleventh Gamma duel against NullBot after **15:33 of game time**. At four minutes it held seven derricks to NullBot's nine. At six minutes it trailed 7 to 15 in oil but had 17 droids on the map against ten. At minute twelve it had 28 droids and the opponent briefly had none. The final report names TRAGEDY the winner with 46 droids produced and 28 kills. NullBot produced 26 droids and scored six kills. No persistent opponent profile was logged in this game. It establishes a win in the original engine. Assessing the benefit of switching strategy requires the full series. [32 native snapshots and final report](gamma-nullbot-15m33s.json)

## Different game conditions

In **FFA on Rush** and a **two-slot duel on HighGround**, TRAGEDY stayed active until the limit once and lost the other match on each map. Its team lost both **2v2 games on Bloat**. The engine reported losses from both starts on **Startup at T2 against FishBot** and **NTWFor2 with advanced bases against PeacemakerAI**. Two additional 2v2 games ran on **MizaMaze**, an eight-player map with Scavengers and unused slots closed. TRAGEDY lost one and reached the time limit in the other. All twelve runs produced usable native results. [Comparison matches](matches.json) · [MizaMaze active slots and input audits](mizamaze-2v2.json)

## Reproduce the tests

Build and test the packages from the repository root at commit `1948cbc`. For match series, `run_release_suite.py` uses the path from `--engine` or `WZ2100_BIN`. Otherwise it looks for `warzone2100` on `PATH`. [Engine setup](../research/04-testing/README.md#automated-match-series)

```powershell
python tools/package_ai.py
python tools/package_ai.py --baseline
python -m unittest discover -s tests
node --test tests/*.test.js
python tools/run_release_suite.py --phase calibration --jobs 4
python tools/run_release_suite.py --phase heldout --jobs 4
python tools/run_release_suite.py --phase coverage --jobs 2
```

Each series freezes its input packages in the run directory it prints. The `calibration` phase plays eight pairs with swapped starts per variant against each of SemperFi, Cobra and NullBot on Gamma. The `heldout` phase plays twenty pairs per variant against Nexus on Monocot. This combination was excluded from tuning until the build was frozen. The `coverage` phase tests FFA, 2v2, two regular player slots, the external FishBot at T2 and PeacemakerAI on a high-oil map with advanced bases. All AI slots in these series use Medium. [Series runner](../tools/run_release_suite.py) · [Scenarios](../tests/scenarios/)

Medium equalizes economic conditions. The opponents use their published scripts. Cobra queries enemy unit lists, for example, and SemperFi also checks objects beyond its vision when defending outlying sites. TRAGEDY must pass its visibility checks for enemy details and share its input budget across all tasks. The direct comparison with TRAGEDY Fixed uses the same visibility and input model on both sides. [Cobra](../research/upstream/4.7.0/data/mp/multiplay/skirmish/cobra_includes/adaption.js) · [SemperFi](../research/upstream/4.7.0/data/mp/multiplay/skirmish/semperfi_includes/build.js)
