# In-game functional tests

These scenarios run on Gamma in Warzone 2100 **4.7.0**. Each test profile gets a local copy of the production sources. Slot 1 loads the unmodified TRAGEDY entry point. An extra timer logs only existing AI state. An independent script in slot 0 sets up the scenario and reads the actual engine state during play. It sends no messages to the AI and calls none of its functions. Slot 2 uses an empty AI script. The original archived runs took their script bytes directly from the v1 game package. The test adds instrumentation only in the temporary profile. [Test runner](check_native.py) · [Scenarios and independent measurements](referee.js) · [Planner observations](telemetry.js)

| Scenario | Behavior verified |
|---|---|
| [Traffic at the start](traffic.json) | Twelve friendly MG vehicles share one tile. A paid drag must include the complete group. The test checks the selection, camera travel and shared order in the player journal. The independent referee must see all twelve vehicles at least eight tiles away within 32 seconds. |
| [Repair and VTOL pad](service.json) | After a single hit reduces the vehicles to 30% and 40% health respectively, the AI spends inputs on repair and pad orders. The checker detects native RTR and REARM orders, movement and automatic recovery to at least 85% health at the facility. Both then receive new field orders and leave the area. The ground droid must remain recovered for at least three seconds. The VTOL starts with full ammunition so the test checks its deliberate approach to the pad and repair of the damaged aircraft. |
| [Timed group movement](coordination.json) | Three wheeled and three hover MG droids head to the same enemy factory. A completed friendly uplink provides normal vision within the camera view. Each group must spend an input to begin its approach within two game seconds **after its own** scheduled departure. The test briefly interrupts visibility. Both groups must then attack the same live object. Independent observations verify native attack orders for all six droids, actual shots from both groups and damage to the target factory. |
| [Visible change in opponent profile](air-profile.json) | After twelve game seconds, the checker places two enemy VTOLs and a pad in view. The AI reports the three classifications, its logged need for air defense rises from zero and only then does the air profile activate. This separates immediate need from the delayed profile switch. |
| [Brief ground pressure](ground-pressure.json) | Two opposing machine-gun vehicles briefly come into view and damage a friendly generator through ordinary engine fire. The checker verifies the shots, damage, ownership, and alarm. It compares early pressure recognition and the subsequent defense need against the exact v1 package. |
| [Economic recovery with one cyborg factory](recovery.json) | At T3, exactly one completed cyborg factory remains with the standard `Cyb-ComEng` template available. Both removed starting trucks must be absent in subsequent native samples. The test ties the input spent on production, the native creation event, the construction order and the completed structure to this engineer and the selected tile. |

In the coordination test, the planner supplies departure times. Actual movement and attack orders come from successful `TRGEST` entries and the order log for the same selection. Every 500 game milliseconds the independent checker records position, health, native order and the engine's last shot time. Scheduled departure, input expenditure, arrival within MG range and first shot are separate measurements. An earlier version let the closer group leave early through the scout fallback after camera contact was lost. The test flags this even if the new location order no longer carries an object ID.

The JSON files contain measurements from real matches and SHA-256 identifiers for the production source trees loaded. Coordination pairs list the distant group first. Acceptance requires timely approaches. The observed difference in first-shot times measures how closely the groups actually fire together. These scenarios isolate individual abilities. Tournament results are reported separately.

## Release package measurements

The four original scenarios passed with package checksum `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. Times are game seconds from the start of each match.

| Observation | Result |
|---|---|
| Ground droid / VTOL | Repair or pad order at 0.202 / 0.502 s. The checker measured at least 85% health at 5.102 / 14.102 s. The next field order followed at 9.402 / 14.402 s. |
| Distant / nearby group | Departures scheduled for 4.102 / 8.862 s and ordered at 4.902 / 9.302 s. First MG shots at 16.003 / 11.403 s, a difference of 4.600 s. |
| Air profile | The AI identified two VTOLs and their pad by 13.402 s. The next report at 15.102 s showed an air defense need of 1, up from 0 at the start. The air profile became active at 30.202 s. |
| Economic recovery | No constructors from 0.602 s onward, with 1,300 starting power. Engineer ordered at 14.502 s and completed at 24.202 s. At 24.602 s the engineer received the order for a vehicle factory at (10,16). The native build order appeared at 25.102 s. At 76.702 s the engine reported completion by the same engineer. |

## Brief ground pressure comparison

Each run lasts 35 game seconds. A friendly satellite uplink supplies genuine vision within the production camera limits. The referee releases two opposing machine-gun vehicles and orders an attack on the generator. The native engine resolves the shots and damage. After five game seconds the referee removes the two vehicles to end the encounter. Both builds report the pair and the corresponding friendly alarm by 13.602 s. The pair is visible for 3.800 s, and both builds initially report a defense need of 0.7. The recognition candidate records two high checks and activates the rush profile at 30.202 s. v1 stays inactive. At 31.002 s the defense need is 0.856 for the candidate and 0.599 for v1. [Native evidence and exact package checksums](ground-pressure.json)

## Input checks

Each field run passes its gesture journal to the [league input auditor](../../research/04-testing/audit_inputs.py). It reconstructs the one- and sixty-second windows from the timestamps, tracks fatigue after bursts and checks the spacing between successive gestures. The traffic case checks a single numbered transaction and all twelve recipients on the order receipt. The current [measured run](traffic.json) takes 14 inputs through the first order, including eight camera steps and a fresh Alt input immediately before the scout click. The order succeeds at 4.702 seconds. The referee sees all twelve vehicles eight tiles away by 21.602 seconds. The camera starts at the player's own start without radar. The checker verifies enough paid pans to cover the trip, then requires all twelve vehicles to clear the starting tile together within the scenario time limit.

## Run the tests

Run from the repository root with Python 3.9 or later and the full path to the Warzone 2100 executable. On Windows you can also use `py -3`.

```sh
python tests/field/check_native.py --engine /path/to/warzone2100 --package dist/TRAGEDY.wz --case service
python tests/field/check_native.py --engine /path/to/warzone2100 --package dist/TRAGEDY.wz --case coordination
python tests/field/check_native.py --engine /path/to/warzone2100 --package dist/TRAGEDY.wz --case traffic
python tests/field/check_native.py --engine /path/to/warzone2100 --package dist/TRAGEDY.wz --case air-profile
python tests/field/check_native.py --engine /path/to/warzone2100 --package dist/TRAGEDY.wz --case recovery
python tests/field/check_native.py --engine /path/to/warzone2100 --package /path/to/candidate.wz --control-package /path/to/v1.wz --case ground-pressure
```

Without `--package`, the test loads the current sources under `multiplay/skirmish/`. Each invocation creates a separate temporary offline profile. By default the runner prints verified measurements as JSON. Save them with `--output file.json`. Use `--work directory` to retain a fresh subdirectory with full engine, bot and checker logs for diagnostics. A failed test returns a nonzero exit code.
