# Further tests of the earlier standard player

These earlier experiments used retained purchase menus and omitted the extra scouting modifier and list selections. They document the [historical comparison](historical.md). Read the [current comparison](README.md) for results under the revised input rules.

## Sensitivity to the stock opponents' games

A [second complete league](independent_league.json) used fresh games for every pairing. It used the same Linux executable, settings and observer as the first league. The standard release at [commit 5222b7c](https://github.com/quatulix/tragedy/tree/5222b7cd48319ba548dab6749ad59769c4b1228b) earned 17.5 points in 28 games, with 16 wins, three draws and nine losses. The fitted Elo was 1633.5. Of the 84 games between stock players, 13 had different scores from the first league.

To isolate the effect of those 84 games on the historical comparison, keep the original 168 TRAGEDY games fixed and change only the stock field used by the scorer.

| Field for the other players | Original player, mean Elo | Released player, mean Elo | Difference |
|---|---:|---:|---:|
| Original | 1436.4 | 1607.2 | +170.8 |
| Independent | 1441.6 | 1622.0 | +180.3 |

These are two estimates from the same three paired repetitions. The difference between the estimates measures sensitivity to the field. The independent player's 28 new games stay separate. The [game and input log digests](independent_proof.json) tie each observation to a scheduled fixture.

## How often does a repeat differ?

Two identical copies of the release played the same schedule against the four stronger stock opponents. Each game had just **one** copy and one stock opponent. We checked the replay seeds, package hashes, reports and entire gesture logs independently. All 32 games remain outside the league totals.

| [Control sample](mirror84-report.json) | Pairs | Points A | Points B | Same score | Same input sequence |
|---|---:|---:|---:|---:|---:|
| All scheduled games | 16 | 7 | 7 | 14 | 0 |
| Identical replay seed | 11 | 3 | 4 | 10 | 0 |

For identical seeds the first differing gesture occurred after a median of 107.7 seconds. None of the 16 pairs ended at exactly the same time. The comparison establishes that even runs with equal seeds can differ. It does not identify a cause, measure a universal error rate or justify subtracting a fixed amount from a score.

## What finished in the laboratories

In the three paired comparisons, 24 games per build against SemperFi and Cobra reached twelve minutes. Those two opponents accounted for the largest remaining deficits. The [3,382 completions](projects.csv) in these 48 games reconcile to the [engine counters](research_games.csv) after subtracting the three initial topics on each side.

| At twelve minutes | Original | Release | Opponents against release |
|---|---:|---:|---:|
| Mean nominal cost of finished projects, research points | 16,585 | 18,560 | 30,435 |
| Half-tracks | 24/24 | 24/24 | 22/24 |
| Third MG damage upgrade | 17/24 | 22/24 | 12/24 |
| Lab module technology | 7/24 | 6/24 | 24/24 |
| First lab speed upgrade | 0/24 | 0/24 | 23/24 |
| First vehicle armour upgrade | 0/24 | 0/24 | 4/24 |

The release completed half-tracks later than the original, at a median of 321.9 vs 242.5 seconds. The opponents took 434.9 seconds. Both sides finished the first sensor project in all games with the released player. The opponents got there at a median of 254.9 seconds and the release at 473.7 seconds. This early sensor project leads to a sensor tower, the command relay, lab modules and finally the first research speed upgrade.

Completed costs use the [stock research table](../../research/upstream/4.7.0/data/mp/stats/research.json). Incomplete projects contribute zero. A high total does not guarantee useful technologies. The engine's `recentResearchPerformance` counts laboratory updates with an assigned subject, which can include time spent waiting for power. It cannot establish research output. These are additional measurements of the same games. They contribute no extra wins or losses.

## What changed in short tests?

In three more [opening trials](measured_openings.csv), each build played the same four fixtures within its trial. Use the complete common observation window when comparing units, oil and input counts. The first lab speed milestone is capped at this window when it did not occur. Input counts include every gesture through the matching observer sample.

| Trial and measurement | Control | Variant | Before | After |
|---|---|---|---:|---:|
| course87, nominal project points in 15 minutes | dividend | graduate | 113,640 | 126,240 |
| course87, total inputs in 15 minutes | dividend | graduate | 10,327 | 10,669 |
| docks90, vehicle-seconds stalled near a plant | quay | tandem | 640 | 345 |
| docks90, paid production orders in 13 minutes | quay | tandem | 190 | 194 |
| early92, mean seconds to first completed sensor | graduate | major | 385.7 | 317.4 |
| early92, mean seconds to power module technology | graduate | major | 443.4 | 466.3 |

The traffic trial counted an armed vehicle after 40 seconds without moving from a tile with at least two other droids and within five tiles of a working plant. Observation began after three minutes. The variant sent new production to other available factories. One game accounted for all 345 seconds in this arm.

In early92, Cobra defeated graduate after 855.002 seconds on Gamma in position one. The observer had been scheduled to stop at 900 seconds. We retained that loss and all 19 other starts. We used 840 seconds, the last whole minute observed in every game. This change to the observation window followed the early loss. These diagnostic games do not enter the league standings.

## Distance between workers and orders

In 16 separate diagnostic starts, we followed 580 accepted orders after minute three. A separate observer sampled friendly buildings and workers every five seconds. The distance uses the worker's most recent position at payment, rounded to three decimal places. A job counts as finished if the correct building was operational at the paid site, or the same building had a higher installed module count, before another accepted order for that project. A second worker may have helped. The table excludes jobs with less than two minutes of follow-up.

| Type and distance | Ready in 60 s | Ready in 120 s | Orders |
|---|---:|---:|---:|
| Base building, under 14 tiles | 71 | 78 | 81 |
| Base building, 14 or more | 8 | 14 | 32 |
| Module, under 14 | 63 | 75 | 80 |
| Module, 14 or more | 2 | 27 | 51 |
| Derrick, under 14 | 94 | 94 | 102 |
| Derrick, 14 or more | 31 | 54 | 147 |
| Guard tower, under 14 | 11 | 11 | 14 |
| Guard tower, 14 or more | 1 | 5 | 41 |

Slow journeys explain part of the one-minute gap, especially for modules. The differences can also reflect access, obstructions or combat. The [job records](assignments.csv) and [trace index](job_traces.csv) include the larger one-minute sample. The observations motivated trials of local dispatch. None of the diagnostics contribute to Elo.

## Price-matched engagements

The [216 additional engagements](batteries.csv) use the corrected startup protocol. The referee checked that each requested project had taken effect before deployment. Both sides were inert. We used three rotations with the player slots exchanged for each formation. The total [build cost](battery_costs.csv) of the opposing units differed by less than four percent. A formation led if its remaining units had more build power after weighting each unit by its fraction of health at elimination or 100 seconds.

| Opponent | Control | Alternative | Led in control | Led with alternative |
|---|---|---|---:|---:|
| Five twin MGs and four medium rocket arrays | Five twin and seven heavy MGs | Add hull armour | 3/6 | 6/6 |
| Eight twin MGs, two heavy MGs and two medium cannons | Five twin and seven heavy MGs | Five heavy MGs and five rocket pods | 0/6 | 5/6 |
| Ten twin MGs | Ten twin MGs | Four light and four heavy gunners with two escorts | 3/6 | 0/6 |
| Ten twin MGs | Ten twin MGs | Six light cannons on half-tracks | 3/6 | 6/6 |

Differences in research, production time and marching order matter in a full match. Only a separate headless comparison against live stock opponents can establish an Elo estimate. In particular, a favourable formation at equal cost can arrive too late to protect a frontier.

## Reproduce the checks

Run these commands from the repository root with Python 3.

```sh
d=validation/strength-2026-12-19
python3 "$d/check_reference.py"
python3 "$d/check_jobs.py"
python3 "$d/check_projects.py"
python3 "$d/check_samples.py"
python3 "$d/check_repeatability.py"
python3 "$d/check_batteries.py"
python3 "$d/test_evidence.py"
```

[Main comparison](README.md) · [Methods](method.md) · [Build ledger](candidates.csv)

## Does one opponent explain the gain?

We removed one opponent at a time, including **all** stock games involving it, and refitted the smaller round robin. Each pool has its own mean. Compare the two players only within a row. The same procedure then removed a map and every game on it. The two right columns reuse the same TRAGEDY games with different sets of stock games.

| Pool | Games per version | Original points | Released points | Δ Elo, first field | Δ Elo, second field |
|---|---:|---:|---:|---:|---:|
| Complete | 84 | 37.5 | 51.5 | +170.8 | +180.3 |
| Without BoneCrusher! | 72 | 35 | 47 | +169.8 | +180.2 |
| Without Cobra | 72 | 37.5 | 50.5 | +170.9 | +179.4 |
| Without Hover AI | 72 | 26 | 39.5 | +174.3 | +184.6 |
| Without Nexus | 72 | 28 | 39.5 | +156.6 | +161.3 |
| Without NullBot | 72 | 36 | 43 | +109.3 | +109.6 |
| Without SemperFi | 72 | 36.5 | 50 | +175.6 | +189.6 |
| Without Turtle AI | 72 | 26 | 39.5 | +179.7 | +185.5 |
| Monocot alone | 42 | 16.5 | 27.5 | +238.4 | +239.1 |
| Gamma alone | 42 | 21 | 24 | +62.1 | +63.8 |

The largest reduction comes from omitting NullBot. The gain on Gamma alone was just three points in 42 games per version. These are overlapping subsets of the original comparison. The [calculation](sensitivity.py) requires a complete game ledger even for an opponent that is about to be excluded.

### A separate test on FishNets

A [plan](fish59-plan.json) locked the three historical packages, map, opponent and twenty repetitions with both starts before the first game. On *Sk-FishNets* against NullBot, the original strategy scored 27 points in 40 games (21 wins, 12 draws, 7 losses), the fixed baseline 27 (22, 10, 8), and Quay 34 (33, 2, 5). All draws reached the time limit. There were no technical replacements. Quay improved from 11 to 14 points at the first start relative to the original and from 16 to 20 at the second.

The paired score difference was +17.5 percentage points. Resampling complete two-start repetitions gave a 95% range of +8.75 to +26.25 points against the original. The 34 games sharing an engine seed across the two packages account for all seven extra points. The held-out test concerns one opponent on one map with historical controls. It contributes no games to the current Elo estimate. See the [complete records](fish59.json) and their [verification script](verify_heldout.py).
