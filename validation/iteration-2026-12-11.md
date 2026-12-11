# TRAGEDY playing-strength iteration, December 11, 2026

The current build detects early ground pressure from a brief, confirmed sighting of an armed pair near a recently damaged friendly asset. A replicated native scene activated the rush profile at 30.202 game seconds. The v1 profile stayed inactive. The headless tournament sample has yet to establish a stronger overall win rate. The stock experiments found improvements in some opening milestones, alongside losses and weaker downstream performance.

## Baseline and loss diagnosis

The baseline is the adaptive release at commit `1948cbc`. The historical release played 100 games against published bots and recorded 2 wins, 33 surviving timeouts and 65 losses. In the 48 Gamma games, median oil at four minutes was seven friendly derricks against 14 enemy derricks. The adaptive and fixed strategies earned 17 and 16 of 88 possible points in the matched set. [Release validation](README.md) · [Historical match records](matches.json)

The raw historical Gamma profiles in `research/04-testing/runs/calibration-6prqeugl` separate three stages of the losses. The measurements use the adaptive slots and the engine's 30-second spectator reports.

| Stage | Native measurements |
|---|---|
| Opening through minute three | The first factory order went through at 2.2 or 3.2 seconds depending on the starting position. The first production order was accepted around 53–56 seconds. Both starts had produced a median of four droids by minute three with a median of zero losses. SemperFi and Cobra had already built seven to nine. |
| Territorial loss by minute six | Against SemperFi, median production recovered to 15.5 and 17 droids by starting position, close to the opponent's 17 and 16.5. TRAGEDY held six derricks against 20 and had completed eight technologies against 12. |
| Attrition by minute eight | SemperFi controlled a median 21.5 and 23 derricks across the two seats. TRAGEDY held 5.5 and four. The research count was nine and ten against 19. |

At minute four, TRAGEDY still held median power balances of 346 against SemperFi, 319 against Cobra and 316.5 against NullBot. The corresponding opponents held 29, 43.5 and 237. On Gamma's second starting seat, the bot made 155–185 rejected factory placement attempts before minute four across each eight-game opponent set. Placement, build completion and production capacity matter alongside income. An earlier two-factory truck rush from the v1 project had still produced only five derricks against SemperFi's 20–21 by minute six. [Historical development comparisons](development-comparisons.json)

Forty-eight Gamma games yielded no sampled visual contacts or defense need of at least 0.35 through minute six. Across the whole matches, the median peak was zero contacts against Cobra and one against SemperFi and NullBot. The recon journal recorded 1,076 assignments and 685 safety aborts, with three optical contact outcomes, seven confirmed enemy derricks and three verified free wells. Only one persistent opponent profile activated. Recognition changes need appropriate observations before they can influence these openings. [Historical strategy and recon records](matches.json)

## Test protocol

All stock series used the unmodified Warzone 2100 4.7.0 engine, Medium difficulty and starting power, T1, no starting bases, Scavengers disabled and fixed opposing teams. A separate local observer made both active slots ordinary AI players. Each scheduled pair swapped starting positions. A win scored one point, a loss zero, and a draw or surviving the 30-minute game limit half a point. Technical failures were unscored. Native spectator checkpoints measured delivered droids, rigs and remaining power. The independent gesture auditor checked rolling windows, input spacing and fatigue for each TRAGEDY slot. The opponents are their published scripts and have different information and control policies. [Headless runner and scoring](../research/04-testing/README.md)

The fresh Gamma v1 sample uses six games per stock opponent. Most isolated candidates use four per opponent. Warzone 2100 4.7.0 has no fixed seed option in this runner. The controlled variables are the engine, package bytes, settings, opponent and balanced seats. A small difference in survival among losses can reflect match variation. An accepted first construction or production order identifies the action time. Delivered droids and completed research come from native reports.

## Iterations

The individual game records include package SHA-256 checksums, starting positions, native checkpoints, outcomes, recognition events and input audit results. The frozen pilot archives in this workspace are under `research/04-testing/runs/builds/`. [Machine-readable evidence](iteration-2026-12-11.json)

| Candidate | Measured result and decision |
|---|---|
| Earlier HQ | First accepted HQ order moved from 104.5 to 63.5 seconds on Gamma. Delivered droids at minute four fell from 7.5 to 6.5 against all three stock opponents. Earlier-loss medians against SemperFi and NullBot supported rejecting this opening. |
| Earlier second factory and urgent production | Median unspent power at minute four fell from 346 to 221.5 against SemperFi. Delivered droids stayed at 7.5 and median survival fell from 940.5 to 765.0 seconds. Longer survival against NullBot in this small pilot came with four losses. |
| Local outward truck surveys | Median minute-four oil fell from seven to 6.5 against SemperFi and NullBot. The pilot provided no case for replacing the original expansion routes. |
| Two trucks on the first factory | The median first production order moved from 54.1 to 34.9 seconds. Early rig count and delivered droids failed to improve. The opening remained a loss in all four trials. |
| Footprint and slope-based placement | Median factory rejections before minute four fell from 12 to three against SemperFi. The full placement change also moved other buildings and median survival fell. Restricting the filter to extra factories produced 14 median rejections. Neither placement policy was promoted. |
| Earlier second factory and lab, with earlier Twin Machinegun | Median delivered droids at minute four rose from 7.5 to eight against SemperFi. The advantage had disappeared by minute six. Survival fell and every game was a loss. |
| Normalized combat odds | The candidate treated a mirrored MG engagement as parity and allowed commitment near defended oil. Every NullBot trial remained a loss. The results did not support changing retreat and engagement thresholds. |
| Early mobile screen with normalized odds | The candidate kept the first ground group near friendly forward oil. It held a median six rigs at minute six and five at minute eight against SemperFi, equal to v1 in both samples. |
| Earlier guard tower | The candidate brought the Heavy Machinegun Guard Tower research forward and ranked oil sites toward the map center for protection. All four SemperFi games were losses. |
| Stable scout goals | The candidate deferred small changes to recent scouting orders. All four NullBot games were losses. |
| Earlier HQ, factory capacity, outward surveys and recognition | Against NullBot, median loss time increased from 874.5 to 1,606.5 seconds, with every game still ending in defeat. Against SemperFi, median loss time fell from 940.5 to 879.0 seconds despite more droids delivered by minute six. The bundle was rejected. |
| Confirmed ground pressure | The native differential showed a reproducible profile activation and sustained defense response. All eight isolated Gamma games against SemperFi and NullBot remained losses and had no logged active profile. The recognition change was retained for its verified response to a short legal sighting. |

