# Reading and reproducing the strength measurements

The current comparison uses the standard player on an unmodified Linux build of Warzone 2100 4.7.0. All rated games use the two [stock challenges](../../research/04-testing/) with Medium difficulty, normal power, starting bases, technology level 1, no scavengers and a 30-minute simulation limit. The unrestricted variant contributes no results.

Three [input rules](../../design/fair-play-and-controls.md) matter when comparing earlier archives. Separate reviews cover [fresh purchase menus](fresh_menus.md), [Alt on scout orders](scout_inputs.md) and [list tabs and filters](pages.md). Only the last generation is used for the current estimate. The two superseded sets of schedules retain their individual completed-game digests in [the first exclusion record](superseded115.json) and [the second](superseded144.json). No results from either set enter the estimate, regardless of which build was ahead when the missing inputs were identified.

The [replacement plan](tabs146-plan.json) fixes the three strategies, the stock field, the 28 fixtures per round and the number of rounds. The [first duel schedule](tabs-extra-plan.json) and [economic duel schedule](tabs-rival-plan.json) exchange the engine slot and starting position separately. Both schedules stay outside Elo.

The [result summary](current.json) can be recomputed from the published game and reference tables with [current.py](current.py).

The [game ledger](matches.csv) and [candidate index](candidates.csv) retain the earlier development history, including exploratory controllers. Only `tabs146-origin3`, `tabs146-harbor3` and `tabs146-levy3` contribute to the current registered comparison. The [purchase ledger](purchases.csv) covers these three arms and the [production](field146-plan.json), [targeting](optics147-plan.json), [oil expansion](refit165-plan.json), [survey routing](paths167-plan.json), [generator timing](starts173-plan.json), [early formations](ranks183-plan.json), [reinforcements](accord190-plan.json), a [fresh routing repeat](survey195-plan.json), [limited reinforcement orders](rescue197-plan.json) and a [new generator trial](repeat207-plan.json) screens. The [direct purchase ledger](duel_purchases.csv) covers both players in the new duel schedules. For each journal the auditor reconstructs the one-second and one-minute windows, verifies the fatigue delay and then checks each transaction. The CSV checks independently reconcile totals and journal digests against the corresponding game ledger. These aggregate files cannot recover the order of the raw gestures. The underlying journals stay in the testing workspace.

The input counts separate list choices, menus, filters, construction icons, component tabs and Alt key presses. `designs` is the number of completed design sequences. Their eight ordinary steps are part of `other_inputs`. The latter also contains camera moves, selections and the commands outside purchases. Counts for scouts, groups and partial receipts describe commands already counted. A rejected purchase consumes its full sequence. An interrupted attempt can add a paid menu or tab without a purchase.

The [formation records](formation_orders.csv) count all gestures on the opening assembly orders in the [two-opponent trial](ranks183-plan.json), including abandoned selections. A recipient counts only when the engine accepted the order for that vehicle. Repeated recipients count one for each additional delivery to the same vehicle within that match. For example, a vehicle that receives three orders contributes two repeats. The peak is the greatest number delivered to one vehicle in any single game. First wave time records the first successful ordinary group scout in milliseconds, or zero when absent. The [checks](check_formations.py) reconcile the journal hashes and the command counts with the native match records and purchase ledger.

## What counts as a league

The historical [reference](reference.json) is a fresh, complete 112-game league using the standard archive at commit `4a5b5014eb4ad21767a79415782497baf443785a`. Its settings include the executable and observer digests. The 84 games between the seven stock players stay fixed throughout a comparison. This avoids introducing a second source of variation into the rating. Every complete round runs 28 games for TRAGEDY against those seven players, on Gamma and Monocot, once from each position. The stock games count once in each fit. They supply no additional independent observations of TRAGEDY.

