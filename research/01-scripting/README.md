# Connecting a skirmish AI to Warzone 2100

This working reference covers the multiplayer rules in **4.7.0**, checked against the release source on December 10, 2026. The game API drives the AI through events. Its objects capture state at query time. Many commands enter the engine queue first. TRAGEDY can record its intent when issuing an order and verify the outcome at the next relevant event. [Local API overview](../upstream/4.7.0/doc/Scripting.md) · [Release commit](https://github.com/Warzone2100/warzone2100/commit/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392)

## How the AI appears in the game

One possible layout for the future `TRAGEDY.wz` mod follows. Virtual paths start at the archive root.

```text
multiplay/skirmish/tragedy.json
multiplay/skirmish/tragedy.js
multiplay/skirmish/tragedy/economy.js
```

To register the AI, the JSON file needs only a block with its display name, script filename and description.

```json
{
  "AI": {
    "name": "TRAGEDY",
    "js": "tragedy.js",
    "tip": "Skirmish AI for Warzone 2100"
  }
}
```

The loader scans `multiplay/skirmish/` for JSON files and reads the `AI` block. Keep auxiliary data in a subdirectory. The main entry point can call `include("/multiplay/skirmish/tragedy/economy.js")`. On Windows, choose **Options → Open Configuration Directory** in the game. With tagged release 4.7.0, place the package in `mods/4.7.0/autoload/` for local testing. In a clean profile, check that the name appears in the AI picker and the script context loads at startup. [Loader and JSON fields](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/multiint.cpp#L922-L960) · [SemperFi entry point](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi.js) · [Version directory](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/version.cpp#L139-L155) · [Multiplayer autoload](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/init.cpp#L694-L715) · [Configuration directory](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/doc/ConfigDir.md)

## When the planner can run

| Event | API behavior | Implication for TRAGEDY |
|---|---|---|
| `eventGameInit()` | Initialization is still underway. | Set up script state. |
| `eventStartLevel()` | The map is ready. API documentation recommends deferring the first research order to a later frame. | Inventory existing structures and units, assign roles and schedule the first lab decision with `queue("planResearch")`. |
| `eventDroidBuilt`, `eventStructureBuilt` | A unit or structure is complete. Script-created objects may lack a factory or builder argument. | Mark the order complete and assign the new unit. Release the reserved site for a completed friendly structure. |
| `eventObjectTransfer(object, from)` | Giving and receiving trigger separate events. `object.player` is the new owner. | Assign incoming units and remove outgoing units from active orders. |
| `eventResearched(research, structure, player)` | An ally's research may leave `structure` empty. | Recompute availability. Check the lab before assigning it again. |
| `eventAttacked(victim, attacker)` | The engine throttles repeated hits and checks the victim's owner here. | Raise a defense alert. Track losses and damage rate in a separate time series. |
| `eventDroidIdle(droid)` | A unit needs orders. | Check its unfinished task. Also use a timeout to detect blocked construction or movement. |

[Local event reference](../upstream/4.7.0/doc/js-events.md) · [Processing attack events](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/qtscript.cpp#L1353-L1376) · [Starting with existing units and multiple timers](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi_includes/events.js#L122-L154)

A long callback stalls the game. Check local threats immediately and spread larger tasks such as planning the next expansion across frames. `queue("name")` schedules a single later call and `setTimer("name", ms)` repeats it. The name must resolve to a global function. A timer bound to a game object stops when the object dies. Use `profile("name", ...)` to measure a function's cost in the performance monitor. [Local function reference](../upstream/4.7.0/doc/js-functions.md) · [QuickJS timer resolution](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/quickjs_backend.cpp#L2532-L2565)

## What the bot can learn about opponents

Ownership filters, visibility filters and player context have different meanings. `me` identifies the AI player. `selectedPlayer` identifies the player controlled by the executing client. The following queries and limits suit decisions that depend on scouting.

| Question | Access in 4.7.0 | Interpretation |
|---|---|---|
| Which enemies does the engine report near a building site? | `enumRange(x, y, radius, ENEMIES, true)` | Local search using the AI's visibility filter. Both `enumArea` and `enumRange` default `seen` to `true`. |
| Which vehicles does it report for a particular player? | `enumDroid(enemy, DROID_ANY, me)` | The first argument selects the owner and the third selects the observer. Omitting the third skips the visibility check. The same applies to `enumStruct(enemy, FACTORY, me)`. |
| Where has oil been discovered? | `enumFeature(me, "OilResource")` | Returns oil features known to the player. Track developed sites separately through derricks. `derrickPositions` gives starting map coordinates and provides additional prior knowledge. |
| What does radar report? | `enumBlips(me)` | Returns positions for certain radar contacts. A contact alone cannot identify a weapon. |
| Is an old target still there? | Last sighting with location and game time | Check visibility again before issuing an object order. Until then, plan from the last position with decreasing confidence. `getObject(type, player, id)` has no visibility argument. |

Several engine queries check whether visibility is **greater than zero**. Partially visible contacts can pass. To compare the bot's map knowledge with a human's, test what details reach the planner for a radar-only contact. Examine events too. All script instances receive `eventDestroyed` and `eventPickup`. The engine passes the attacker in `eventAttacked` without an additional visibility check. A scouting-based AI should learn about a distant destruction only through a permitted observation. `eventObjectSeen` requires appropriate object labels and activation. It cannot provide a full sighting history by itself. [Visibility filters and radar positions](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1026-L1176) · [Radius query](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1259-L1291) · [Destruction, pickup and sighting](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/qtscript.cpp#L1416-L1479) · [Local reference for global map information](../upstream/4.7.0/doc/js-globals.md)

## From decision to game command

| Decision | Relevant interfaces | How to verify success |
|---|---|---|
| Place a structure | `isStructureAvailable` checks unlocks and limits. `pickStructLocation` finds a site. `structureCanFit` checks a specific site. `orderDroidBuild(truck, DORDER_BUILD, stat, x, y)` issues the order. | `true` can mean a queued or duplicate command. Check for construction at the site and later for `eventStructureBuilt`. |
| Send a suitable truck | `droidCanReach` and `propulsionCanReach` check basic accessibility. `MapTiles[y][x]` contains terrain and continent data by propulsion type. | Player structures can block a normally passable route. If progress stops, look for a different route, truck or expansion. |
| Produce a vehicle | Check for an idle, completed factory. `buildDroid` accepts ordered component lists and checks body size against factory capacity, among other constraints. Specify a compatible combination for cyborgs. | Check the return value and count delivery in `eventDroidBuilt`. `getDroidProduction` returns a virtual preview. |
| Prioritize research | `enumResearch()` lists currently available topics. `findResearch(id)` traverses prerequisites. A topic already started or queued also gives an empty result. Check `getResearch(id).done` for completion. `pursueResearch(lab, id)` can start an available prerequisite. | Track one accepted order per lab. Deduplicate `findResearch` results by ID when estimating total cost because branches may share prerequisites. |
| Allocate resources | `playerPower(me)` and `queuedPower(me)` report current and requested power. SemperFi uses their difference. | Include extra orders already planned in this callback. Check in play whether new production delays urgent defenses or a generator. |
| Move or support a group | `orderDroidLoc(unit, DORDER_SCOUT, x, y)` engages contacts along the way. `orderDroidObj(unit, DORDER_ATTACK, target)` targets a specific object. `DORDER_FIRESUPPORT` assigns suitable units to a sensor. | Record arrival, combat contact and loss separately. For VTOLs, use `armed`, `DORDER_REARM` and pad status to decide on another sortie. |

[Local function signatures](../upstream/4.7.0/doc/js-functions.md) · [Local object fields and orders](../upstream/4.7.0/doc/js-objects.md) · [Build order](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L366-L394) · [Research and prerequisites](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1302-L1440) · [Factory checks](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1881-L1915) · [SemperFi power reserve](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi_includes/miscFunctions.js#L26-L30)

## Reproducibility and saved games

**Multiplayer randomness.** A normal skirmish AI runs on the responsible client. `syncRandom()` consumes a random number from the shared simulation. Calling it only on the AI client can desynchronize play. For reproducible decisions use fixed priorities with a unique tie-breaker, such as cost, distance and finally object ID. If TRAGEDY selects among openings randomly, log and save a private generator's seed and state. Other bots' random decisions remain a separate source of variation. SemperFi uses `Math.random()`, for example. [Responsible client](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/multiint.cpp#L573-L606) · [Meaning of syncRandom](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L290-L299) · [Randomness in SemperFi](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi_includes/miscFunctions.js#L20-L24)

**State after loading.** Store long-term plans in simple global `var` values and arrays, including object ID, owner, type, target coordinates and time of last order. Engine objects are snapshots. Resolve friendly objects again by ID and handle deaths and ownership changes. QuickJS serializes global object properties. The engine also saves groups and timers. Rebuild derived caches as needed in `eventGameLoaded`. Recreating every timer would change the decision rate. [Local guide to script state and pitfalls](../upstream/4.7.0/doc/Scripting.md) · [Saving the global object](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/quickjs_backend.cpp#L2839-L2882) · [Groups and timers](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/qtscript.cpp#L698-L741)

## Small experiments before the first tournament

1. **Duplicate order.** Have two trucks try to claim the same free oil site at once. The decision log should show exactly one initial order for it. An explicitly assigned helper can follow.
2. **Hidden enemy.** Move and destroy an enemy out of sight. Its current position and loss should remain unknown until a permitted observation. Test a radar-only contact separately.
3. **Blocked pass.** Build a wall between a truck and its site after the order. Check when TRAGEDY notices the stall and whether it releases the reservation.
4. **Save during production.** Save immediately after a factory accepts an order. After loading, compare completions, active timers and reservations with an uninterrupted control run.
5. **Shared research.** Give two allied AIs the same goal. Log lab use, events and research completion with and without shared research.

For diagnostics, **Contexts** and **Selected** in the debug menu show script state and the selected game object. `debug()` writes to the console and `dump()` to a debug file. Log game time, player, object ID, order, return value and observed completion to distinguish a failed command from a truck getting stuck en route. These experiments are proposals for later implementation. [Debugging guide](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/doc/Debugging.md)
