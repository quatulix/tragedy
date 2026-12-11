# Playing strength of the release build

A win earns one point and a loss earns zero. A draw or reaching the time limit while still in the game earns half a point. Eliminated teams keep their losses. The tables list technical failures separately.

[Individual matches, starting positions, final states and input audits](matches.json)

## Gamma against three built-in bots

| Matchup | Games | Wins | Draws/timeouts | Losses | Technical failures | Points per scored game |
|---|---:|---:|---:|---:|---:|---:|
| gamma-stock-Cobra-TRAGEDY | 16 | 0 | 0 | 16 | 0 | 0.000 |
| gamma-stock-Cobra-TRAGEDY-Fixed | 16 | 0 | 0 | 16 | 0 | 0.000 |
| gamma-stock-nb_generic-TRAGEDY | 16 | 1 | 2 | 13 | 0 | 0.125 |
| gamma-stock-nb_generic-TRAGEDY-Fixed | 16 | 0 | 2 | 14 | 0 | 0.062 |
| gamma-stock-semperfi-TRAGEDY | 16 | 0 | 0 | 16 | 0 | 0.000 |
| gamma-stock-semperfi-TRAGEDY-Fixed | 16 | 0 | 0 | 16 | 0 | 0.000 |

## Monocot against Nexus

| Matchup | Games | Wins | Draws/timeouts | Losses | Technical failures | Points per scored game |
|---|---:|---:|---:|---:|---:|---:|
| monocot-nexus-TRAGEDY | 40 | 1 | 28 | 11 | 0 | 0.375 |
| monocot-nexus-TRAGEDY-Fixed | 40 | 2 | 26 | 12 | 0 | 0.375 |

## Other opponents, maps and teams

| Matchup | Games | Wins | Draws/timeouts | Losses | Technical failures | Points per scored game |
|---|---:|---:|---:|---:|---:|---:|
| bloat-teams-mixed-TRAGEDY | 2 | 0 | 0 | 2 | 0 | 0.000 |
| highground-nb_generic-TRAGEDY | 2 | 0 | 1 | 1 | 0 | 0.250 |
| ntw-PeacemakerAI-TRAGEDY | 2 | 0 | 0 | 2 | 0 | 0.000 |
| rush-ffa-mixed-TRAGEDY | 2 | 0 | 1 | 1 | 0 | 0.250 |
| startup-t2-FishBot_v0_5_3-TRAGEDY | 2 | 0 | 0 | 2 | 0 | 0.000 |

## Head-to-head comparison on Gamma

| Matchup | Games | Wins | Draws/timeouts | Losses | Technical failures | Points per scored game |
|---|---:|---:|---:|---:|---:|---:|
| Gamma-adaptive-vs-fixed | 16 | 0 | 16 | 0 | 0 | 0.500 |

## Validation

The tables cover 202 matches with 0 technical failures. The independent log checker audited 1,090,142 virtual inputs from the TRAGEDY variants. The highest counts in rolling windows were 10 inputs in one second and 300 in 60 seconds of game time.

The records identify the input files and starting positions. Random choices by built-in opponents can vary across runs of the same matchup. The scores describe this sample and do not establish a general ranking.
