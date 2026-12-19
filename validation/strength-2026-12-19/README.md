# Standard TRAGEDY on Warzone 2100 4.7.0

The standard player (`harbor3`) scored **48 points from 84 games** against seven stock opponents. The previous strategy on the same input controller (`origin3`) scored **22.5**. Their mean Linux ratings were **1257.3 and 1558.0 Elo (+300.8)**.

Each build played three rounds with both starts on Gamma and Monocot. There are 28 games per build in each round. Each rating uses the same 84 games between the stock opponents to complete the league. The official Windows history is separate. This comparison measures a change in strategy under the [current controls](pages.md). It does not estimate the cost of the new controls relative to the original archive.

[Registered plan](tabs146-plan.json) · [Results and intervals](current.json) · [Match ledger](matches.csv) · [Methods](method.md) · [Candidate decisions](candidates.csv)

![Paired points by opponent and map with total points and mean ratings](league-tabs.svg)

## Primary comparison

| Round | Original W / D / L | Current W / D / L | Original points | Current points | Original Elo | Current Elo | Δ Elo |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 / 5 / 18 | 14 / 3 / 11 | 7.5 | 15.5 | 1254.6 | 1542.0 | +287.3 |
| 2 | 5 / 5 / 18 | 14 / 4 / 10 | 7.5 | 16 | 1258.7 | 1555.8 | +297.1 |
| 3 | 5 / 5 / 18 | 15 / 3 / 10 | 7.5 | 16.5 | 1258.5 | 1576.4 | +317.9 |
| Total, mean rating | 15 / 15 / 54 | 43 / 10 / 31 | 22.5 | 48 | 1257.3 | 1558.0 | +300.8 |

The score share changed by **+30.4 percentage points**. The descriptive 95% resampling range was +18.5 to +42.9 percentage points across the 28 map, opponent and start combinations. Keeping both starts together gives +16.1 to +45.8 across 14 map and opponent pairs. These intervals describe variation between tested matchups. A wider map pool or a different opponent set could change the result.

The engine chose the seeds. All 84 fixture pairs count. In the 53 pairs with matching seeds, points moved from 15.5 to 32.5. The current player earned more in 24, the same in 29 and less in 0. A [same-build repeatability test](mirror84-report.json) illustrates why even a shared seed does not guarantee identical play.

Some simultaneous launches had the same engine seed on different fixtures. We found 78 distinct seeds for the original strategy and 77 for the current one. As a secondary check, omit both members of any pair whose seed appeared in another fixture pair on either side. The remaining 76 pairs scored 22.5 to 45. This subset is unbalanced. The official comparison above keeps every scheduled result.

## Changes in play

Two constructors work together on the first factory. The economy reserves power for outstanding purchases, splits early research between stronger guns and half-tracks, and keeps track of surveyed construction sites. Nearby vehicles receive a paid group scouting order. An interrupted advance can try an inland waypoint. The player records actual recipients, and direct attacks require a valid optical contact.

| Opponent or map | Games per build | Original points | Current points | Δ points |
|---|---:|---:|---:|---:|
| BoneCrusher! | 12 | 0 | 4 | +4 |
| Cobra | 12 | 0 | 1.5 | +1.5 |
| Hover AI | 12 | 6.5 | 12 | +5.5 |
| Nexus | 12 | 5.5 | 10 | +4.5 |
| NullBot | 12 | 1 | 9 | +8 |
| SemperFi | 12 | 0 | 0.5 | +0.5 |
| Turtle AI | 12 | 9.5 | 11 | +1.5 |
| Gamma | 42 | 5.5 | 23 | +17.5 |
| Monocot | 42 | 17 | 25 | +8 |
| Position 1 | 42 | 10 | 27 | +17 |
| Position 2 | 42 | 12.5 | 21 | +8.5 |

At eight minutes, 84 of the 84 pairs had measurements for all four players. Each gap below subtracts the stock opponent in that game. The unit counts include workers. The engine's research counter counts topics with different costs. Neither count measures combat power on its own.

