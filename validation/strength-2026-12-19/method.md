# Reading and reproducing the strength measurements

These tests use the regular player on the unmodified Linux build of Warzone 2100 4.7.0. All rated games use the two [stock challenges](../../research/04-testing/) with Medium difficulty, normal power, bases and tech level 1, no scavengers and a 30-minute simulation limit. See the [control rules](../../design/fair-play-and-controls.md) and the two historical exceptions below. The unrestricted variant contributes no results.

Earlier archives allowed retained menus and omitted a separate Alt input on scout orders. The [modifier review](scout_inputs.md) defines the replacement comparison. See the [transaction review](fresh_menus.md) before interpreting the earlier results or attempting to reproduce them with the current package.

## What counts as a league

The [reference](reference.json) is a fresh, complete 112-game league using the standard archive at commit `4a5b5014eb4ad21767a79415782497baf443785a`. Its settings include the executable and observer digests. The 84 games between the seven stock players stay fixed throughout a comparison. This avoids introducing a second source of variation into the rating. Every complete round runs 28 games for TRAGEDY against those seven players, on Gamma and Monocot, once from each position. The stock games count once in each fit. They supply no additional independent observations of TRAGEDY.

The [project scorer](../../tools/run_elo.py) assigns one point for a win, half a point for a draw or a timeout with both players still in contention, and zero for a loss. It respects an engine-confirmed result at the time limit. There is no material or kill tiebreaker. Each complete round gets a separate [regularized batch Elo fit](../../tools/elo.py) with a 1500 center, 400 scale and 300 prior standard deviation. The number reported over repeated rounds is the arithmetic mean of those fits. It is specific to this pool and engine. The Windows history remains separate.

## Comparing two builds

For a paired series the old and new packages run in separate processes, with the same map, opponent, start and repetition. Their launch order alternates. The engine chooses seeds independently. Starting the processes together often yields equal seeds. The ledger reports the actual replay seeds, including mismatches. The primary comparison includes all scheduled games. The equal-seed subset serves as a sensitivity check. Its composition may differ from the schedule.

A win replacing a loss adds one point, and a draw replacing a loss adds half a point. The paired score script averages these differences and reports them in percentage points. It resamples 20,000 times with a fixed analysis seed. One interval keeps repeats of each map, opponent and starting side together. Another also keeps both sides together. These intervals describe sensitivity to the sampled fixtures. Neither corrects for selection among many experiments. Complete repetitions reserved for confirmation are reported separately from discovery. Small screens and incomplete opponent sets receive no league Elo.

The [build ledger](candidates.csv) lists every frozen policy, package SHA-256, aggregate stock score and decision. Different rows played different schedules. Totals across the ledger are unsuitable for ranking builds. The [game ledger](matches.csv) has one row per accepted TRAGEDY stock game, including each reference game involving TRAGEDY. Its identifiers include batch, repetition and starting position. A finished batch includes both positions for every opponent and map it covers. The separate [direct ledger](direct.csv) contains build-against-build games with both slot orders and both starting positions. Those games do not enter the stock ratings.

## Diagnosing losses

The eight-minute comparison keeps each side's own values and subtracts the opposing values in that same game. Include only pairs with all required observations. Shorter games still count in the score and Elo. A larger margin in wells or active vehicles is favorable. Lower numbers are preferable for enemy kills and destroyed constructors. Splits by final score are retrospective and cannot by themselves establish a cause.

The engine's [droidsLost field](../../research/upstream/4.7.0/src/gamehistorylogger.cpp#L531-L539) reads the multiplayer kill statistics. On the [projectile path](../../research/upstream/4.7.0/src/projectile.cpp#L1703-L1755) the source and friendly-fire tests govern the call that [increments both loss and kill counters](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/multistat.cpp#L790-L815). The `credited_losses_8` columns count losses credited as kills. Use the actual unit count for the force still in play. The [observer](../../research/04-testing/observer.js#L49-L59) independently counts constructor destruction events for `lost_trucks_8`. They can exceed credited losses. The evidence cannot identify the cause of each discrepancy.

## Checks and boundaries

