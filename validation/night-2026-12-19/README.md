# TRAGEDY · Windows opening comparison · 19 December 2026

**Decision.** Retain Reload. Across the six confirmation rounds it scored 95 of 168 points, up from 88.5. Mean local Elo increased by 57.5. The second machine-gun damage research order came 16.6 game seconds earlier on average. The number of wins stayed at 83, with 13 fewer losses and 13 more draws.

Reload gained points on both maps and both starts. Removing any one opponent leaves a gain of at least 2.5 points. It lost two points against Turtle AI and used 4.4 more inputs per minute. All accepted games stayed within the rolling limits. The change applies to the growth policy. Fixed disables it, while Unleashed shares the growth code. Neither variant contributes to the standard ratings.

Warzone 2100 4.7.0, headless Medium, Gamma and Monocot, both starting positions against each of the seven stock variants. Each league used 28 fresh games with a 30-minute game limit and the same [1,680 stock games](../elo-reference-1680.json). All Elo values are local estimates. Each reported mean gives each complete league equal weight.

Control was the [previous release](https://github.com/quatulix/tragedy/blob/97cdbc7840c51675a7b0e77a0989f9b0b8c522ad/dist/TRAGEDY.wz) with SHA-256 `54e72d673d53401b5ac0c731d0045905c44a020bbff83c0a0548513c1733a6ec`. The Reload archive had SHA-256 `ac8c3eaa18fcc11d1dfcb8b55b7b211f07e1c9bb8fac361090359a033eea79a4`.

After the first machine-gun damage project completes during the first 230 seconds, Reload gives the research list up to 500 ms to reflect the next project. An immediate refresh allows research to continue. Otherwise all free labs can skip one ordinary one-second economy cycle, including other useful research. No extra observations, resources or input exemptions were used.

The search included several alternatives. The [confirmation order](confirmation.json) was fixed locally before round six, after reviewing the first four comparisons. Round five had already been scheduled. The confirmation block is the primary check against selection bias. Different maps or opponents could reverse small gains.

### Confirmation

| Round | Control points | Reload points | Control Elo | Reload Elo | Δ Elo |
|---|---:|---:|---:|---:|---:|
| [control6](control6.json) · [reload6](reload6.json) | 13 | 14 | 1435.4 | 1492.5 | +57.1 |
| [control7](control7.json) · [reload7](reload7.json) | 15 | 15.5 | 1545.4 | 1570.4 | +25.1 |
| [control8](control8.json) · [reload8](reload8.json) | 16 | 16 | 1599.5 | 1597.5 | -2.0 |
| [control9](control9.json) · [reload9](reload9.json) | 15 | 16.5 | 1549.1 | 1626.6 | +77.6 |
| [control10](control10.json) · [reload10](reload10.json) | 16 | 16.5 | 1599.8 | 1627.5 | +27.8 |
| [control11](control11.json) · [reload11](reload11.json) | 13.5 | 16.5 | 1464.2 | 1624.0 | +159.8 |
| **Total points and mean Elo** | **88.5** | **95** | **1532.2** | **1589.8** | **+57.5** |

Each build played 168 games. Reload scored higher Elo in 5 of 6 rounds. The paired standard error of the mean difference was 23.3 Elo. The variation describes repeated rounds on these two maps. Matchups recur and engine seeds are uncontrolled.

| Measurement | Control | Reload | Δ |
|---|---:|---:|---:|
| Wins | 83 | 83 | +0 |
| Draws | 11 | 24 | +13 |
| Losses | 74 | 61 | -13 |
| Gamma points | 41 | 45 | +4 |
| Monocot points | 47.5 | 50 | +2.5 |
| Position 1 points | 49 | 50.5 | +1.5 |
| Position 2 points | 39.5 | 44.5 | +5 |
| BoneCrusher! points | 4 | 7.5 | +3.5 |
| Cobra points | 0 | 2 | +2 |
| NullBot points | 14.5 | 18.5 | +4 |
| Hover AI points | 24 | 24 | +0 |
| Turtle AI points | 22.5 | 20.5 | -2 |
| Nexus points | 21.5 | 21 | -0.5 |
| SemperFi points | 2 | 1.5 | -0.5 |
| Mean inputs per minute | 193.1 | 197.5 | +4.4 |
| Peak inputs in one second | 10.0 | 10.0 | +0.0 |
| Peak inputs in one minute | 300.0 | 300.0 | +0.0 |
| Mean MG damage II order in game seconds | 191.5 | 174.9 | -16.6 |

### Screening

| Round | Control points | Reload points | Control Elo | Reload Elo | Δ Elo |
|---|---:|---:|---:|---:|---:|
| [control1](control1.json) · [reload1](reload1.json) | 16.5 | 17 | 1624.4 | 1655.0 | +30.6 |
| [control2](control2.json) · [reload2](reload2.json) | 16 | 16.5 | 1599.5 | 1626.6 | +27.1 |
| [control3](control3.json) · [reload3](reload3.json) | 14.5 | 16 | 1519.1 | 1601.1 | +82.0 |
| [control4](control4.json) · [reload4](reload4.json) | 13.5 | 16.5 | 1464.2 | 1626.9 | +162.7 |
| [control5](control5.json) · [reload5](reload5.json) | 15 | 16.5 | 1546.4 | 1626.3 | +79.9 |
| **Total points and mean Elo** | **75.5** | **82.5** | **1550.7** | **1627.2** | **+76.5** |

Each build played 140 games. Reload scored higher Elo in 5 of 5 rounds. The paired standard error of the mean difference was 24.5 Elo. The variation describes repeated rounds on these two maps. Matchups recur and engine seeds are uncontrolled.

| Measurement | Control | Reload | Δ |
|---|---:|---:|---:|
| Wins | 68 | 76 | +8 |
| Draws | 15 | 13 | -2 |
| Losses | 57 | 51 | -6 |
| Gamma points | 34.5 | 40 | +5.5 |
| Monocot points | 41 | 42.5 | +1.5 |
| Position 1 points | 42.5 | 46.5 | +4 |
| Position 2 points | 33 | 36 | +3 |
| BoneCrusher! points | 4 | 5.5 | +1.5 |
| Cobra points | 0.5 | 1.5 | +1 |
| NullBot points | 14 | 16 | +2 |
| Hover AI points | 19.5 | 20 | +0.5 |
| Turtle AI points | 18.5 | 19.5 | +1 |
| Nexus points | 18.5 | 19 | +0.5 |
| SemperFi points | 0.5 | 1 | +0.5 |
| Mean inputs per minute | 193.8 | 197.7 | +3.9 |
| Peak inputs in one second | 10.0 | 10.0 | +0.0 |
| Peak inputs in one minute | 300.0 | 300.0 | +0.0 |
| Mean MG damage II order in game seconds | 191.5 | 174.9 | -16.6 |

### All comparisons including screening

| Round | Control points | Reload points | Control Elo | Reload Elo | Δ Elo |
|---|---:|---:|---:|---:|---:|
| [control1](control1.json) · [reload1](reload1.json) | 16.5 | 17 | 1624.4 | 1655.0 | +30.6 |
| [control2](control2.json) · [reload2](reload2.json) | 16 | 16.5 | 1599.5 | 1626.6 | +27.1 |
| [control3](control3.json) · [reload3](reload3.json) | 14.5 | 16 | 1519.1 | 1601.1 | +82.0 |
| [control4](control4.json) · [reload4](reload4.json) | 13.5 | 16.5 | 1464.2 | 1626.9 | +162.7 |
| [control5](control5.json) · [reload5](reload5.json) | 15 | 16.5 | 1546.4 | 1626.3 | +79.9 |
| [control6](control6.json) · [reload6](reload6.json) | 13 | 14 | 1435.4 | 1492.5 | +57.1 |
| [control7](control7.json) · [reload7](reload7.json) | 15 | 15.5 | 1545.4 | 1570.4 | +25.1 |
| [control8](control8.json) · [reload8](reload8.json) | 16 | 16 | 1599.5 | 1597.5 | -2.0 |
| [control9](control9.json) · [reload9](reload9.json) | 15 | 16.5 | 1549.1 | 1626.6 | +77.6 |
| [control10](control10.json) · [reload10](reload10.json) | 16 | 16.5 | 1599.8 | 1627.5 | +27.8 |
| [control11](control11.json) · [reload11](reload11.json) | 13.5 | 16.5 | 1464.2 | 1624.0 | +159.8 |
| **Total points and mean Elo** | **164** | **177.5** | **1540.6** | **1606.8** | **+66.2** |

Each build played 308 games. Reload scored higher Elo in 10 of 11 rounds. The paired standard error of the mean difference was 16.3 Elo. The variation describes repeated rounds on these two maps. Matchups recur and engine seeds are uncontrolled.

| Measurement | Control | Reload | Δ |
|---|---:|---:|---:|
| Wins | 151 | 159 | +8 |
| Draws | 26 | 37 | +11 |
| Losses | 131 | 112 | -19 |
| Gamma points | 75.5 | 85 | +9.5 |
| Monocot points | 88.5 | 92.5 | +4 |
| Position 1 points | 91.5 | 97 | +5.5 |
| Position 2 points | 72.5 | 80.5 | +8 |
| BoneCrusher! points | 8 | 13 | +5 |
| Cobra points | 0.5 | 3.5 | +3 |
| NullBot points | 28.5 | 34.5 | +6 |
| Hover AI points | 43.5 | 44 | +0.5 |
| Turtle AI points | 41 | 40 | -1 |
| Nexus points | 40 | 40 | +0 |
| SemperFi points | 2.5 | 2.5 | +0 |
| Mean inputs per minute | 193.4 | 197.6 | +4.2 |
| Peak inputs in one second | 10.0 | 10.0 | +0.0 |
| Peak inputs in one minute | 300.0 | 300.0 | +0.0 |
| Mean MG damage II order in game seconds | 191.5 | 174.9 | -16.6 |

### All measured builds

Each numbered result links to the verified reports of both starts. An isolated score is sensitive to the engine seed and cannot establish an improvement.

| Trial | Change | Leagues | Points / games | Mean Elo |
|---|---|---|---:|---:|
| arc | Try the shorter outer exploration route first | [1](arc1.json) | 15 / 28 | 1545.4 |
| bench | Use a spare builder if the first lab is late | [1](bench1.json) | 15 / 28 | 1548.9 |
| college | Bench with Reload | [1](college1.json) | 16.5 / 28 | 1627.4 |
| control | Unchanged package | [1](control1.json) [2](control2.json) [3](control3.json) [4](control4.json) [5](control5.json) [6](control6.json) [7](control7.json) [8](control8.json) [9](control9.json) [10](control10.json) [11](control11.json) | 164 / 308 | 1540.6 |
| delta | Earlier generator and less overlap between survey routes | [1](delta1.json) | 15.5 / 28 | 1574.2 |
| flank | Prefer isolated radar contacts with small early waves | [1](flank1.json) | 15 / 28 | 1546.0 |
| local | Limit outpost jobs to nearby builders | [1](local1.json) | 14 / 28 | 1493.8 |
| pods | Prioritize rocket damage and heavy machine guns | [1](pods1.json) | 14 / 28 | 1491.8 |
| reload | Wait for the next research list | [1](reload1.json) [2](reload2.json) [3](reload3.json) [4](reload4.json) [5](reload5.json) [6](reload6.json) [7](reload7.json) [8](reload8.json) [9](reload9.json) [10](reload10.json) [11](reload11.json) | 177.5 / 308 | 1606.8 |
| solo | Reload with an inland retry for a single stalled scout | [1](solo1.json) | 17 / 28 | 1653.5 |
| spear | Reload with an earlier opportunity for the first armed vehicle | [1](spear1.json) | 14 / 28 | 1492.8 |
| twin | Reload with twin machine guns before engine research | [1](twin1.json) [2](twin2.json) [3](twin3.json) [4](twin4.json) | 64 / 112 | 1600.2 |
| yard | Reduce overlap with rejected first factory sites | [1](yard1.json) | 15.5 / 28 | 1573.6 |

### Verification

The [audit index](audit.csv) covers 1008 distinct native logs across 36 full leagues. Each entry gives the game and input journal digests, the final score, and the simulated time of the first accepted second MG damage research order in milliseconds when observed. The logs were checked again locally against the frozen package, observer, scenario, final report and input limits. Only completed valid attempts are scored. Interrupted attempts in Reload 5 and Control 6 were resumed with the original archives. Successful results were preserved.

Run `python validation/night-2026-12-19/verify.py` from the repository root to reproduce all ratings and check the schedules, reference, build identities, input peaks and [timeline](../elo-history.json). The [current standings](../elo-current.json) describe a single full league.
