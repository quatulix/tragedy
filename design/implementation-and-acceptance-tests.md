# Implementation sequence and acceptance tests for the first version

This design calls for a standalone JavaScript skirmish mod for Warzone 2100 4.7.0. It runs in the standard engine without network access or a model server during play. Development starts with information access and the input budget so that even the first working opening yields useful comparison data.

## Package layout and responsibilities

The planned `TRAGEDY.wz` archive will contain the following paths. Simulation, testing and logging tools stay in the development repository outside the mod.

```text
multiplay/skirmish/tragedy.json
multiplay/skirmish/tragedy.js
multiplay/skirmish/tragedy/observe.js
multiplay/skirmish/tragedy/world.js
multiplay/skirmish/tragedy/motor.js
multiplay/skirmish/tragedy/orders.js
multiplay/skirmish/tragedy/opponents.js
multiplay/skirmish/tragedy/economy.js
multiplay/skirmish/tragedy/tactics.js
multiplay/skirmish/tragedy/planner.js
multiplay/skirmish/tragedy/rules.js
```

The descriptor registers `AI.name = "TRAGEDY"` and `AI.js = "tragedy.js"`. The entry point loads files with `include`, exposes globally named timer callbacks and connects events to adapters. The `observe` module handles permitted reads. The `orders` module translates exactly one approved UI gesture into the necessary engine calls. The `motor` module owns selection, click timing and UI state. The `world` module holds valid observations and memories derived from them. The `planner` module owns the task list and binding resource commitments. The `opponents`, `economy` and `tactics` modules submit proposals. The `rules` module holds custom parameters and tables generated from multiplayer stats, each with a source revision. Tests load reference bots as separate opponents. [Package registration](../research/01-scripting/README.md) · [Game data sources](../research/upstream/README.md)

**State.** Serializable global state includes the schema version, times of upcoming evaluations, friendly tasks, reservations, known designs, fronts, visual memory, input history and an increasing task number. In `eventGameLoaded`, resolve friendly IDs by owner and type, discard current enemy handles, reconcile pending actions against friendly observations and reuse existing timers. Priorities use stable tie-breakers. Identical permitted inputs must produce identical results from the bot's decision functions. The planner uses neither wall time nor the simulation's shared random stream. [Script state and saved games](../research/01-scripting/README.md)

## First development cycle

| Step | Independently testable result | Check before proceeding |
|---|---|---|
| 1. Load the mod and adapt the test profile | Empty AI package, one callback and structured event log. The runner sets the requested difficulty per slot and verifies the reported level against the scenario. Keep the existing Hard scenario as a control. | Start two built-in bots on Medium, then TRAGEDY in an active slot on Gamma. Verify both script instances and the neutral observer in the log. |
| 2. Fair world state and input control | Friendly assets, permitted positions, verified sight areas and the input adapter. Capture raw queries and orders with test doubles. | Changing a hidden enemy while keeping observations identical leaves planner inputs and gestures unchanged. Rolling windows, group clicks and save/load pass dedicated tests. |
| 3. Playable baseline | Basic opening, legal default truck, first income, HQ, first custom design and a mobile combat team. Keep a reproducible fixed strategy with the same visibility and controls for development matches. | Play both sides with empty and advanced bases. Verify actual income, research and combat unit delivery. Demonstrate replanning when a site is blocked. |
| 4. Profiles, fronts and production responses | All nine profiles, evidence freshness, contrary evidence, switching hysteresis and a shared plan for multiple players. Production distinguishes available capabilities from future deliveries. | Give each profile a positive example, a similar negative and a contradictory case. A synthetic switch from ground pressure to air danger must change the next actions. Count each unit once in a 2v2 test. |
| 5. Complete combat control | Group assessment, timed waypoints, retreat, repair, reentry, sensor support and pad rotation. All actions use the same input controller. | Run controlled engagements with separate approach and exit routes under input pressure. The most expensive plan may lose out to a cheaper retreat that preserves more friendly assets. |
| 6. Engine acceptance and tuning | Finished `.wz`, participant and map manifest, runnable comparisons and decision logs. | Pass technical checks, multi-opponent tests, comparisons with the fixed baseline and a final test on a held-out map and opponent. |

**Start with step 1.** At the time of this design, the runner fixes Gamma, three slots and Hard, and its validator requires the Hard value 3. Both the configuration generator **and** result checker must accept Medium for fair play testing. The current default command establishes a technical baseline with four parallel built-in bot duels. Later scenarios need distinct IDs and matching expected game parameters. [Runner](../research/04-testing/run_matches.py) · [Verified launch command](../research/04-testing/README.md)

## Tests that expose game-changing errors

