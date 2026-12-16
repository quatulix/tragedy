# UNLEASHED · Coordinated orders and expansion

[Optimized package](../../dist/TRAGEDY-Unleashed.wz) · [Original UNLEASHED](original.wz) · [Standard opponent](../../dist/TRAGEDY.wz) · [Recomputed comparison](comparison.json) · [Workspace tests](tests.json)

## Against standard TRAGEDY

The optimized package won nine games and drew seven. Its original version won two, drew five and lost nine. On Gamma the optimized version won only once. All seven remaining games on that map reached the 30-minute limit. It won both starting positions in every Monocot pair.

| Results from the UNLEASHED side | Original | Optimized | Change |
|---|---:|---:|---:|
| Gamma, 8 games each | 2/8 | 4.5/8 | +2.5 |
| Monocot, 8 games each | 2.5/8 | 8/8 | +5.5 |
| Total, 16 games each | 4.5/16 | 12.5/16 | +8 |
| Share of available points | 28.1% | 78.1% | +50 pp |

[Original games](../unleashed-2026-12-16/direct.json) · [New games](direct.json) · [Chart](duels.png)

Both series used Warzone 2100 4.7.0 in headless mode on Medium, locked teams, medium energy, tech level 1, no bases and no Scavengers. The spectator occupied slot 0. Each AI played both starts in both script slots, repeated twice on each map. New simulations used fresh seeds. Identical seeds within a swapped pair are allowed, and some paired legs received different seeds. A native win or loss takes precedence. Two active contenders at the time limit earn half a point each. This is a small sample against one particular opponent.

## What changed

The [UNLEASHED script](../../variants/unleashed.js) builds on the same growth planner and engine-filtered observation model. It uses no global map reveal, opponent logs or extra income. A partially visible or fading contact may qualify for an order here. Human-limited TRAGEDY requires stronger optical evidence and keeps its original input limits. The [standard package](../../dist/TRAGEDY.wz) stayed byte-identical throughout these experiments.

- When an enemy is close, each eligible vehicle can act on its current contact ticket. Nearby threats and weakened targets get priority. Allocations discourage excessive concentration on one target. Units in this local fight sit out the marching groups.
- Other available ground units travel toward a shared destination. They keep active scout orders through routine updates. A threat near home can redirect them immediately. Contacts outside the base area have less influence on emergency spending, and mobile threat estimates expire faster.
- Builders consider alternative surveyed sites when placement fails. One spare builder can make a longer survey toward the far edges or the map centre. The coordinates come from the map dimensions and friendly start. Additional factories and labs can be ordered when income and reserves allow.

| First 8 minutes, mean per game for UNLEASHED | Original | Optimized | Change |
|---|---:|---:|---:|
| Accepted orders, excluding camera actions | 456.13 | 573.44 | +117.31 |
| Completed derricks | 9.75 | 13.38 | +3.63 |
| Units produced | 22.38 | 24.69 | +2.31 |
| Units lost | 5.31 | 3.75 | −1.56 |
| Units present | 19.06 | 22.94 | +3.88 |
| Rapid follow-up orders per unit, share | 26.0% | 7.9% | −18.1 pp |

A group command contributes one accepted order. The follow-up metric counts each addressed unit and asks whether its preceding move, scout or attack order was issued less than one second earlier. It fell from 4,128 of 15,849 to 642 of 8,099. Individual targeting changes group sizes, so a rise in command count alone does not measure activity per unit. The outcome cannot be attributed to one change in isolation.

## Selection

Seven short trials used four games apiece with swapped starts against the same standard opponent. Each covered both maps. The 28 trial games are excluded from the final comparison. They guide selection and cannot establish a precise strength ranking.

| Trial | Changes | Points / 4 |
|---|---|---:|
| [Focus](focus.json) | Local target assignment | 1.5 |
| [Column](column.json) | Focus plus shared travel, placement retries and spending changes | 2 |
| [Surge](surge.json) | Column plus early research and production priorities | 1.5 |
| [Tempo](tempo.json) | Surge plus faster factory expansion, target persistence and shorter threat memory | 2 |
| [Range](range.json) | Column with wider builder surveys, expansion and shorter threat memory | 2 |
| [Flank](flank.json) | Column with a single surveyor and shorter threat memory | 3 |
| [Edge](edge.json) | Flank with a survey farther toward each edge and extra production capacity | 3 |

