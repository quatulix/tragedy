# TRAGEDY · Local Elo history

![Eight AIs from the first recorded build to the latest observation](elo-history.png)

[Current standings](elo-current.png) · [Last full league](elo-current.json) · [Interactive timeline](elo-history.html) · [Full-size SVG](elo-history.svg) · [CSV](elo-history.csv) · [Full leagues in order](elo-full-leagues.txt) · [All observations](elo-history.json)

Download the interactive HTML file and open it locally to inspect individual benchmarks and compare each TRAGEDY rating with its original value.

## The common reference

Standard TRAGEDY uses **1,680 games between the seven built-in opponents**. Each full rating combines the same 1,680 results with the 28 games of exactly one build and round. The eight players receive a new [batch Elo fit](../tools/elo.py) for each observation. The model centers the field on 1,500 with a 400-point scale and a prior standard deviation of 300. The stock ratings can still move a little as their results against TRAGEDY change.

The [reference file](elo-reference-1680.json) holds 20 rounds of 84 games. Each of the 21 stock pairings played 20 times per map and starting position on Gamma and Monocot. Every stock AI played 480 reference games. Each also faced TRAGEDY four times in the full league, giving 484 results per stock opponent and 28 for TRAGEDY. Each full fit contains 1,708 games. Only the TRAGEDY games are new in subsequent benchmarks.

The first three rounds come from the original independent [Windows](elo-2026-12-12.json), [Linux](strength-2026-12-19/reference.json) and [second Linux](strength-2026-12-19/independent_league.json) leagues. Rounds 4–20 are 1,428 additional Windows games. All use Warzone 2100 4.7.0 headless at Medium, equal starting resources, both starts, a 30-minute game clock and the same spectator script. For each new game the collector rechecks the native result, script, difficulty, starting positions and observer. Reference evidence uses checksums of the archived game records for rounds 1–3 and native game log checksums for rounds 4–20. The reference identity is the SHA-256 of its canonical JSON excluding the top-level checksum.

The pool is 90% Windows and 10% Linux. It fixes the stock results across the series. Platform, input rules, opponent mix and sample size remain possible causes of variation. Reusing the same reference creates dependence between estimates. These local ratings apply to this field and map selection.

## Reading the timeline

The migration retained 636 distinct observations with 12,128 TRAGEDY games, including 334 full leagues and 302 partial estimates. The first 406 observations were recorded on Windows. The next 230 came from Linux. Input accounting changed over development, with the current controls starting at benchmark 603. Experiments, controls and fresh repeats of the same package each have their own point. Same-day tests remain separate. No extra point is added for a rescore. The phone trials and the separate UNLEASHED variant stay outside this history.

Filled markers show full leagues. Open markers show partial estimates based on a single package and verified pairs with swapped starts against at least two stock opponents. Technical failures, duplicate games and unmatched legs are excluded. Small samples and different schedules can yield different ratings even with identical code. The thick yellow curve is a [cubic least-squares fit](../tools/elo_timeline.py) of the TRAGEDY values. Each benchmark has equal weight and the trend stops at the last observation. Standings use the latest full result for the measured package.

[Comparison and sensitivity results](elo-recalibration/comparison.json) · [Recalibration notes](elo-recalibration/README.md) · [Original Windows data](elo-history-windows.json) · [Original Windows plot](elo-history-windows.svg) · [Original Linux data](strength-2026-12-19/elo-history-linux.json) · [Original combined plot](elo-gesamt-2026-12-19/elo-gesamt.svg)

## Recording and checking results

```powershell
python tools/run_elo.py --jobs 4
python tools/elo_history.py --label "Expansion trial" $semperFiRun $nullBotRun
python tools/build_reference.py --check
python tools/recalibrate_elo.py
python -m unittest discover -s tests -p "test_elo*.py"
```

The first command launches 28 new games. The second imports one multi-opponent experiment split across directories. League, comparison and calibration runners update the timeline automatically. Use `--resume` after an interrupted league, `--score` to rescore a completed batch and `--no-history` for an isolated result. The separate `--legacy` option reproduces an old 112-game league without changing the new history. The old stock cache is optional only for that mode or UNLEASHED.

The last three commands verify the shared reference, compare all original fits against their archived results, reproduce the migration and test the tools. They run offline without a game installation. Running the recalibration with `--publish` imports the original series once and preserves subsequent observations. Each full point stores both scores per map and opponent in `pairs`. Partial benchmarks retain their original `evidence`. The current league file contains the 28 subject games and the reference digest. The interactive chart and CSV expose the original TRAGEDY rating alongside the common-reference value.
