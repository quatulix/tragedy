# Radar scouting in the original engine

Two local Gamma matches use the same stationary enemy sensor droid on tile (22, 18). Slot 1 has a distant HQ for the minimap and a radar detector. Once the anonymous 4×4 radar cell has been known for over five game seconds, a healthy mobile scout and a separate healthy defender are available at home. At mission assignment the engine still reports the emitter as partially visible in both scenes. The AI's virtual camera has yet to issue a visual contact ticket for it. [Verified results and checksums](results-4.7.0.json)

| Scene | Inputs and observed outcome |
|---|---|
| Airborne scout | The AI assigns the VTOL at 8.602 s and spends an input on movement at 8.902 s. The independent observer measures movement under a native MOVE order. Stop and camera inputs follow at 13.302 s and 13.602 s. At 14.502 s that scout supplies the first ticket for the correct object. At 15.102 s the AI ends its mission with `optical-contact`. |
| Stuck ground scout | The same radar point leads to an accepted move order for a healthy sensor vehicle at 8.802 s. The vehicle stays on its starting tile until cancellation. The original emitter remains in place and the native radar contact persists throughout. At 18.602 s the AI ends the mission with `blocked`. No visual ticket was issued. |

The exact times come from the archived run. Repeating both scenes in fresh profiles produced a byte-identical compact report. The test checks event order, visibility, actual movement, observer attribution and minimum camera observation time. The reason for the stall remains open. This test checks how the bot responds to an accepted order without observable movement.

## Run the test

From the repository root, use Python and a local Warzone 2100 4.7.0 installation. Replace the example path with your executable. The two short instances run in sequence.

```powershell
python tests/recon_field/check_native.py --engine 'C:/path/to/warzone2100.exe' --package dist/TRAGEDY.wz
```

By default the profiles are discarded after verification. Use `--work tests/recon_field/runs` to keep the private raw profiles and `--output FILE` to write the compact JSON report after a successful check. [Runner and analysis](check_native.py)

## Evidence

- Slot 0 only sets up the scene, reads actual state and ends the test. For a live stationary sensor droid, `enumBlips(1)` returns a position exactly when visibility is positive and below 255. At the same time, `enumDroid(2, DROID_ANY, 1)` confirms positive visibility. If the same sensor still exists and visibility stays positive when the native blip disappears, visibility is full. The recording compares this observation with the ticket at visual identification. Radar display is checked through its native inputs. [Reference observer](referee.js) · [4.7.0 implementation of enumBlips and enumDroid](../../research/upstream/4.7.0/src/wzapi.cpp)
- Slot 1 loads the released production files byte for byte from the specified archive. An extra test file logs only existing views from the AI context. The visibility audit hook records the authorization time and friendly observer. The analysis joins these with the reference data only after the process ends. [Test entry point](telemetry.js) · [Visibility audit](../sight_log.js)
- The comparison records the scout ID, the distinct ID of the home reserve, actual positions and health. All gestures charged to the mission must belong to the scout. The regular input audit checks the entire AI run in both scenes. [Gesture audit](../../research/04-testing/audit_inputs.py)
