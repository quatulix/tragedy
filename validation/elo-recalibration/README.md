# One reference for Windows and Linux

All 636 original benchmarks were recovered and fitted again. The 334 full leagues and 302 partial estimates still contain exactly 12,128 TRAGEDY games. No package, start, game score or original timestamp changed. No Elo gain is attributed to the change in calibration.

[Standings](../elo-current.svg) · [Timeline](../elo-history.svg) · [All scores](../elo-history.csv) · [Method](../elo-history.md) · [Comparison data](comparison.json)

| Measurement | Original | Shared reference | Change | Sample |
|---|---:|---:|---:|---|
| Stock games per standard fit | 84 | 1,680 | +1,596 | 21 pairings × 2 maps × 2 starts |
| Mean absolute stock rating shift from benchmark 406 to 407 | 56.43 | 19.12 | -37.31 Elo | 7 stock AIs |
| Mean standard deviation of each stock AI’s observed ratings | 37.28 | 23.61 | -13.68 Elo | 7 AIs × 636 fits |
| Latest TRAGEDY rating | 1565.36 | 1601.04 | +35.68 Elo | Same 28 games, 15 wins / 2 draws / 11 losses |

The change at the platform boundary also includes a different build and a change from a 28-game league to an eight-game trial. The seven stock ratings can still move because all eight ratings are estimated jointly. A larger pool gives observed differences between stock opponents more weight relative to the model’s prior. It can spread the standings farther apart.

## Sensitivity to the stock games

Holding all 28 post-release games fixed, selecting just one of the 20 stock rounds produced TRAGEDY ratings from 1562.1 to 1585.6 Elo. Omitting each round in turn and retaining the other 19 gave 1597.1 to 1604.3 Elo. These ranges describe sensitivity to the selection of stock games. They do not measure uncertainty from the TRAGEDY games or give a confidence interval.

The reference includes 18 Windows rounds and two Linux rounds. It fixes the mix across the history. It cannot remove platform differences in the TRAGEDY games themselves. The two maps and starting positions remain equally represented.

## Previously registered strategy comparison

The [registered plan](../strength-2026-12-19/tabs146-plan.json) compares three rounds per build. The original paper trail retains the original ratings. This table is a secondary analysis with the new reference. The post-release round stays separate.

| Build | Points / 84 | Original mean Elo | Shared mean Elo |
|---|---:|---:|---:|
| origin3 | 22.5 | 1257.3 | 1146.9 |
| harbor3 | 48 | 1558.0 | 1599.1 |
| Difference | +25.5 | +300.8 | +452.2 |

## Evidence and reproduction

The [frozen games](../elo-reference-1680.json) contain three independent archived rounds plus 17 additional native rounds. The [collector](../../tools/build_reference.py) checks the game logs against the scenario, both AI descriptors and native outcomes using the project runner. Raw profiles and logs remain local. The [migration tool](../../tools/recalibrate_elo.py) matches historical results by build and match evidence, checks the old Elo against the original reference, and replaces only the derived estimates in the standard series.

The [Windows league archive](windows-leagues.jsonl) stores one JSON object per round with the benchmark ID, package checksum and 28 TRAGEDY game records. The verifier combines each round with the same 84 [original stock games](../elo-2026-12-12.json) and checks the full 112-game digest against the [Windows history](../elo-history-windows.json). This reproduces all 279 Windows leagues without copying the stock games 279 times. The [Linux archive](../strength-2026-12-19/README.md#linux-elo-history) supplies the remaining 55 full leagues. The original file checksums in `comparison.json` use LF line endings for portability across Git checkouts.

Run `python tools/build_reference.py --check` and `python tools/recalibrate_elo.py` from the repository root to verify the reference and the migration. With the original native profiles present, `python tools/build_reference.py` also rechecks the new game logs. `python tools/play_reference.py` only fills missing native results. A fresh simulation may produce different results and cannot replace a frozen reference.

## Validation on 19 December 2026

- The 1,428 new games had 1,428 distinct native log digests. There were 1,319 finishes and 109 regular game time limits. No technical retry was needed.
- The migration verified 5,088 ratings and retained the 636 original benchmark IDs. The first full league was independently rescored from its raw directory at 1103.117699 Elo. Running the publication twice left all 11 generated history, standings and comparison files byte-identical.
- All 42 Elo tests and 114 JavaScript tests passed in an isolated checkout of the release files. The wider Python suite reported three archive byte comparisons that failed on Windows. The 46 files inside the three rebuilt archives matched the published files byte for byte. The calibration leaves the game code and packages unchanged.
