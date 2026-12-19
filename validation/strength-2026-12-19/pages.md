# Paying for list tabs in Warzone 2100 4.7.0

A human can put a research lab to work with three clicks if the right topic is already visible. The previous dispatcher charged those three steps even when the topic was on a later page. The current standard player budgets a tab selection on **every** purchase, including page one. This can overcharge simple actions. It avoids inferring the position of a hidden interface in a headless match.

| In-view operation with no initial selection | Previous inputs | Revised inputs | Change |
|---|---:|---:|---:|
| Select a lab and start a topic | 3 | 4 | +1 |
| Select a truck and place a structure, filter already set | 4 | 5 | +1 |
| Select a factory and order a known design, filter already set | 3 | 4 | +1 |
| Select a factory, create a design, set the filter and order a unit | 11 | 17 | +6 |

The [motor](../../multiplay/skirmish/tragedy/motor.js) charges for the option to show obsolete entries once across construction, manufacturing and design. A completed toggle survives a cancelled attempt. Restoring a saved game clears the remembered toggle. A purchase tab belongs to one transaction. Each new single-turret design also pays for a tab in each of four lists. The normal camera, selection, timing, fatigue and confirmation rules continue to apply. Fixed shares these inputs. The separate Unleashed player remains outside this comparison.

## Which orders needed another click?

The stock [list layout][layout] has two columns. The [dialog][dialog] provides at most 304 pixels for a list of [46-pixel buttons][buttons] with two pixels between rows. Even without reserving any additional space for the tabs, only six rows fit. The [research view][options] sorts by [icon group][icons] and topic identifier. The [availability rules][available] determine the options. Construction, manufacture and design consult a [shared setting][shared] for older entries.

For each accepted research command in the [event extract](research149.json), take the player's completed topics strictly before the first gesture. Count earlier options only when their prerequisites have finished, they have never been started and they have neither a structure prerequisite nor a conditional disable rule. Omit topics with no prerequisites. Twelve earlier options put the order beyond page one. This is a lower bound. No opponent data or in-game screen access is needed. The extract includes the native log hashes, accepted orders, completion times and qualifying lists.

| Earlier arm | Games inspected | Affected games | Accepted orders | Beyond page one |
|---|---:|---:|---:|---:|
| Original strategy | 38 | 5 | 1,153 | 6 |
| Revised strategy | 39 | 4 | 1,100 | 4 |
| Investment experiment | 41 | 9 | 1,231 | 12 |
| Total | 118 | 18 | 3,484 | 22 |

The [snapshot](sample143.json) preceded shutdown. Two more games finished before all seven [superseded schedules](superseded144.json) stopped. Across these schedules, 201 completed and 37 interrupted games are excluded in full. Earlier scores stay in their historical comparisons.

## Failure tests

The [independent reader](../../research/04-testing/audit_inputs.py) checks the sequence and transaction even on a rejected command. In the first eight logs from each of three arms we took a [prefix ending at a complete record](paired148.json). The readers accepted the original 77,372 inputs. For each change below we copied the state just before that transaction and replayed the altered steps. The earlier reader received its supported format 2 throughout. The new reader required format 3. No timing check helped identify a deletion.

| Fault | Cases | Earlier rejections | Current rejections |
|---|---:|---:|---:|
| Missing, repeated or wrong purchase tab | 13,458 | 0 | 13,458 |
| Missing component list selection | 12 | 0 | 12 |
| Missing shared filter | 24 | 0 | 24 |
| Old format marker | 4,486 | 0 | 4,486 |
| Total | 17,980 | 0 | 17,980 |

A cancelled or unfinished attempt can leave unused steps. The 4,506 paid purchase tabs covered 4,486 final purchase attempts. The sample measures accounting and error detection. It says nothing about win rates. The [native checks](tabs-functional.json) cover save and reload, visibility, movement, reconnaissance and production independently of the league.

## New comparison

The [registered plan](tabs146-plan.json) gives the original strategy (`origin3`), revised strategy (`harbor3`) and [investment experiment](levy.patch) (`levy3`) identical input and command adapters. Each plays the seven stock opponents from both starts on both maps three times. The separate [primary duels](tabs-extra-plan.json) and [economic duels](tabs-rival-plan.json) swap starting positions and engine slots independently. Separate experiments examine [remote factories](field146-plan.json), [visible target selection](optics147-plan.json), [early oil assignments](refit165-plan.json), [survey routing](paths167-plan.json), [generator timing](starts173-plan.json), [early formations](ranks183-plan.json), [reinforcements](accord190-plan.json), a [fresh routing repeat](survey195-plan.json), [limited reinforcement orders](rescue197-plan.json) and a [new generator trial](repeat207-plan.json). No duel or exploratory game counts toward the league rating.

In a full Git checkout the first command verifies the recorded counts and source hashes, and recalculates the lower bound. The second rebuilds all fifteen archives in memory from the original packages, the current shared modules and thirteen isolated patches. It verifies each SHA-256 against its registered schedule. Use `--output` with a new directory to keep the files.

```sh
python3 validation/strength-2026-12-19/check_pages.py
python3 validation/strength-2026-12-19/rebuild_controls.py --pages
```

[layout]: https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/hci/objects_stats.cpp#L380-L388
[dialog]: https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/hci.h#L158-L164
[buttons]: https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/hci/objects_stats.h#L26-L28
[options]: https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/hci/research.cpp#L71-L96
[icons]: https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/research.h#L55-L62
[available]: ../../research/upstream/4.7.0/src/research.cpp#L706-L843
[shared]: https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/hci.cpp#L3102-L3109