Each accepted stock result passes the project's game checks. During collection the replay identifies the loaded package, and the original gesture journal is audited against both rolling limits, 10 inputs per second and 300 per minute. A crash or failed audit has no score. The ledger preserves log digests, seed, outcome and input counts. The scripts here check those recorded data and recompute the scores. Reauditing individual gestures requires the original raw logs or a fresh run.

The [opening observations](openings.csv) come from independent short diagnostic games. A separate observer takes samples and ends each simulation after its stated horizon. No player receives that data. [Formations](formations.csv), [one-sided weapon upgrades](upgrades.csv) and [defenses](defenses.csv) use static practice players. For firing trials, remaining value is the sum of each vehicle's build cost times its remaining health fraction. The measurements omit production queues, upgrades in progress and replacements. [Stack movement](stacks.csv) and [recovery](recovery.csv) are functional scenarios. Neither the diagnostics nor the synthetic policy checks award points.

### Compatibility checks

The [coverage record](coverage.json) uses the [five release scenarios](../../tools/run_release_suite.py) with each package and both starting positions. This covers a free-for-all, a team game, two regular slots, a T2 opponent and a high-oil map with advanced bases. The real-time process guard was extended from 600 to 2,400 seconds to allow concurrent games. The simulation limit stayed at 30 game minutes. Each record includes the scenario, replay seed, active scripts, package and journal digests, native TRAGEDY outcome and input peaks. A surviving contender at timeout is listed separately. A defeated host can end the match with the other player still labeled as a contender. Count that host as defeated. These checks do not contribute to any league rating.

### Traffic checks

[Stack observations](stacks.csv) compare native exercises of 32 seconds each, from the setup at 102 ms through 32,102 ms. The reported peak is the largest number at least eight tiles from the original location at the same instant. The four group sizes are 6, 8, 12 and 16. Selection, waypoint and incoming groups used wheeled machine guns. In the mixed groups one wheeled constructor shared the tile with machine guns on half-tracks. Count all inputs in the window, including subsequent scouting and construction. A selection can be accepted without any subsequent travel. The [standard traffic test](../../tests/field/README.md) exercises the twelve-gun case.

### Replaced static trials

The first 576 static formation, upgrade and defense trials have been [excluded](excluded_practice.csv). In the original harness a call to `completeResearch` after the start of the match left the stock weapon values in place. A separate control read 17 damage and a 700 ms pause for the heavy machine gun despite the requested upgrades. In the repeated control the values were 32 and 560 ms. This setup issue was confined to the independent static trials. Normal players purchase and complete research in the engine.

In the replacement harness the referee sets the research during `eventStartLevel`. It checks every requested topic on each side before deploying either formation, records the engine's actual weapon and armor values, and rejects incomplete setups. The [setup ledger](practice_setup.csv) includes those values and the raw referee log digest for each segment. Only the replacement series are used in the three practice tables.

## Recompute from the checked-in evidence

From the repository root, run the following with Python 3.9 or later.

```sh
d=validation/strength-2026-12-19
python3 "$d/verify.py"
python3 "$d/paired_scores.py" quay-repeat
python3 "$d/diagnose.py" quay-repeat
python3 "$d/check_duels.py"
python3 "$d/check_coverage.py"
python3 "$d/check_drills.py"
python3 "$d/check_field.py"
python3 "$d/check_upgrades.py"
python3 "$d/check_setup.py"
```

## Run new games

Set `WZ2100_BIN` to the 4.7.0 executable. The first run below uses a clean temporary directory, creates a fresh reference on the current system and takes 112 games. The second runs the 28 games involving the new package. Repeat the two 28-game arms against the same fresh reference for more samples. Use distinct output paths for each run. Each invocation produces a JSON result and an SVG chart. The engine supplies fresh seeds, so the results will vary.

```sh
out=$(mktemp -d)
git show 4a5b5014eb4ad21767a79415782497baf443785a:dist/TRAGEDY.wz > "$out/TRAGEDY.wz"
python3 tools/run_elo.py --no-history --jobs 4 --package "$out/TRAGEDY.wz" --output "$out/reference.json"
python3 tools/run_elo.py --no-history --jobs 4 --reuse-stock "$out/reference.json" --output "$out/new.json"
```

With the same engine, observer and challenges as the recorded reference, `--reuse-stock validation/strength-2026-12-19/reference.json` also works for either package. A different engine build requires its own reference. The scorer rejects incompatible settings.
