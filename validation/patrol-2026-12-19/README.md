# Follow-up leagues · Windows · 19 December 2026

These six leagues followed the [Reload release](../night-2026-12-19/README.md). Each uses 28 new games in headless Warzone 2100 4.7.0 on Medium, both starting positions against seven stock opponents on Gamma and Monocot, with the same [1,680-game reference](../elo-reference-1680.json) and 30-minute game limit. The [audit index](audit.csv) records native game and input journal digests. Every accepted game passed the observer, package, start position and input checks.

## Alternate waypoint for a lone vehicle

Solo allowed one stalled vehicle to take the inland route after a paid order, subject to the same proximity, danger and terrain checks as a group. The first [screening league](../night-2026-12-19/solo1.json) earned 17 points. Over two fresh leagues per build, Reload scored 32 of 56 points and averaged 1601.6 local Elo. Solo scored 30 and averaged 1546.9 (−54.7). Solo gained one point on Gamma and lost three on Monocot. The initial advantage did not repeat. We retained Reload.

## Previous release and Reload

The previous release scored 13.5 points in the final 28-game league. Reload scored 14.5. The local ratings were 1463.6 and 1517.3 (+53.6 before rounding). This single round is separate from the six planned confirmation pairs.

Including screening, confirmation and this last repetition gives 12 matched league schedules per build, 336 games each, with 177.5 vs 192 points and 1534.2 vs 1599.3 mean local Elo (+65.1). The two Reload rounds used to test Solo are excluded from this comparison. Different seeds and the fixed pool of opponents limit the interpretation of small differences.

| Full league | Wins | Draws | Losses | Points | Local Elo | Peak inputs / s | Peak inputs / min |
|---|---:|---:|---:|---:|---:|---:|---:|
| [solo2](solo2.json) | 14 | 1 | 13 | 14.5 | 1518.8 | 10 | 300 |
| [reload12](reload12.json) | 15 | 3 | 10 | 16.5 | 1628.2 | 10 | 300 |
| [solo3](solo3.json) | 15 | 1 | 12 | 15.5 | 1575.0 | 10 | 300 |
| [reload13](reload13.json) | 15 | 1 | 12 | 15.5 | 1575.0 | 10 | 300 |
| [control12](control12.json) | 12 | 3 | 13 | 13.5 | 1463.6 | 10 | 300 |
| [reload14](reload14.json) | 12 | 5 | 11 | 14.5 | 1517.3 | 10 | 300 |

[Latest standings](../elo-current.json) · [Full timeline](../elo-history.svg) · [All full leagues](../elo-full-leagues.txt)
