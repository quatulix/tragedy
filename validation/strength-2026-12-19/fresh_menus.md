# Counting purchase inputs

This review covers the menu-only revision. The later [scout input review](scout_inputs.md) describes the additional control changes and the new experiment.

The [control specification](../../design/fair-play-and-controls.md) sets a minimum of three inputs after selecting a builder. An identical existing selection is free. The earlier dispatcher kept the construction menu open in its virtual state. This allowed a second attempt by the same selected builder to use only an icon and a placement click. The timing checks correctly counted every recorded step but could not establish that each separate attempt had paid for a fresh menu.

## Scope of the review

We read the [168 historical journals](reused_panels.csv) using the digests from the original three paired leagues. Count a purchase without a fresh menu if its uninterrupted sequence of recorded inputs for that key had no panel step since the preceding command. This is a conservative reconstruction. Earlier logs do not explicitly identify cancelled transactions.

| Historical build | Games | Build commands | Without fresh menu | Of those, accepted | Games affected |
|---|---:|---:|---:|---:|---:|
| Original, `origin` | 84 | 11,356 | 2,401 | 485 | 84 |
| First release, `quay` | 84 | 10,452 | 1,355 | 382 | 80 |

One research order per build and one production order in the original build also reused the menu. The specifications permit a retained production view under certain conditions. We charge a fresh menu for every purchase now, even when it would be possible to reuse it. Historical scores and input timestamps are unmodified. They describe the earlier controller only.

## Current controls

- Each construction or module attempt pays a fresh construction menu, icon and placement. Failure or cancellation cannot transfer credit to the next attempt.
- Each research or production order pays a fresh menu followed by a purchase. Design, selection, camera and other costs remain additional. The rolling windows and fatigue thresholds are unchanged.
- The [dispatcher](../../multiplay/skirmish/tragedy/motor.js) records a transaction number and the type of menu. The [independent journal reader](../../research/04-testing/audit_inputs.py) checks that the steps were paid in order within one transaction. Reusing the same key and actor does not carry credit between transactions.
- Historical files without transaction numbers remain readable for timing analysis. Use `audit_inputs(path, require_actions=True)` to require numbered actions. Logs cannot mix the two formats.

The [dispatcher tests](../../tests/fairplay.test.js) exercise two consecutive attempts of each kind with a retained selection, including a rejected placement. The [reader tests](../../tests/test_purchase_inputs.py) include a missing icon, using a cancelled menu for a new attempt, a changed actor and a transaction identifier reused after completion.

For the [intermediate comparison](strict104-plan.json), both strategies receive exactly the same revised motor. Only that file differs between each earlier strategy and its new control. The original with fresh purchases is `entry`. The first release with fresh purchases is `berth`. The earlier Elo change does not count toward this comparison.

## Counterexamples from actual games

We took the first two completed fixture pairs of the new comparison solely for an input check. These were Gamma against Cobra and Monocot against SemperFi, both from position two. The [four numbered journals](receipts104.json) contained 463 build commands, 214 production orders and 107 research orders. Each had the required steps. Of 449 build commands on the same fixtures in round one of the earlier comparison, 106 had no new menu step.

Each of the 784 purchase sequences was then checked with six individual changes to a copy. We removed the menu, substituted the wrong menu, separated the menu from the command with a cancellation, changed the actor, reused the transaction number and removed the number. We also deleted the icon for each construction attempt. The independent sequence checks caught all 5,167 changes without using gesture timing to detect the faults. The [summary checker](check_purchases.py) verifies coverage and the historical counts against the game ledger. These are control tests only. All four original games stay in the planned comparison.

## Rebuild both archives

In a full Git checkout of this revision, run the following command. The script reads both historical packages from the local object database and checks their published SHA-256 digests. The only file content it replaces is the dispatcher. It also reproduces the Linux ZIP creator field in both archives. The original package used the Windows creator byte. Both outputs must match the registered packages byte for byte.

```sh
python3 validation/strength-2026-12-19/rebuild_controls.py --historical
```

Add `--output /path/to/new/directory` to save both packages. The directory must be new to avoid overwriting existing files.

## Native checks for the revised controller

All [14 checks](purchase-functional.json) passed on the revised package, including six visibility fixtures totalling 24 snapshots. The first ECM run reached only three of four native saves in 45 seconds on a busy host. The [repeat](snapshot-berth.json) allowed up to 150 wall-clock seconds, keeping the same game, package, simulated timeline, four-save minimum and visibility assertions. Use `--snapshot-timeout 150` with the [native visibility checker](../../tests/visibility/check_native.py) to allow that much time. Its default is still 45 seconds.

To verify the published counts, run `python3 validation/strength-2026-12-19/check_purchases.py` from the repository root.