| Mean per match at 8 min | Original | Current | Δ | Original gap | Current gap |
|---|---:|---:|---:|---:|---:|
| Working oil derricks | 8.79 | 14.38 | +5.60 | -8.19 | +1.65 |
| Live droids | 18.11 | 19.40 | +1.30 | +4.12 | +7.48 |
| Droids built | 20.06 | 24.88 | +4.82 | +4.31 | +8.80 |
| Lost builders | 0.69 | 0.58 | -0.11 | +0.27 | -0.69 |
| Research counter | 12.39 | 11.49 | -0.90 | -2.71 | -3.75 |

Against Cobra, the current player's mean gaps at eight minutes were -6.4 working derricks and -5.7 research topics across 12 pairs. Against SemperFi, the current player's mean gaps at eight minutes were -8.8 working derricks and -5.5 research topics across 12 pairs. These are observations within a comparison of whole strategies. The experiment cannot assign an Elo value to any single change.

## Where the player still loses

Against Cobra and SemperFi, the standard player scored 2 points from 24 games. It trailed the opponent in research count after eight minutes in 24 of 24 games and had fewer completed derricks in 21. In 14 of those 24 games it had built at least as many droids as its opponent but had fewer still on the field.

Across all 31 losses, the mean eight-minute differences were +2.6 droids built, -2.6 live droids and -7.8 completed derricks. Counts refer to 31 games with measurements. These [descriptive groups](current.json) were selected after inspecting the outcomes. They identify a problem with early losses and expansion under pressure but do not determine their cause.

## How much the rating depends on the field

The [refits](sensitivity.py) use a second stock field and drop one map or one opponent at a time. Dropping an opponent removes its matches against every other player too. Compare rating differences within rows. These fits reuse the same player games.

| Field | Games per build | Original points | Current points | Δ Elo | Δ Elo, second field |
|---|---:|---:|---:|---:|---:|
| Full field | 84 | 22.5 | 48 | +300.8 | +324.5 |
| Without BoneCrusher! | 72 | 22.5 | 44 | +275.5 | +298.2 |
| Without Cobra | 72 | 22.5 | 46.5 | +294.6 | +320.4 |
| Without Hover AI | 72 | 16 | 36 | +260.7 | +279.6 |
| Without Nexus | 72 | 17 | 38 | +297.5 | +306.8 |
| Without NullBot | 72 | 21.5 | 39 | +245.5 | +252.8 |
| Without SemperFi | 72 | 22.5 | 47.5 | +307.1 | +336.6 |
| Without Turtle AI | 72 | 13 | 37 | +333.2 | +348.1 |
| Monocot only | 42 | 17 | 25 | +171.5 | +171.0 |
| Gamma only | 42 | 5.5 | 23 | +358.3 | +383.7 |

## Economic alternative

The third registered strategy (`levy3`) changes how outstanding costs are reserved and staggers investments in modules. It also tries a different plot after a placement failure. The [patch](levy.patch) and the [comparison plan](tabs146-plan.json) document the exact candidate and decision rule.

| Strategy | Games | W / D / L | Points | Mean Elo | Inputs/min |
|---|---:|---:|---:|---:|---:|
| `origin3` | 84 | 15 / 15 / 54 | 22.5 | 1257.3 | 224.7 |
| `harbor3` | 84 | 43 / 10 / 31 | 48 | 1558.0 | 200.0 |
| `levy3` | 84 | 40 / 8 / 36 | 44 | 1508.2 | 195.5 |

Relative to `harbor3`, the change for `levy3` was -4 points and -49.9 Elo. Its paired score difference had a 95% resampling range of -10.1 to +0.0 percentage points by starting fixture. The three individual rating differences were -39.9, -52.2, -57.5. The experiment did not establish a reliable advantage for the investment changes. The standard package remains `harbor3`.

