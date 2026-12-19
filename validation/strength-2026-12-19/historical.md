# Historical comparison on Warzone 2100 4.7.0

**These games used the previous dispatcher.** A follow-up [input review](fresh_menus.md) found repeated placements that reused an open menu. A [second review](scout_inputs.md) found an omitted Alt key on scout orders. A [third review](pages.md) identified missing list selections. These archived measurements predate all three changes. Keep the scores below separate from measurements of the revised release.

The December 19 player (`quay`) gained **14 points in 84 games** against seven stock opponents, improving in all three repetitions. Mean Elo in this Linux pool rose from **1436.4 to 1607.2 (+170.8)**. Most of the gain came on Monocot. Cobra and SemperFi still won most of their games.

[Comparison plan](quay-repeat-plan.json) · [Game ledger](matches.csv) · [Methods and checks](method.md) · [All builds](candidates.csv) · [Further tests](followup.md) · [Current comparison](README.md)

![Points by opponent and map with side-by-side totals](league.svg)

## Independent repetitions

The [previous package](https://github.com/quatulix/tragedy/blob/4a5b5014eb4ad21767a79415782497baf443785a/dist/TRAGEDY.wz) and the [candidate](https://github.com/quatulix/tragedy/blob/5222b7cd48319ba548dab6749ad59769c4b1228b/dist/TRAGEDY.wz) played 168 fresh games at Medium. The engine used its own random seeds. All 84 pairs match on map, opponent, position and repetition. Each league uses the same [84 stock games](reference.json) for the other players. The historical Windows series stays separate.

| Repeat | Previous W / D / L | New W / D / L | Previous points | New points | Previous Elo | New Elo | Δ Elo |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 9 / 4 / 15 | 15 / 2 / 11 | 11 | 16 | 1377.6 | 1560.9 | +183.3 |
| 2 | 14 / 1 / 13 | 17 / 0 / 11 | 14.5 | 17 | 1514.4 | 1603.6 | +89.2 |
| 3 | 10 / 4 / 14 | 16 / 5 / 7 | 12 | 18.5 | 1417.2 | 1657.2 | +240.1 |
| All games, mean Elo | 33 / 9 / 42 | 48 / 7 / 29 | 37.5 | 51.5 | 1436.4 | 1607.2 | +170.8 |

The score rate rose by **16.7 percentage points**. The 70 pairs that also share a seed accounted for 12.5 of the 14 additional points (31 to 43.5). The new player did better in 19 of those pairs, worse in one and equally well in 50.

The descriptive 95% resampling range is +6.0 to +28.0 percentage points when we keep all repeats of each map, opponent and starting position together. Keeping both starting positions together as well gives +4.2 to +30.4. These intervals describe variation across the tested fixtures. Other maps and opponents may give different results.

The initial search examined many candidate policies. The first complete screening league for this build gave a larger estimate (+342.3 Elo). Its games are excluded above, as are all shorter comparisons.

## Which games changed

| Opponent or map | Games per build | Previous points | New points | Δ points |
|---|---:|---:|---:|---:|
| BoneCrusher! | 12 | 2.5 | 4.5 | +2 |
| Cobra | 12 | 0 | 1 | +1 |
| Hover AI | 12 | 11.5 | 12 | +0.5 |
| Nexus | 12 | 9.5 | 12 | +2.5 |
| NullBot | 12 | 1.5 | 8.5 | +7 |
| SemperFi | 12 | 1 | 1.5 | +0.5 |
| Turtle AI | 12 | 11.5 | 12 | +0.5 |
| Gamma | 42 | 21 | 24 | +3 |
| Monocot | 42 | 16.5 | 27.5 | +11 |

The two map rows split the same games as the seven opponent rows. Seven of the 14 extra points came against NullBot. Removing that matchup from the point totals leaves a gain from 36 to 43 points in 72 games per version. The 12 games per opponent are too few to establish an improvement against each of them individually.

## How the opening changed

The first two builders help each other finish the first vehicle factory. Two labs can then work independently on machine-gun damage and half-tracks. The economy tracks outstanding costs and can briefly hold funds for the next upgrade. Builders reserve sites while orders are in progress. Site selection reuses the list of previously observed tiles.

Nearby ground vehicles advance together. The input scheduler selects every member of the group before it issues a shared location order. The planner records the order only after the final input succeeds. When the game drops a movement order, stopped vehicles can try another waypoint. A squad may engage an identified unit only after optical confirmation. Late in a quiet game, part of a large force searches for remaining opposition.

The rows below compare mean counts in the 83 pairs that provided both eight-minute observations. A positive balance means TRAGEDY had more of that item than the opponent in the same game.

| Eight-minute balance | Previous | New | Δ |
|---|---:|---:|---:|
| Working oil derricks | -5.6 | +3.5 | +9.1 |
| Active units, including builders | +5.1 | +10.1 | +5.0 |
| Units produced | +3.4 | +10.6 | +7.1 |
| Research topics completed | -3.1 | -3.5 | -0.4 |

The larger fleet came with a research deficit. Against SemperFi at eight minutes the new player had finished six fewer topics on average and held 5.9 fewer working wells. Against Cobra those gaps were 5.6 topics and 2.1 wells. On these two matchups the new build scored **2.5 of 24 points**.

The [diagnostic script](diagnose.py) also separates the two players’ construction and casualty counts and can split outcomes by opponent. Opening differences and final scores are associated observations. The trial measures the entire package, so it cannot identify each change’s contribution to the rating.

## Direct play

Each map uses four direct games with both slot orders and both starting positions. Rush and Mountain were [reserved](quay-extra-plan.json) for a separate check outside the league. No direct games enter the Elo fit.

| Map | Games | Previous points | New points | Δ points |
|---|---:|---:|---:|---:|
| Gamma | 4 | 1 | 3 | +2 |
| Monocot | 4 | 0 | 4 | +4 |
| Sk-Mountain | 4 | 2 | 2 | 0 |
| Sk-Rush | 4 | 0 | 4 | +4 |

The [direct records](direct.csv) show a four-game sweep on Rush and a split by starting position on Mountain. Each map has only one game per combination of slot and position.

## Where the change falls short

In the [traffic drills](stacks.csv), 42 of 42 wheeled gun vehicles moved at least eight tiles within 32 seconds across four group sizes. The previous package moved none. When a constructor shared a tile with half-track gunners, the new package also moved none of the 42 occupants that far. The normal twelve-gun regression test covers only the first situation.

In the five [additional release scenarios](coverage.json), both packages finished all ten trials without a technical failure. The previous version won once on HighGround and lost nine times. The new one won once in the Rush free-for-all and survived one Bloat team game to the time limit. It lost the other eight games, including both starts against FishBot at T2 and PeacemakerAI with advanced bases. This small sample does not establish a strength gain outside the league.

## Controls and reproducibility

Across all 84 games per package, inputs per game minute changed from 223.2 to 188.9 (-34.3). These rates divide total gestures by total game time. Independent audits enforce at most 10 inputs per second and 300 per minute, including selection and camera movement. All 14 [native checks](quay-functional.json) passed for the earlier package.

A separate test referee initially failed to apply the requested research before static combat drills. All 576 affected cases are [excluded](excluded_practice.csv). Their replacements check active technology and component values before deployment. No league or direct game used that harness.

The Fixed and Unleashed archives were rebuilt from shared sources. Their previous benchmarks refer to earlier packages. No game from either variant is included in this standard-player comparison.

The [method](method.md) describes the checks, scenarios and commands to recompute the comparisons. Archive SHA-256 digests for the paired comparison

- `origin` — `4fd552ec59a7f6c3b3aeae65f781e6c097d173df352633f7be9b20273b4119d1`
- `quay` — `69307a5a5a381789ee6cb2dc687a46859088727d75b78c7d5dccf2e9dc575fa1`
