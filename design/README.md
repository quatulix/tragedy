# TRAGEDY v1 – Designing an adaptive skirmish AI

**The first playable version** should be able to win under the original Warzone 2100 4.7.0 multiplayer rules while scouting its opponents, funding its own economy and spending time on every input. An early success would be a bot that spots an incoming attack on outlying oil, withdraws a vulnerable truck in time, puts the next factory to good use and later recaptures the resource. All four decisions must be explainable from what it knew at the time.

| If you are working on… | Start here |
|---|---|
| Information access, fog of war, legal actions, click equivalents and priorities | [Fair play and controls](fair-play-and-controls.md) |
| Opponent profiles, counterstrategies, strategy changes and multiple opponents | [Opponent models and strategy switching](opponent-models-and-strategy-switching.md) |
| Construction, oil, openings, research paths and vehicle designs | [Economy and research](economy-and-research.md) |
| Movement, groups, combat assessment, retreat, repair and timing | [Unit control](unit-control.md) |
| JavaScript package, initial tasks, test opponents and v1 acceptance | [Implementation and acceptance tests](implementation-and-acceptance-tests.md) |

The numerical decision parameters are starting points for experiments. Information limits, input constraints and the conditions for counting test results are binding. Game data is pinned to release commit `7d3d8e51a61ceee89e6bf672a41337e1a9cd7392`. [Sources and checksums](../research/upstream/README.md)

**Rules for TRAGEDY.** A radar blip supplies a location. An identified sighting can support an inference about an opponent's plan. All fronts, menus and units share a maximum of **300 click equivalents in any 60 game seconds**, at most **10 in one game second** and at least **100 ms between inputs**. Idle periods stay idle. Give TRAGEDY a **Medium** slot for the same starting conditions and income as a human. On Hard and Insane the engine changes starting assets or income. [Fair play rules](fair-play-and-controls.md)

**Nine profiles can overlap.** They cover early ground pressure, mobile oil raids, mass cyborgs, heavy vehicle groups, rapid oil expansion, fortified choke points, sensor-guided artillery, VTOL focus and hover flanking. “Unknown” is the normal starting state. An opponent may later expand to outlying oil while conducting air attacks. [Evidence, counters and switching rules](opponent-models-and-strategy-switching.md)

## One decision process for the entire AI

```mermaid
flowchart TD
    E["Engine events and friendly vision"] --> O["Check and combine observations"]
    O --> W["World model with location, time and known facts"]
    W --> G["Opponent profiles and threats by front"]
    W --> T["Local combat and route assessment"]
    G --> P["Shared economic and deployment plan"]
    T --> P
    P --> I["Proposed actions with targets, deadlines and reservations"]
    I --> M["Schedule controls and charge the click budget"]
    M --> A["Issue a permitted engine command"]
    A --> E
```

**Observation.** Events go to the visibility adapter first. It separates friendly state, identified sightings, anonymous contacts and memories. Only the filtered data reaches the planners. The AI can move a truck away after a hit even if no enemy model is clearly visible. Switching to anti-tank production requires additional evidence. A cheat flag alone cannot make this distinction. [API reference and event pitfalls](../research/01-scripting/README.md)

**Planning.** Each opponent has a separate model. Strategy expresses a need, such as “the western oil site needs air defense soon.” The central planner translates this into available units and medium- or long-term production goals. A factory, truck, lab, group or amount of power can be committed only once in the same period. Local combat assessment may break off a clearly unfavorable fight. It cannot book a factory twice or generate extra clicks.

**Execution.** Every action affecting play goes through `motor.submit(intent)`. The dispatcher owns a shared queue for construction, research, production and units. At execution it rechecks visibility, control of the actors, available reservations, remaining time and input costs. All timing uses game time, even with four headless games running in parallel. [Local test setup](../research/04-testing/README.md)

## Data contracts

These records define the interfaces between planned JavaScript modules. Saved state consists of simple numbers, strings, arrays and objects. Temporary engine objects last at most through the current callback.

| Record | Minimum contents | Responsibility |
|---|---|---|
| Observation | Game time in ms, source, permitted visibility level, tile or region and, where identifiable, owner and type. Identifiable objects get an internal contact key. | Only the visibility adapter establishes new facts about opponents. A position that loses confirmation becomes a memory. |
| Front need | Front, capability, priority from 0 to 1, latest useful deployment time, planning horizon, threat and evidence IDs. | The opponent model reports demand. Only the central plan commits units. |
| Proposal | Purpose, actors and resources needed, earliest and latest times, expected gain, risks and available alternative. | Economy and unit control compete for the same scarce resources. |
| Task | Stable ID, target region or permitted contact, assigned friendly IDs, expected result, reserved power, validity and cancellation reason. | The planner manages the lifecycle and matches confirmations to tasks. |
| Input intent | Task, exact selection or UI group, action, target, earliest time, deadline, urgency and a final check before issue. | The input adapter determines cost from the virtual selection and menus. Callers cannot discount their own costs. |

A task moves through **proposed → reserved → input in progress → sent to engine → confirmed**. Cancellation, expiry or loss of an actor releases the reservation. Spent inputs still count. If an event fails to arrive, first check friendly assets and the construction site. Only a confirmed failure or expiry permits a retry under a new ID.