## Direct play

Each [head-to-head](direct.csv) series exchanges both the engine slot and starting position. The second player in the table is the candidate. A draw gives each side half a point. These 56 games contribute no league points.

| Series | Reference | Candidate | Games | Candidate W / D / L | Reference points | Candidate points |
|---|---|---|---:|---:|---:|---:|
| League maps | origin3 | harbor3 | 16 | 14 / 2 / 0 | 1 | 15 |
| Three additional maps | origin3 | harbor3 | 24 | 14 / 5 / 5 | 7.5 | 16.5 |
| Investment changes | harbor3 | levy3 | 16 | 7 / 3 / 6 | 7.5 | 8.5 |

On the three additional maps, `harbor3` scored FishNets 5/8, Mountain 3.5/8, Rush 8/8. Rush accounts for eight of the nine points of total margin. On Mountain, the earlier strategy scored one point more. The [direct schedule](tabs-extra-plan.json) fixes the maps, positions and number of repetitions.

## Further experiments

Each row compares a candidate with a fresh `harbor3` arm on the same fixtures. Candidates in the same batch share the control games. The shortened schedules include stronger opponents more often, so results from different rows are unsuitable for ranking builds. None of these trials contributes to the primary estimate.

| Series | Candidate | Change | Games per build | Same seed | Control points | Trial points | Δ points |
|---|---|---|---:|---:|---:|---:|---:|
| field146 | [`bastion3`](bastion3.patch) | Forward production | 16 | 9 | 6 | 5.5 | -0.5 |
| optics147 | [`glint3`](glint3.patch) | Camera and focus fire | 8 | 3 | 1.5 | 3 | +1.5 |
| refit165 | [`prospect`](prospect.patch) | Oil inspection on an existing route | 28 | 15 | 13.5 | 13 | -0.5 |
| refit165 | [`rotation`](rotation.patch) | Builder handoff | 28 | 17 | 13.5 | 11.5 | -2 |
| paths167 | [`crisscross`](crisscross.patch) | Unexplored land along a route | 8 | 7 | 1 | 3 | +2 |
| paths167 | [`sextant`](sextant.patch) | Less overlap between trips | 8 | 5 | 1 | 2 | +1 |
| starts173 | [`livewire`](livewire.patch) | Generator after a local claim | 16 | 12 | 4 | 3 | -1 |
| starts173 | [`windmill`](windmill.patch) | Earlier power generator | 16 | 7 | 4 | 5.5 | +1.5 |
| ranks183 | [`company`](company.patch) | Limit repeat gathering orders | 8 | 3 | 0.5 | 0 | -0.5 |
| ranks183 | [`phalanx`](phalanx.patch) | Assemble before advancing | 8 | 6 | 0.5 | 0 | -0.5 |
| accord190 | [`pincer`](pincer.patch) | Relieve an isolated gunner | 28 | 19 | 15.5 | 16 | +0.5 |
| survey195 | [`crisscross`](crisscross.patch) | Unexplored land along a route | 8 | 5 | 2.5 | 3 | +0.5 |
| rescue197 | [`lifebuoy`](lifebuoy.patch) | Limit repeated orders for reinforcements | 8 | 2 | 0.5 | 1 | +0.5 |
| repeat207 | [`windmill`](windmill.patch) | Earlier power generator | 16 | 11 | 3.5 | 4 | +0.5 |

Route coverage changed the score by +2 points in the first comparison and +0.5 in a fresh repetition of the same 8 starting fixtures. Both trials use identical player packages. The second sample was collected after reviewing the first.

Early power generation changed the score by +1.5 points in the first comparison and +0.5 in a fresh repetition of the same 16 starting fixtures. Both trials use identical player packages. The second sample was collected after reviewing the first.

In eight games each, switching from `phalanx` to `company` changed the number of [assembly inputs](formation_orders.csv) from 2,266 to 304. Repeated orders received by the same vehicle within a game changed from 797 to 11. The maximum number of orders for one vehicle was 32 and 4, respectively. A lower command cost alone did not qualify the change for release.

