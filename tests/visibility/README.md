# Visibility checks in the original game

Six scenes ran on Gamma on December 10, 2026, with the unmodified Windows ARM64 engine for Warzone 2100 4.7.0. A separate profile produced four native saves per scene. The checker took the perception adapter unchanged from the frozen archive with SHA-256 `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. The results include the adapter checksum. [Measurements and checksums](results-4.7.0.json)

| Scene | Native target visibility at 2.502 / 4.702 / 6.902 / 9.102 game seconds | Actual AI output |
|---|---|---|
| Friendly T1 truck, enemy truck on adjacent tile | 255 / 255 / 180 / 70 | Identified contact at the first two samples, none after removal of the observer. |
| Friendly anti-air VTOL, enemy truck | 255 / 255 / 180 / 70 | Same sequence with a friendly aircraft as the only nearby observer. |
| Distant friendly satellite uplink, enemy truck in camera view | 255 / 255 / 185 / 75 | Identified with the uplink active. The target handle expires after its removal. |
| Friendly radar detector, active enemy sensor, distant friendly HQ | 122 / 122 / 47 / 0 | A coarse radar cell appeared while visibility was positive and disappeared at the last sample. The target was never identified. |
| Standard friendly sensor, enemy ECM jammer beyond close visual range, distant friendly HQ | 127 / 127 / 52 / 0 | Radar cell at the first three samples. No identification. |

**Remembering an enemy derrick.** The friendly truck identified it at 1,402 ms. At 2,502 ms the save confirmed structure visibility of 255. By 4,702 ms the truck was gone. The saved structure retained 255 but the bot no longer had a current target. At 6,902 ms the derrick had been dismantled and the exposed oil was invisible to the AI in the engine (value 0). Memory still blocked the site. Only after a friendly truck returned did the AI confirm free oil at 8,502 ms. In the fourth save at 9,102 ms its visibility was 255. The audit confirms the block on all 71 consecutive 100 ms ticks before release. [Measurements and timestamps](results-4.7.0.json)

The test AI loads the production `observe.js`. An independent rule script places the actors, removes each observer after 5.2 seconds and requests saves. The checker compares every contact ID reported in each sample frame against the saved value for player 1. A distant enemy serves as a negative control in the first five scenes. The test also checks the known oil position in the three full-visibility scenes and the anonymous radar contact in the two signal scenes. The sixth compares actual structures and features with the AI's site block. The released mod excludes the test AI and rule script. [Probe](probe.js) · [Rule script](referee.js) · [Checker](check_native.py)

**Limits of the evidence.** In saved object data, `visible/1` is the first AI slot's native visibility value after updates including fades. A missing entry means zero. The normal player view uses this value for rendering. `seenThisTick[1]` is the visibility calculated during a single logic step before that update. The file provides no independent measurement of it. The 24 samples establish the listed cases without exhaustively covering terrain, viewing angles or intervening frames. [Saving visibility](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/game.cpp#L5558-L5572) · [Calculation and updates](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/visibility.cpp#L758-L789) · [Visibility in the player view](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/baseobject.cpp#L134-L145)

Run in PowerShell from the repository root using the desired 4.7.0 executable.

```powershell
foreach ($scene in 'ground','vtol','satellite','blip','ecm','derrick') {
    python -B tests/visibility/check_native.py --engine 'C:/path/to/warzone2100.exe' --case $scene --package dist/TRAGEDY.wz
    if ($LASTEXITCODE -ne 0) { throw "Visibility check failed for $scene" }
}
```

Each invocation creates a directory under `research/04-testing/runs`. It contains complete saves, the test package, logs and, on success, `verification.json`.