The exploratory stock suite scheduled 112 matches across the adaptive v1 baseline and pilot variants. It recorded 107 TRAGEDY losses and five unscored wall-clock timeouts on Monocot. The earlier bundled candidate's head-to-head pilot produced one scored loss, six wall-clock timeouts and one independent input-journal mismatch on the archived v1 side. The mismatched game is kept as a technical failure. A second direct comparison used only the retained recognition change, two concurrent processes and a longer watchdog. Both Gamma seats reached the game limit with both builds alive and both journals passing.

## Retained opponent response

The adaptive planner combines the existing friendly damage alarm and approved ground silhouettes at short range. A recent hit and at least two nearby mobile weapons from one visually identified opponent can corroborate early pressure near home. Mixed-owner encounters contribute to immediate protection. Only an encounter with a single plausible visible owner supplies the owner-specific damage signal. The planner records the time of the damage, applies the existing two-high and three-low profile hysteresis, and passes its decisions through the same virtual inputs as before.

In the 35-second Gamma fixture, ordinary enemy MG fire damaged a friendly generator, with both builds recognizing the same owner and armed pair for a 3.8-second span. Both registered immediate defense demand of 0.7. At 31.002 seconds the candidate's defense demand was 0.856 against v1's 0.599. The same difference appeared in two locally executed pairs, one of which is archived. The referee controls setup and independently samples health and firing. It passes no data to the AI. [Native fixture and checksums](../tests/field/ground-pressure.json)

The [adaptive archive validated in this iteration](baselines/TRAGEDY-before-oil.wz) has SHA-256 `acbb67cd9ac8e5495363d9d588601f42c695b8a348c4808573bfaa363cc73a3c`. The corresponding fixed-strategy archive had SHA-256 `fc309d7e9e622540dedc811919effd29dfb2c7ed0f61927e248aaeec79890cc6`. [Escorted expansion follow-up](escorted-oil-2026-12-11.md)

| Final playable policy | v1 wins / surviving timeouts / losses | Current wins / surviving timeouts / losses |
|---|---:|---:|
| Gamma against SemperFi | 0 / 0 / 6 | 0 / 0 / 4 |
| Gamma against NullBot | 0 / 0 / 6 | 0 / 0 / 4 |
| Gamma head-to-head | 0 / 2 / 0 | 0 / 2 / 0 |
| Monocot against Nexus | 0 / 2 / 2 | 0 / 3 / 1 |

The Monocot comparison yielded one additional surviving timeout for the candidate, with both builds scoring zero wins across four games each. Both still held a median six rigs against Nexus's 13.5 at minute four. This sample leaves the opening territorial gap and the overall strength target unresolved.

## Verification

The final tree passed 70 JavaScript tests and three Python checks, including byte-for-byte package reproduction. Native checks with the final archive passed for ground, VTOL and uplink visibility, radar blips, ECM, rediscovery of free oil, recon success and blocked travel, unit service, grouped departures, air recognition, economy recovery and save/load continuation. [Visibility](../tests/visibility/README.md) · [Reconnaissance](../tests/recon_field/README.md) · [Field tests](../tests/field/README.md) · [Save/load](../tests/savegame/README.md)

The tournament evidence covers 130 games, including 118 scored results, 11 wall-clock timeouts and one input-journal mismatch. Across the 121 audited TRAGEDY player journals from scored matches, the checker verified 386,604 gestures. Observed peaks were ten inputs in a rolling second and 300 in a rolling minute of game time.

## Reproduce the comparisons

Use the portable or installed 4.7.0 executable through `WZ2100_BIN` or `--engine`. Recover the exact adaptive v1 package from Git and freeze the candidate before starting the series.

```powershell
python -c "from pathlib import Path; import subprocess; Path('v1.wz').write_bytes(subprocess.check_output(['git', 'show', '1948cbc:dist/TRAGEDY.wz']))"
python tools/compare_builds.py --baseline v1.wz --candidate dist/TRAGEDY.wz --phase calibration --pairs 4 --jobs 2
python tools/compare_builds.py --baseline v1.wz --candidate dist/TRAGEDY.wz --phase heldout --pairs 4 --jobs 2 --wall-timeout 480
python tools/compare_builds.py --baseline v1.wz --candidate dist/TRAGEDY.wz --phase direct --case gamma-direct --pairs 4 --jobs 2 --wall-timeout 480
```

The comparison command freezes packages, interleaves external-opponent games by seat and archives the exact scenarios. The direct phase namespaces the archived build so both sides load the adaptive AI and get independent audits. Long games under high concurrent load can exhaust the wall-clock watchdog. Use lower concurrency and check the technical failure counts before interpreting the scoring. [Comparison runner](../tools/compare_builds.py)