The [project scorer](../../tools/run_elo.py) assigns one point for a win, half a point for a draw or a timeout with both players still in contention, and zero for a loss. It respects an engine-confirmed result at the time limit. There is no material or kill tiebreaker. Each complete round gets a separate [regularized batch Elo fit](../../tools/elo.py) with a 1500 center, 400 scale and 300 prior standard deviation. The number reported over repeated rounds is the arithmetic mean of those fits. It is specific to this pool and engine. The Windows history remains separate.

## Comparing two builds

For a paired series the old and new packages run in separate processes, with the same map, opponent, start and repetition. Their launch order alternates. For panels with more than two arms the launch order rotates. The engine chooses seeds independently. Starting the processes together often yields equal seeds. The ledger reports the actual replay seeds, including mismatches. The primary comparison includes all scheduled games. The equal-seed subset serves as a sensitivity check. Its composition may differ from the schedule.

A win replacing a loss adds one point, and a draw replacing a loss adds half a point. The paired score script averages these differences and reports them in percentage points. It resamples 20,000 times with a fixed analysis seed. One interval keeps repeats of each map, opponent and starting side together. Another also keeps both sides together. These intervals describe sensitivity to the sampled fixtures. Neither corrects for selection among many experiments. Complete repetitions reserved for confirmation are reported separately from discovery. Small screens and incomplete opponent sets receive no league Elo.

The [build ledger](candidates.csv) lists every frozen policy, package SHA-256, aggregate stock score and decision. Different rows played different schedules. Totals across the ledger are unsuitable for ranking builds. The [game ledger](matches.csv) has one row per accepted TRAGEDY stock game, including each reference game involving TRAGEDY. Its identifiers include batch, repetition and starting position. A finished batch includes both positions for every opponent and map it covers. The separate [direct ledger](direct.csv) contains build-against-build games with both slot orders and both starting positions. Those games do not enter the stock ratings.

## Diagnosing losses

The eight-minute comparison keeps each side's own values and subtracts the opposing values in that same game. Include only pairs with all required observations. Shorter games still count in the score and Elo. A larger margin in wells or active vehicles is favorable. Lower numbers are preferable for enemy kills and destroyed constructors. Splits by final score are retrospective and cannot by themselves establish a cause.

The engine's [droidsLost field](../../research/upstream/4.7.0/src/gamehistorylogger.cpp#L531-L539) reads the multiplayer kill statistics. On the [projectile path](../../research/upstream/4.7.0/src/projectile.cpp#L1703-L1755) the source and friendly-fire tests govern the call that [increments both loss and kill counters](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/multistat.cpp#L790-L815). The `credited_losses_8` columns count losses credited as kills. Use the actual unit count for the force still in play. The [observer](../../research/04-testing/observer.js#L49-L59) independently counts constructor destruction events for `lost_trucks_8`. They can exceed credited losses. The evidence cannot identify the cause of each discrepancy.

## Checks and boundaries

Each stock result in the current comparison passes the project's game checks. During collection the replay identifies the loaded package, and the original gesture journal is audited against both rolling limits, 10 inputs per second and 300 per minute. A crash or failed audit has no score. The ledger preserves log digests, seed, outcome and input counts. The scripts here check those recorded data and recompute the scores. Reauditing individual gestures requires the original raw logs or a fresh run.

The [opening observations](openings.csv) come from separate diagnostic games. In the first two batches, `opening01` and `opening02`, twenty ordinary games continued beyond the six minutes used for their opening measurements. None contributed points. In the later batches, a separate observer requested a stop after the stated horizon. No player receives these samples. The [inventory check](check_inventory.py) matches journals across both tables, checks the sample values and excludes all scored games. The [stopped inventory](diagnostics.csv) also includes eighteen logging runs from `site09`, `labtrace` and `vision31` which have no row in the opening table. The two tables therefore must not be added together. For these short runs, `inputs` retains the count at the exact second named by `until_s`. The last observation (`sample_ms`) is ordinarily 2 ms later. `inputs_at_sample` counts through that observation. The observer stops the game about 1.2 seconds later. `journal_inputs` includes the remaining actions through engine shutdown. We audit the entire journal. [Formations](formations.csv), [one-sided weapon upgrades](upgrades.csv) and [defenses](defenses.csv) use static practice players. For firing trials, remaining value is the sum of each vehicle's build cost times its remaining health fraction. The measurements omit production queues, upgrades in progress and replacements. [Stack movement](stacks.csv) and [recovery](recovery.csv) are functional scenarios. Neither the diagnostics nor the synthetic policy checks award points.