| Experiment | Setup and expected behavior | Measurement |
|---|---|---|
| Hidden switch | Two runs share map data and friendly observation history. Only one has an enemy VTOL factory in an unseen area. Perception, profiles, decisions and input times must agree until legitimate discovery. | Capture the first differing record and its source. Give the fully informed scenario observer a separate output channel with no path back to the AI. |
| Visibility evidence | Compare the proposed conservative mask with native visibility and rendering levels for a test player. Include vehicles appearing and fading, ECM, observer changes, structures in fog, uplink loss and save/load. | **Zero unauthorized enemy details or object orders.** Also count missed visible contacts as lost scouting coverage. Uncertain evidence permits only position-based actions. |
| Input budget under alarm | Combine construction, production, research and group orders over 60 s. Report several attacks on one tick and test with 299 and 300 slots occupied. Issue an order just before a load point. | Recompute every rolling 1 s and 60 s window, minimum spacing and fatigue independently from the gesture log. Every engine write belongs to exactly one valid gesture. |
| Profile change with consequences | Document visible ground pressure followed by clearly identified VTOLs. Use a radar blip alone in the control. | Separate times for observation, profile activation, first protection order and effective defense. A blip alone cannot trigger an identified air profile. |
| Tactical retreat | Compare equal-cost groups. One holds, the other evaluates withdrawal. In a second scene block the safe route or destroy the repair facility. | Track surviving and redeployed power, lost resources, return time and outcome. Withdrawal helps if the group becomes effective again and the time gained justifies giving up the objective. |
| Two fronts | Two nearby enemies share an approach. A third on another landmass has shown only ground vehicles. Then identify its first group able to cross water. | Scout the separate front first, then update ETA and allocate needs after the sighting. Total allocated capacity per friendly group and time interval must stay at or below 100%. |
| Failures and endgame | Threaten the last truck, interrupt generator construction, lose the HQ, destroy an assigned pad and load a game in progress. | No free construction, illegal designs or duplicate commitments. Release expired tasks with a reason. Apply official victory and defeat rules. |

The nine profile tests start with short sequences of legal observations, then use real game scenes. These sequences reproduce exactly the same decision even when a built-in opponent varies its opening. The native simulator then checks effects such as placement, range, visibility and rearming. A normal spectator recording must never feed the live bot. [Reference matches and replay limitations](../research/04-testing/README.md)

## Required result report contents

- **For each match**, record engine and bot versions and hashes, map and version, starting side, opponent packages, rules, each slot's difficulty, tech, bases, power, alliances, Scavengers, game time and technical status. Include the ID and setup of synthetic scenes.
- **For each significant decision**, record game time, permitted evidence and age, opponent and front, old and new profiles, capability gap, chosen action, best rejected option, deadline, assigned resources, expected gain, UI gesture and observed result. Combine identical decisions with unchanged reasons. Retain the full gesture list for the budget audit.
- **For each front**, record assets at risk, time from sighting to effective protection, completed and expired tasks, losses per deployment, front changes, power wasted on unnecessary counters and repaired units redeployed. Assign a distinct status to scenarios without contact.
- **For performance problems**, record the age of the oldest urgent task, nodes and queries per tick, replaced orders, time until legal execution and simulation throughput. Use measured built-in bot throughput as the baseline. Investigate repeated full-map scans, candidate counts and redundant replanning first. There is no fixed limit on the number of AI modules.

## Comparison plan for v1

1. **Calibrate on Gamma.** Play eight pairs with swapped starts against each of SemperFi, Cobra and NullBot on Medium. Run the fixed baseline first and then the adaptive candidate. Test the impression that the bot plays more intelligently against concrete failures, such as trucks lost despite a safe retreat or identified VTOLs with no production response. Change one parameter family per round.
2. **Test other maps and opponents.** Add a layout with long routes and one rich in oil. Use PeacemakerAI as an alternative and include FishBot in its T2 specialty. On true two-slot maps, first verify a separate spectator host and two active AI instances. FFA and 2v2 require more active slots and team-aware winner checks. Use a fixed multiplayer map with room for all players and the observer, such as MizaMaze. A second scenario tests an approach across water. [Opponents](../research/03-opponents/README.md) · [Maps and starting conditions](../research/02-game-mechanics/maps.md)
3. **Run the final evaluation.** Select an unseen map family and opponent pairing and set the trial count in advance. Use at least 20 pairs of swapped starts per matchup. After freezing the build, report mean and uncertainty by opponent and map type. The competitive goal is a higher average score than the fixed baseline under identical conditions. Award 1 for a win, 0.5 for a normal draw or a timeout scored as such in advance and 0 for a loss. Report the technical failure rate separately. An inconclusive difference leaves superiority unresolved. Score a stress series with a bonus for the **opponent** separately.
4. **Apply release criteria.** A T1 observer must legally recognize both an unclaimed oil site and a distinguishable enemy class in the game without satellites or aircraft. The first match without a starting base must produce income and combat units through the bot's own work. Each required capability needs at least one successful positive test and a meaningful negative case. Audit and tournament runs must have no input violations or information leaks. Uncaught script exceptions or unexplained winner misclassifications prevent reliable acceptance. Claims about strength require repeated matches. Claims about the value of a counterstrategy also require comparison with the same AI with that single decision disabled.