Edge and Flank tied. At eight minutes Edge averaged 13 completed derricks and 3.5 units lost versus 11.25 and 5 for Flank. The final package uses Edge with bounded patrol memory, a fallback when no shared destination is available and equivalent range checks. All final scores come from this exact archive.

## Separate local Elo estimates

Both fresh leagues exceeded the two earlier UNLEASHED ratings. The average rose **133.3 local Elo**, from 1,276.6 to 1,409.9. The optimized package scored 23/56 against stock opponents, up from 16/56. The two largest gains were against Turtle AI (4 to 6.5 points out of 8) and NullBot (0.5 to 3 points out of 8). It still lost all eight games against both Cobra and SemperFi.

| Local estimates | League 1 | League 2 | Mean |
|---|---:|---:|---:|
| Original UNLEASHED | [1,291.5](../unleashed-2026-12-16/league-1.json) | [1,261.7](../unleashed-2026-12-16/league-2.json) | 1,276.6 |
| Optimized UNLEASHED | [1,389.7](league-1.json) | [1,430.2](league-2.json) | 1,409.9 |

[First standings](league-1.png) · [Repeat standings](league-2.png) · [Verified seeds](seeds.json) · [Full comparison](comparison.json)

Keep the optimized build as an optional AI. The head-to-head result does not establish an advantage across the stock field. Standard TRAGEDY averaged [1,437.9 over 22 leagues](../afternoon-2026-12-13/reference-full.json) of the exact control build and scored [1,454.4 in its most recent league](../afternoon-2026-12-13/elo-closing.json). The standard package and its rating history are unchanged.

The seven stock opponents play the same 84 reference fixtures in each fit. Each new league adds 28 fresh games for the exact UNLEASHED archive. The two versions have 56 games apiece against the stock field. Ratings are means of separate eight-player estimates. No human-limited TRAGEDY results enter an UNLEASHED rating. The two maps and small number of repeated leagues limit precision.

## Reproduction

Run `python tools/package_ai.py --unleashed` from the project root. With the Warzone 2100 4.7.0 executable in `WZ2100_BIN`, use a fresh destination in PowerShell.

```powershell
$report = 'research/04-testing/runs/new-unleashed-check'
New-Item -ItemType Directory -Path $report
$common = @('--difficulty', 'Medium', '--games', '2', '--jobs', '2', '--wall-timeout', '1200', '--mod', 'dist/TRAGEDY.wz', '--mod', 'dist/TRAGEDY-Unleashed.wz', '--output', $report)
foreach ($map in 'research/04-testing/gamma-stock.json', 'tests/scenarios/monocot.json') {
    foreach ($repeat in 1, 2) {
        python research/04-testing/run_matches.py @common --scenario $map --bot-a tragedy.js --bot-b tragedy_unleashed.js
        python research/04-testing/run_matches.py @common --scenario $map --bot-a tragedy_unleashed.js --bot-b tragedy.js
    }
}
$batches = @(Get-ChildItem "$report/*/summary.json" | ForEach-Object { $_.DirectoryName })
python tools/score_unleashed.py --output "$report/direct.json" @batches
foreach ($repeat in 1, 2) {
    python tools/run_elo.py --unleashed --jobs 5 --wall-timeout 1800 --reuse-stock validation/unleashed-2026-12-16/league-1.json --order-by validation/unleashed-2026-12-16/league-2.json --output "$report/league-$repeat.json"
}
```

[compare.py](compare.py) rechecks the published reports and hashes and regenerates [comparison.json](comparison.json). [duels.py](duels.py) draws the direct results. The [direct scorer](../../tools/score_unleashed.py) checks loaded archives in each replay, active scripts, swapped starts and native results. The standard side is audited against its gesture limits. The experimental side is checked for accepted direct orders and conflicting actor assignments.
