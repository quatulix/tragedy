# The cost of a scout order

The [4.7.0 command selector](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/order.cpp#L2494-L2526) distinguishes an ordinary location click from Alt plus a location click. The latter orders a ground unit to scout and an aircraft to patrol. The [cursor logic](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/display.cpp#L927-L932) also identifies the modifier.

Earlier TRAGEDY builds used the ground scout order for this intent and paid only for the target click after moving the camera and assembling the selection. This affected both sides of the earlier comparisons, including the version with [fresh purchase menus](fresh_menus.md). Additional input costs can change which orders get through before an interruption or a combat loss. Adding a number to the old gesture counts cannot correct an earlier score.

## What changed

- Each scout order now pays a fresh Alt input immediately before the click. Both inputs count toward the rolling windows and fatigue. Losing the selection, cancelling or replacing the action discards the pending modifier. An ordinary movement order still costs one click with a valid selection and camera.
- One paid click on a mixed group sends the same location to all recipients. As in the stock command selector, ground vehicles scout and VTOLs patrol. The dispatcher records the exact subset of a group that accepted the click. A rejected or partially fulfilled order still costs the full input sequence.
- Ties in effective priority now follow submission time and then task sequence. Previously the earlier expiry won a tie.
- The [independent reader](../../research/04-testing/audit_inputs.py) checks numbered transactions, purchase costs, Alt order and group receipts. Use `audit_inputs(path, require_alt=True)` to reject older journals. The timing reader also checks every journal that declares the new format, even when this option is omitted.

| [Repeated-input test](alt117.json) | Earlier | Revised | Change |
|---|---:|---:|---:|
| Scout inputs per new destination with selection retained | 1 | 2 | +1 |
| Simple movement inputs under the same conditions | 1 | 1 | 0 |
| Paired fixtures using the stock VTOL command | 0/7 | 7/7 | +7 |
| Paired fixtures resolving ties by submission order | 0/7 | 7/7 | +7 |

The seven pairs use the same seven strategies on each side and exercise both first and repeated clicks. They check command dispatch only. The [JS tests](../../tests/fairplay.test.js) also interrupt a transaction after the Alt step and simulate one rejected recipient of a mixed group.

## Real engine checks

Both full-cost builds passed [all 14 cases each](scout-functional.json) in stock 4.7.0. Each had 24 visibility samples and zero premature repeats after loading. The original, earlier reference had 13 scenarios. The extra scenario measures a column of twelve vehicles that start on the same tile.

The first run on both new builds triggered a failure in the test itself. It had allowed only camera actions between group binding and the scout click. The revised checker requires the Alt step, one continuous transaction and all twelve recipients. We [checked both original logs again](traffic119.json), then repeated each game with the new checker. Both fresh games reproduced the same measurements. No limit changed.

| One traffic scenario per build | Menu-only control | New release | Change |
|---|---:|---:|---:|
| Inputs through first order | 13 | 14 | +1 |
| First command in milliseconds | 4,302 | 4,702 | +400 |
| All twelve eight tiles away in milliseconds | 21,602 | 21,602 | 0 |

The [menu-only control](purchase-functional.json) and [current release](../../tests/field/traffic.json) each use the same twelve-vehicle fixture. The time limit is 32 seconds.

## Checking game journals

We took [prefixes](paired117.json) of the first eight input journals per build from the registered series, recording the byte count and hash up to a complete line. The 24 prefixes contain 24,577 inputs, 1,898 purchase attempts and 1,260 scout clicks. There are 1,292 Alt inputs. An interrupted or unfinished transaction can leave a paid modifier without a click. All prefixes passed both readers unmodified.

| Counterexample created on a separate copy | Cases | Caught before | Caught now |
|---|---:|---:|---:|
| Delete the modifier | 1,260 | 0 | 1,260 |
| Duplicate the modifier | 1,260 | 0 | 1,260 |
| Put the click in a new transaction | 1,260 | 0 | 1,260 |
| Substitute a different actor | 1,260 | 1,260 | 1,260 |
| Remove the new format guarantee | 1,260 | 0 | 1,260 |
| Add a recipient outside the clicked group | 400 | 0 | 400 |
| Total | 6,700 | 1,260 | 6,700 |

These counterexamples isolate command accounting without using the timing limits to spot deletions. The [summary checker](check_modifiers.py) cross-checks the recorded counts, archive pairs and coverage. The complete raw input and replay files remain in the test workspace.

## Historical comparison

The [list review](pages.md) superseded the comparison below. Its archives are still reproducible.

The [superseded schedules](superseded115.json) record 72 completed games and 27 games in progress when the missing input was identified. All four series were stopped together. None contributes to the new comparison. Earlier leagues, diagnostic openings and direct matches with these controllers serve as historical evidence only.

The [replacement plan](full116-plan.json) compares three builds in three rounds of 28 games each. All use identical input and command adapters. `ground` has the strategy from the original release, `harbor` the strategy from the first pull request, and `levy` an experimental [change to investment and placement](levy.patch). The [separate duels](full-extra-plan.json) exchange the engine slot and starting position independently. No duel counts toward league Elo.

Run these commands in a full Git checkout to verify the recorded samples and reproduce the five packages. The first reconstruction checks the three builds with the Alt modifier. The second reconstructs the two archived menu-only controls. Only the two modules of the experimental economy are patched in a temporary directory. Add `--output` with a new directory name to keep the generated files.

```sh
python3 validation/strength-2026-12-19/check_modifiers.py
python3 validation/strength-2026-12-19/rebuild_controls.py
python3 validation/strength-2026-12-19/rebuild_controls.py --historical
```
