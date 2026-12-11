# Checking production across save and load

On December 10, 2026, the unmodified Windows ARM64 build of Warzone 2100 4.7.0 loaded a saved game and completed a factory order issued by the release version of TRAGEDY. The first save was at 60,602 ms. Factory ID 165089 and internal template ID 226160 remained unchanged in the second native save at 62,802 ms. Remaining work fell from 307 to 241 points while the stored start time stayed at 60,602 ms. The same factory delivered the droid at 70,902 ms. The AI sent no second production order to that factory in between. [Measurements and checksums](results-4.7.0.json)

Each save contained exactly one `trTick` timer for the AI. It retained ID 4 and its 100 ms interval and ran exactly 22 more times in 2,200 ms. The seven previously charged inputs remained in history. The continuation log confirms another 14 gestures. The checker joins the two logs along the actual resumed timeline and checks minimum spacing and rolling 1- and 60-second limits. [Checker](check_native.py)

The run uses a private byte-identical copy of the frozen archive with SHA-256 `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. A separate observer requests the first save only when a friendly AI factory is actually producing a vehicle. The next process loads that exact save. The observer records another save and the delivery without giving the AI any hints. Loading the initial setup save may skip map-provided ConstructionDroid templates, as the engine reported in this run. The test covers resuming production that the bot started afterward on Gamma with advanced bases. [Observer](referee.js)

Run from the repository root with the desired 4.7.0 executable.

```powershell
python -B tests/savegame/check_native.py --package dist/TRAGEDY.wz --engine 'C:/path/to/warzone2100.exe'
```

The script prints the isolated profile path under `research/04-testing/runs`. This directory contains the tested mod, full saves and input logs, plus `verification.json` on success. Recorded checksums identify the engine and mod package used in that run. Changes may shift the earliest production time.