### Compatibility checks

The earlier [coverage record](coverage.json) uses the [five release scenarios](../../tools/run_release_suite.py) with each package and both starting positions. This covers a free-for-all, a team game, two regular slots, a T2 opponent and a high-oil map with advanced bases. The real-time process guard was extended from 600 to 2,400 seconds to allow concurrent games. The simulation limit stayed at 30 game minutes. Each record includes the scenario, replay seed, active scripts, package and journal digests, native TRAGEDY outcome and input peaks. A surviving contender at timeout is listed separately. A defeated host can end the match with the other player still labeled as a contender. Count that host as defeated. These checks do not contribute to any league rating.

### Traffic checks

[Stack observations](stacks.csv) compare native exercises of 32 seconds each, from the setup at 102 ms through 32,102 ms. The reported peak is the largest number at least eight tiles from the original location at the same instant. The four group sizes are 6, 8, 12 and 16. Selection, waypoint and incoming groups used wheeled machine guns. In the mixed groups one wheeled constructor shared the tile with machine guns on half-tracks. Count all inputs in the window, including subsequent scouting and construction. A selection can be accepted without any subsequent travel. The [standard traffic test](../../tests/field/README.md) exercises the twelve-gun case.

### Replaced static trials

The first 576 static formation, upgrade and defense trials have been [excluded](excluded_practice.csv). In the original harness a call to `completeResearch` after the start of the match left the stock weapon values in place. A separate control read 17 damage and a 700 ms pause for the heavy machine gun despite the requested upgrades. In the repeated control the values were 32 and 560 ms. This setup issue was confined to the independent static trials. Normal players purchase and complete research in the engine.

In the replacement harness the referee sets the research during `eventStartLevel`. It checks every requested topic on each side before deploying either formation, records the engine's actual weapon and armor values, and rejects incomplete setups. The [setup ledger](practice_setup.csv) includes those values and the raw referee log digest for each segment. Only the replacement series are used in the three practice tables.

## Recompute from the checked-in evidence

From the repository root, run the following with Python 3.10 or later.

```sh
d=validation/strength-2026-12-19
python3 "$d/verify.py"
python3 "$d/paired_scores.py" tabs146 --arms origin3 harbor3
python3 "$d/paired_scores.py" tabs146 --arms harbor3 levy3
python3 "$d/paired_scores.py" tabs146 --arms origin3 levy3
python3 "$d/diagnose.py" tabs146 --arms origin3 harbor3
python3 "$d/check_modifiers.py"
python3 "$d/check_pages.py"
python3 "$d/check_purchases.py"
python3 "$d/check_formations.py"
python3 "$d/current.py" --check
python3 "$d/check_duels.py"
python3 "$d/check_coverage.py"
python3 "$d/check_drills.py"
python3 "$d/check_field.py"
python3 "$d/check_upgrades.py"
python3 "$d/check_setup.py"
python3 "$d/check_reference.py"
python3 "$d/check_jobs.py"
python3 "$d/check_projects.py"
python3 "$d/check_samples.py"
python3 "$d/check_openings.py"
python3 "$d/check_inventory.py"
python3 "$d/check_repeatability.py"
python3 "$d/check_batteries.py"
python3 "$d/test_evidence.py"
```

To examine two arms of a panel, pass their column suffixes with `--arms`. For example, these commands use the same 28 fixtures in two of the four arms of streets75.

```sh
python3 "$d/paired_scores.py" streets75 --arms quay market
python3 "$d/diagnose.py" streets75 --arms quay market
python3 "$d/plot.py" streets75 comparison.svg --arms quay market
```

