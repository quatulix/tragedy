# Escorted oil expansion, December 11, 2026

## Baseline and comparison

The reference was the playable adaptive build with SHA-256 `acbb67cd9ac8e5495363d9d588601f42c695b8a348c4808573bfaa363cc73a3c`. The matches used Warzone 2100 4.7.0, Medium difficulty and starting power, T1, no starting bases, and no Scavengers. Each series alternated starting positions. SemperFi on Gamma tested early pressure. Nexus on Monocot tested a second map and opponent. [Frozen reference](baselines/TRAGEDY-before-oil.wz) · [Earlier strength report](iteration-2026-12-11.md) · [Comparison runner](../research/04-testing/README.md)

A read-only spectator recorded completed derricks and constructor destructions. The primary metric is the time-weighted average count of completed derricks from minute three through minute eight, using 30-second samples. The loss metric counts own constructors destroyed by minute eight. The existing runner verified the installed archive, game configuration and virtual inputs. A surviving 30-minute game limit scores half a point. Technical failures are unscored. [Measurement details](../research/04-testing/README.md)

The opening control played four games per map. On Gamma, it held a median of 6.1 completed derricks over the window and lost a median of three constructors. The median for constructor losses differed by starting seat, at 1.5 from seat 1 and four from seat 2. On Monocot, its median was 7.15 completed derricks with zero constructor losses. Its position and the opponent therefore matter when interpreting aggregate differences.

## Candidate policies

The first candidate assigned one truck and one healthy ground squad to a known group of wells beyond the core base. The truck waited for two nearby fighters with a viable route to the well. The planner checked coverage again when a queued build reached execution. The squad used the ordinary paid scout order and could answer emergencies or withdraw. Waiting and post-capture protection had fixed limits.

On Gamma the observed front wells were dispersed. In seat 1 the closest pair of the first three forward captures was about 13 tiles apart, and in seat 2 it was about nine. The first candidate required another known well within seven tiles. The second version made an isolated well eligible and released the truck's construction reservation as soon as its paid staging stop succeeded. Exactly the same coverage checks applied to a build.

| Pilot | Observation |
|---|---|
| Two wells within seven tiles | No capture assignments in eight candidate games. The Gamma oil median was 6.00 against 6.10 for the matched reference. |
| One known forward well is enough | Four capture assignments on Gamma. One paid build reached the engine at 441.2 seconds, but no mission completed a derrick. Two missions closed after a constructor was hit. The Gamma median was 6.20 against 6.10 in the opening control. |
| Short screen at an owned well after radar or damage | The combined candidate added 12 screen assignments across four Gamma games. Its oil median fell to 5.80. All four games were losses. |
| Screen a paid claim or recently built forward well | This separate variant left constructors on their normal build path while assigning support. It logged 13 screens in four Gamma games and held a median of 6.25 rigs. Its constructor-loss median matched the control's 3.0 and every game was a loss. |
| Require two nearby armed units for a threatened reclaim | Across two fresh matched Gamma batches, the oil median moved from 5.90 to 6.20 and from 5.95 to 6.25. The constructor-loss medians were 2.5 to 3.5, and 3.5 to 3.5. |
| Reclaim rule plus earlier retreat after an isolated hit | Both arms had a median 6.0 rigs and 2.0 constructor losses across four Gamma games per build. |

The engine exposed a separate loss pattern. Across the two matched Gamma reclaim batches, the reference lost 23 constructors before minute eight. The experimental build lost 26. The last accepted economic command was a survey move for 16 reference losses and 21 experimental losses. This classifies the commands leading up to the loss. Some units were already retreating when they died. A final revision used recent friendly damage locations to steer constructor surveys away from nearby fire and kept routes that moved away from it.

## Retained policy

The playable build defers construction at a frontier well when the well was recently lost or when a nearby friendly damage alarm is recent. Two nearby armed units satisfy the added cover requirement. Survey orders consider recent friendly damage locations along the proposed route. Both decisions use the existing observation and paid-order paths. The explicit escort plans and the added static screen assignments were rejected after the pilots.

Across two fresh matched Gamma comparisons against SemperFi, the median completed-derrick count in the measurement window was 6.05 for the reference and 6.10 for the retained build. The totals by minute eight were 25 and 22 constructors lost across eight games per build. Both lost all eight matches. The territorial gain was small and the constructor-loss difference varied by batch.

Against Nexus on Monocot, the retained build won one game, reached the game limit twice and lost once. The reference reached the limit twice and lost twice. That is two points against one across four games per build. Both builds had the same median of 6.75 completed derricks in the primary window and lost zero constructors in that window. In the 26:06 win, the native rig count was 10 to 21 at minute eight and 20 to 13 by minute twenty. The win came after that territorial recovery. The small series supports retaining the low-cost change while leaving general playing strength uncertain.

The [frozen archive selected in this iteration](baselines/TRAGEDY-before-early-oil.wz) is `424605dd35168a83d1b3d853cf0ddef9e8504bc49220426626daaa7fe5ce2556`. The final tree passed 72 JavaScript tests and three Python checks. The native recovery case delivered a cyborg engineer and completed a regular factory again with the exact selected archive. Native visibility checks reproduced anonymous radar blips and verified free oil only after vision returned. A paid factory order also resumed from a saved game and completed exactly once.

All 100 tournament games were scored. The independent audit checked 419,100 virtual gestures, with observed peaks of ten per rolling second and 300 per rolling minute. The frozen variants, role-swapped results, mission events and per-game observations are preserved in the [evidence file](escorted-oil-2026-12-11.json).

## Reproduce the comparison

Use the stock 4.7.0 executable through `WZ2100_BIN` or `--engine`. The first command repeats the Gamma calibration. The second runs the second map. Both retain native logs, completed-derrick samples and one independent input audit per active TRAGEDY player. [Per-game evidence](escorted-oil-2026-12-11.json)

```powershell
python tools/compare_builds.py --baseline validation/baselines/TRAGEDY-before-oil.wz --candidate validation/baselines/TRAGEDY-before-early-oil.wz --phase calibration --case gamma-semperfi --pairs 2 --jobs 2 --wall-timeout 360
python tools/compare_builds.py --baseline validation/baselines/TRAGEDY-before-oil.wz --candidate validation/baselines/TRAGEDY-before-early-oil.wz --phase heldout --pairs 2 --jobs 2 --wall-timeout 480
```