## Controls and reproduction

- The [shared input controller](pages.md) pays for a fresh menu and a list tab even on the first page. It also charges the obsolete-item filter, component lists, and the [Alt modifier](scout_inputs.md) where applicable. These conservative charges can overcount a simple purchase. The inputs per minute in the table above divide total gestures by total game minutes.
- All three registered builds respected the rolling limits of **10 inputs per second and 300 per minute**. See the [purchase checks](check_purchases.py), [per-game purchase counts](purchases.csv), [direct counts](duel_purchases.csv) and [native checks](tabs-functional.json).
- The [reproduction guide](method.md) covers the league scorer, independent stock field, round and position checks, input audits and reconstruction of fifteen packages. The [summary checker](current.py) recomputes the numbers from the published tables. The raw input journals and replay files remain in the testing workspace.
- The [development ledger](candidates.csv) lists 321 packages, including the reference. The [stock ledger](matches.csv) covers 3,070 player games across completed batches from different phases. The separate [diagnostic inventory](diagnostics.json) covers 1,154 short runs. These observations have no game score. The [inventory check](check_inventory.py) reconciles the overlapping tables and accounts separately for twenty longer games used only to measure the opening.
- Results using previous controllers are preserved in [historical comparisons](historical.md), [further trials](followup.md) and [the menu review](fresh_menus.md). Their Elo values are excluded here.

## Linux Elo history

![Eight players across 230 Linux benchmarks on December 18 and 19](elo-history-linux.png)

[Full-size SVG](elo-history-linux.svg) · [CSV](elo-history-linux.csv) · [Chronological JSON with game identifiers](elo-history-linux.json) · [Released build only](elo-history-standard.png) · [Interactive chart in German](TRAGEDY-Elo-Historie.html)

Download the HTML file and open it locally to select a benchmark, filter by input rules or show only complete leagues. The chart works offline.

The chart orders **3,124 TRAGEDY games** by benchmark completion time in Central European Time. Filled dots mark 55 complete leagues. Open dots show 175 estimates from shorter trials with both starts against at least two opponents. The yellow curve fits all displayed TRAGEDY observations, including experiments and controls. The standings on the right show the final league. The current input rules begin at observation 197. Use the [three registered rounds](#primary-comparison) to measure the strategy change.

The [match ledger](matches.csv) supplies 3,068 games. The two games in `assist` had just one opponent and are excluded. The [independent league](independent_league.json) and the [post-release league](remote211.json) each supply another 28 TRAGEDY games. Games between stock players contribute to each Elo fit but do not count toward the 3,124. This archive is separate from the Windows history.

### Post-release league

A fresh checkout of [94b3fa3](https://github.com/quatulix/tragedy/tree/94b3fa3ba0813d9e07cfac5d9c36fb491946d5f7) supplied the released package. It played 28 new games against the same seven opponents. The other 84 fixtures came from the [stock reference](reference.json). The input audit covered 102,145 gestures and recorded peaks of 10 per second and 300 per minute.

| Same package | Games | Wins / draws / losses | Points per 28 games | Linux Elo |
|---|---:|---:|---:|---:|
| Registered rounds | 84 | 43 / 10 / 31 | 16 | 1558.0 |
| Post-release round | 28 | 15 / 2 / 11 | 16 | 1565.4 |

This additional round stays outside the registered mean. [Plan](remote211-plan.json) · [Standings](remote211.svg) · [Results](remote211.json) · [Input counts and replay digests](remote211-check.json)

From the repository root, run the following command with Python 3.10 or later. It refits the 1,840 ratings from the match records, checks the CSV and reproduces the SVG using the archived timestamps. Omit `--svg linux-history.svg` to check the chart without writing a copy.

```sh
python3 validation/strength-2026-12-19/check_history.py --svg linux-history.svg
```