## Run new games

Use a full Git checkout with the historical commits available. Set `WZ2100_BIN` to an unmodified Warzone 2100 4.7.0 executable. The [package builder](rebuild_controls.py) verifies all fifteen hashes, including twelve exploratory packages, before writing the archives to a new directory. No source in the checkout is replaced.

The following run uses a fresh 112-game league on the local machine and then reuses only the 84 games between stock players. The first call supplies the 28 games for `origin3` in round one. The remaining eight calls each run 28 new games. Results use separate JSON and SVG files. The archive comparison below keeps league history unchanged. Each invocation gets fresh engine seeds. This sequential example reproduces the schedule and model. To increase the chance of matching seeds, the recorded experiment launched separate engines together for each fixture in a rotating order.

```sh
d=validation/strength-2026-12-19
out=$(mktemp -d)
python3 "$d/rebuild_controls.py" --pages --output "$out/players"
python3 tools/run_elo.py --no-history --jobs 4 --package "$out/players/origin3.wz" --output "$out/origin3-1.json"
for round in 1 2 3
do
  for player in origin3 harbor3 levy3
  do
    if [ "$player-$round" = "origin3-1" ]; then continue; fi
    python3 tools/run_elo.py --no-history --jobs 4 --package "$out/players/$player.wz" \
      --reuse-stock "$out/origin3-1.json" --output "$out/$player-$round.json"
  done
done
```

With a matching executable, observer and challenges, the checked-in [stock reference](reference.json) is also usable via `--reuse-stock`. In that case run all nine arms including `origin3` in round one with the same reference. A different engine build requires its own reference. The scorer rejects incompatible settings.

## Refit smaller leagues

Run `python3 "$d/sensitivity.py" tabs146 --arms origin3 harbor3` to remove every game involving a specific opponent or map and then fit the project scorer again. Both arms use the same reduced stock schedule. The first field uses the original stock games. The second uses the independent league. Add `--json` for all per-round differences or `--arms` with two distinct suffixes for a multi-arm league. Copies of the same observations in different sensitivity checks are counted only once in the main league totals.

## Stopped development games

The [inventory](diagnostics.json) lists the strategy names, fixture sets, observer digests and sampling times for the short diagnostic panels. The first strategy in each panel is its own reference. The inventory was assembled after the games. Five instrumented builds added development logs and never entered the rating. The other archive hashes are in [the candidate table](candidates.csv). The [detailed research sample](measured_openings.csv) overlaps this inventory. Its games are counted only once.

Each [diagnostic row](diagnostics.csv) refers to a separate input journal and an external field log. The field observer supplied no information to a live player. The short games deliberately stop after a whole five-second sample and are ineligible for points. One player in `early92` lost at 855.002 seconds. The common sample for all 20 members of that panel is 840 seconds, before the natural loss and before the requested 900-second stop. That loss stays flagged. The other panels use the requested time.

The first factory, production and research columns are accepted order times in seconds. A blank entry means the order had not been accepted by the sample. In the field columns, count working oil derricks, finished factories, labs and generators, constructors and armed units still present. The input and rejection totals used in the [within-panel differences](diagnostic_totals.csv) stop at the sample. `inputs_at_stop` separately records all gestures through the actual termination. Counts across starts are summed. The seed column counts matching pairs relative to that panel's reference. An improvement in these short measurements does not establish a win-rate change.

The [consistency check](check_openings.py) reconstructs the totals from the per-game table, checks all named fixtures and archive hashes, and reconciles the overlapping detailed sample. Digest checks establish which records were used. Verification from raw input and observer logs was performed separately in the test workspace.

One additional [opening attempt](superseded188.json) was stopped during the first fixture. A reused label pointed at an older package. All four processes were terminated before reaching the sampling time. The replacement [four-player list](duty189-guard.json) uses distinct names and was checked against the shared input adapters before restarting as `duty189`. No observation from the interrupted run is used.