## When two sound decisions need the same unit

1. **Check feasibility first.** Estimate remaining UI steps, builder, factory and lab availability and travel time for each candidate. Attacking an object requires valid targeting permission. If even the best case misses the deadline, keep the option for later at most. Consider the next best immediate response to the current need.
2. **Survival comes before expansion.** A reachable retreat for the last truck or an attempt to save the last productive factory can displace an unexecuted expansion. Give it the next legal input if it can still save something. Unconfirmed danger permits scouting and inexpensive precautions. Suspicion alone cannot override the whole economy.
3. **Rank regular tasks.** Start with the priority of the unmet front need or economic bottleneck. In v1, restoring the only source of production or income gets 0.9, a missing part of the opening gets 0.7, using spare capacity gets 0.5 and expansion without a bottleneck gets 0.25. Profiles use the same scale. Break ties by least slack, calculated as deadline minus earliest expected effect. Then prefer lower extra power cost, the older request and finally the stable ID. After 20 s of waiting, ordinary tasks gain 0.05 priority for each further 20 s up to 0.85 while their purpose and target remain valid.
4. **Commit incrementally.** Update remaining needs and availability after each commitment. An escort's weapons also count toward the region it actually covers. A second opponent type there cannot claim the same group again. Only resources left after core needs and commitments form the flexible reserve for distribution across fronts.
5. **Handle blocked choices.** If holding is the only feasible option, keep the current useful task. Log the bottleneck and schedule reassessment for the next relevant sighting, unlock, payment or completion. Repeated proposals of the same kind replace their older copies.

## Decision cadence

| Trigger | Work during play |
|---|---|
| Start or load | Inventory friendly units and completed structures, read unlocks and reconcile tasks. Preserve input window timestamps and target history after loading. |
| Each 100 ms tick | Combine urgent permitted events, check due selections and commands and perform at most one virtual input step. Event handlers never issue commands directly. |
| New confirmed contact, friendly damage or completed task | Flag only the affected front, group or resource for review. Respond to immediate threats before the next regular strategy update when needed. |
| Every game second | Reconcile free actors, power commitments and short-term tasks. Check progress for busy or stuck units. Stagger spatial queries and group evaluations. |
| Every ten game seconds | Reassess opponent profiles, front weights, research and production mix together. An observed change can trigger an earlier pass. Use interim results until the new assessment is complete. |

Before issuing a new movement, evaluate the intent. Reassess ongoing movement when relevant conditions change. Many units can share calculations such as group arrival time. Internal reasoning consumes computation. Selection, target changes and orders consume the human-like input budget. The scheduler never batches missed clicks after a slow frame.

## How TRAGEDY closes out a game

After allocating necessary protection, the central planner actively assigns free combat groups. Every ten game seconds it compares continuing the current task, securing extra oil, revisiting a stale contact and advancing on an **observed** economic or military target. Scouting and initiative can continue before a profile is confirmed.

For each advance, estimate four quantities in power equivalents over 60 game seconds. These are likely losses of observed enemy assets, plausible income disruption, expected friendly losses and income forgone by moving the group away. Represent uncertain income as a range. Rank actions by the lower bound of net gain per committed group-second. Weaker visibility favors cheaper scouting. Movement also requires a favorable local assessment, a reachable route, available input time and a point for breaking off. The front can revoke a previously favorable advance up to the next legal gesture.

**Example.** A conservative estimate for a visible outpost gives 90 power in destructible structures and 30 in lost income. The friendly group risks 35 power and its absence costs an estimated 15. Over 20 s this yields `(90 + 30 − 35 − 15) / 20 = 3.5` power per group-second. A visible factory with 140 expected impact, 110 at risk and 20 in costs at home yields only 0.4 over 25 s. Choose the outpost while the tactical assessment holds. In FFA, if its owner is fighting a third player and the move would expose TRAGEDY's flank to that player, the cost at home rises.

When worthwhile confirmed targets run out, send scouts to reachable regions that have gone unobserved for a while, ranked by information gain. This prevents an army from waiting at an empty remembered location. Visible factories and trucks help estimate an opponent's ability to rebuild. The engine determines the end of the game under its team rules. [Official end conditions](../research/upstream/4.7.0/data/mp/multiplay/script/rules/endconditions.js)

## A complete decision example

On Gamma, TRAGEDY has a truck at an outlying resource, a small MG group nearby and an idle factory. The truck takes damage. This alone warrants reviewing its exposed construction task. The attacker's position and technology remain unknown. If the truck can reach friendly cover across known tiles, queue a retreat with a tight deadline. The pending menu step for the next factory order can wait.

A friendly observer then identifies several tracked vehicles. The relevant opponent model receives new evidence. The planner checks available mobile anti-tank units, the next legal interim design and time remaining until the Lancer. Unfinished research contributes no current defensive firepower. A second opponent with occasional distant radar contacts warrants more scouting. It cannot also claim the group committed against the first opponent.

TRAGEDY plans to rebuild only after the enemy moves away, the site has been scouted again and a fresh assessment supports the route. The log must distinguish the initial damage report, later identification, executed retreat and renewed build order by time. This also serves as an end-to-end test of all four user requirements.
