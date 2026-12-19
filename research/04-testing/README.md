# Measuring playing strength

Start by testing a new TRAGEDY build against a known bot in a local duel. This directory contains a runnable setup, the observer script and measurements from two actual Warzone 2100 **4.7.0** matches. Both configurations use the original multiplayer rules, tech level 1, no starting bases, medium power, fixed opposing teams and no Scavengers.

## League comparisons on another engine build

Use the [league runner](../../tools/run_elo.py) with `--no-history` for experiments or when the game's executable differs from the one used for the standard Elo history. This option keeps the same result validation, ratings and chart. It skips the history entry for that invocation. Include it again with `--resume` or `--score`.

```sh
python tools/run_elo.py --no-history --package before.wz --output reference.json
python tools/run_elo.py --no-history --reuse-stock reference.json --package after.wz --output candidate.json
```

The first command plays 112 games. The second keeps the 84 stock pairings and plays the 28 TRAGEDY games again. The engine, observer, maps, opponent scripts, difficulty and time limit must match. Retain the package hashes, and report repeated rounds separately from screening games.

## Automated match series

To run TRAGEDY, pass `--bot-a tragedy.js --mod dist/TRAGEDY.wz --difficulty Medium`. The runner checks each slot's difficulty and audits TRAGEDY's input history. Use `--scenario` for another local scenario, `--bases` and `--tech` to change starting conditions, and `--map-file` to copy another map package into the isolated profile. [Scenarios](../../tests/scenarios/) · [Independent input window checks](audit_inputs.py)

With three or more slots, a neutral observer occupies slot 0. The new two-slot scenarios explicitly use a different setup. The same bot entry point runs as a local script in the normal human slot 0. The engine output must show exactly that script instance and an active bot in the other slot. When the local host is eliminated, the engine can write the final report before updating the opponent's last entry. `host_eliminated` records the host's explicit loss and preserves the opponent's native `contender` status. A higher score alone never implies a win.

The [runner](run_matches.py) requires Python 3.9 or later and Warzone 2100 **4.7.0**. It checks `--engine` first, then `WZ2100_BIN`, then looks for `warzone2100` on `PATH`. For a portable installation, set the path for the current PowerShell session with `$env:WZ2100_BIN = 'C:/path/to/warzone2100.exe'`.

Start the series from the repository root. Each match has its own process and game profile. Odd-numbered games use the original positions and even-numbered games swap them. [Scenario](gamma-stock.json)

```powershell
python research/04-testing/run_matches.py --games 4 --jobs 4
```

For a custom opponent, pass the descriptor's `AI.js` value to `--bot-a` or `--bot-b`. Use `--mod` to copy its `.wz` or `.zip` package into each isolated profile. Substitute TRAGEDY's package and script name to test a later build. This example uses the archived PeacemakerAI.

```powershell
python research/04-testing/run_matches.py --games 2 --jobs 2 --bot-a PeacemakerAI.js --mod research/03-opponents/packages/peacemaker-v0.14/PeacemakerAI.wz
```

Each series prints the path to a new directory under `research/04-testing/runs/`. Its `summary.json` contains engine and package hashes, individual results, game time, elapsed wall time and overall throughput. Directories such as `game-001/` retain the scenario, logs, replay and individual result. Git ignores these raw profiles. Use `--output` to choose another destination.

The runner compares game settings, bot slots, starting positions and loaded script instances against the request. It checks the headless backend, native final report and known JavaScript errors. Results include both bots' build counts. The game ends after at most 30 simulated minutes, recorded as `game_timeout` when reached. An engine crash, validation failure or wall-time limit of 180 seconds per process by default produces an error and series exit code 1. Set the wall-time limit with `--wall-timeout`.

### Compare two TRAGEDY builds

Save the previous and candidate archives under separate paths. Both archives should use the normal `tragedy.js` entry point. The [build comparison tool](../../tools/compare_builds.py) freezes their bytes in an isolated run directory and uses the same scenario, Medium difficulty and starting positions for both builds. With four pairs, each build plays eight games per selected opponent. The run interleaves builds and changes their launch order in the return game.

```powershell
python tools/compare_builds.py --baseline path/to/previous.wz --candidate path/to/candidate.wz --phase calibration --pairs 4 --jobs 4
```

Calibration covers `gamma-semperfi`, `gamma-cobra` and `gamma-nullbot`. Add `--case` to select an opponent and repeat the flag to select more than one. The `heldout` phase runs `monocot-nexus`. The `--engine`, `--output` and `--wall-timeout` options work as in the match runner.

Run `--phase direct` to put both adaptive builds in the same game, on `gamma-direct` and `monocot-direct`. Each pair now comprises two games. The tool gives the archived baseline a separate script name for these games and keeps its strategy and modules intact. The scorer records both perspectives and audits each bot's input journal separately.

The run's `summary.json` records package and engine hashes, scenario settings, each game's score and starting positions, observed strategy changes, and independent input audit counts. Wins earn one point, losses earn zero, and draws and still-contending timeouts earn half a point. Technical failures are reported separately. Native spectator snapshots give median oil rigs, field droids, cumulative droid production and unspent power for both players at minutes 1, 2, 4, 6 and 8. Each checkpoint records its sample size because games can end before a snapshot. Equal starts control for map position across builds. The engine can still vary its random choices from one game to the next.

For oil-control comparisons, the test-only spectator also records completed derricks every 30 game seconds and constructor destruction events before minute eight. The per-match `territory` record includes the mean completed derrick count over minutes three through eight, the corresponding derrick-minutes, and constructor losses from game start. Each sample represents the interval until the next sample. After an early defeat, zero derricks are attributed to the loser for the remaining window. An early winner's mean uses the observed part of the window. A missing required sample leaves the oil metric blank. `territory_medians` reports each metric's median and sample size. The native `oilRigs` checkpoint still includes foundations. Completed derrick counts measure held structures independently of generator links and power output. The observer only writes to its separate test journal, and both AI packages remain byte-for-byte identical between the tournament and the test. [Observer](observer.js) · [Native checkpoint implementation](../upstream/4.7.0/src/gamehistorylogger.cpp)

Run `python tools/analyze_early_oil.py <comparison-directory> --output <evidence.json>` from the repository root to combine known oil and accepted orders with the spectator's foundation samples and completion and destruction events. The analyzer cross-checks these events against the 30-second completed counts. A foundation is sampled every 10 seconds, so the first observation can lag the actual arrival and may miss a short-lived foundation. Old journals without per-derrick events still yield checkpoint counts and bounds on completions and losses. [Analyzer](../../tools/analyze_early_oil.py) · [Worked comparison](../../validation/early-oil-2026-12-11.md)

**How acceleration works.** In live autogames, 4.7.0 sets a nominal speed factor of 500. The engine still processes ten logic steps per game second and schedules script timers in game time. Actual speed depends on match events, system load and concurrency. The same inputs can yield different winners. Under some team settings, NullBot even uses the current time to select its personality. [Autogame release source](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/levels.cpp#L1322-L1335) · [Logic clock](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/lib/gamelib/gtime.h#L33-L38) · [NullBot initialization](../upstream/4.7.0/data/mp/multiplay/skirmish/nb_includes/_events.js)

### Measured throughput on the test machine

On December 10, 2026, three consecutive series each ran four complete Gamma duels between Cobra and NullBot on Hard. All twelve final reports showed both expected script instances and droids built by each side. Process timings confirm that one, two or four games actually ran concurrently. Wall time includes startup, simulation, result checks and process shutdown.

| Concurrent games | Combined game time for four duels | Series wall time | Game seconds per real second |
|---:|---:|---:|---:|
| 1 | 50 min 12 s | 37.89 s | 79.5 |
| 2 | 53 min 39 s | 22.29 s | 144.4 |
| 4 | 44 min 18 s | 10.81 s | 245.9 |

Match lengths vary, so compare total simulated seconds divided by elapsed wall time. In this sample, four processes delivered about 3.1 times as much game time per minute as one process. The default is four concurrent duels. Use `--jobs 1` or `--jobs 2` to reduce load. These measurements apply to this map, these opponents and the test machine under these conditions.

## Run a local duel

Each of the three starts on **Gamma** has a role. The local host takes position 0 and [observer.js](observer.js) makes it a spectator at game start. Cobra and NullBot occupy the two scored slots. The game assigns each a regular AI instance on Hard. The extra script runs only in the test setup and leaves both bot scripts unchanged. [Configuration](gamma-stock.json) · [Loading game rules and AI scripts](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/multiint.cpp) · [Switching to spectator mode](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/multiplay.cpp)

**Windows with PowerShell.** Run from the repository root. For a portable installation, replace the first line with an assignment of the full path to `bin\warzone2100.exe`.

```powershell
$wz = (Get-Command warzone2100.exe -ErrorAction Stop).Source
$run = Join-Path ([System.IO.Path]::GetTempPath()) ("tragedy-wz-" + [guid]::NewGuid().ToString("N"))
$tests = New-Item -ItemType Directory -Path (Join-Path $run 'tests')
Copy-Item -LiteralPath 'research/04-testing/gamma-stock.json','research/04-testing/observer.js' -Destination $tests.FullName
$options = @(
    ('--configdir="{0}"' -f $run)
    '--skirmish=gamma-stock.json'
    '--headless'
    '--autogame'
    '--nosound'
    '--gametimelimit=30'
    '--gamelog-output=log'
    '--gamelog-outputkey=playerindex'
    '--gamelog-frameinterval=30'
)
$game = Start-Process -FilePath $wz -ArgumentList $options -WindowStyle Hidden -PassThru -Wait
$run
$game.ExitCode
```

**Linux.** The same game options and files work across platforms. The command above was tested on Windows ARM64.

```sh
profile=$(mktemp -d)
mkdir "$profile/tests"
cp research/04-testing/gamma-stock.json research/04-testing/observer.js "$profile/tests/"
warzone2100 --configdir="$profile" --skirmish=gamma-stock.json --autogame --headless \
  --nosound --gametimelimit=30 --gamelog-output=log --gamelog-outputkey=playerindex \
  --gamelog-frameinterval=30
```

For TRAGEDY, change one bot entry under `player_1` or `player_2` to its installed AI script. Match the exact case of `AI.js` in the descriptor, for example `Cobra.js`. Keep all other parameters fixed. Swap only the two `position` values for the return game. The `--gametimelimit` option counts game minutes. In 4.7.0 any positive value below 30 becomes 30 minutes, while 0 means unlimited. Use a separate wall-clock watchdog and record any run it stops as a technical failure. [Options](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/clparse.cpp) · [Minimum value](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/warzoneconfig.h) · [How the minimum applies](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/warzoneconfig.cpp)

## Recorded results

| Gamma pair | Cobra / NullBot positions | Winner | Game time | Droids built by Cobra / NullBot | Interim reports |
|---|---|---|---:|---:|---:|
| [First game](gamma-ab.json) | 1 / 2 | Cobra | 14:18 | 80 / 55 | 29 |
| [Return game](gamma-ba.json) | 2 / 1 | Cobra | 12:18 | 57 / 38 | 25 |

The data files are extracts from the December 10, 2026 game logs. They cover initial values, samples at five and ten game minutes, final state, research event counts and SHA-256 hashes of inputs and raw files. In the return game, `configSHA256` refers to the JSON file serialized again in the temporary profile after swapping positions. The [first game's native final report](gamma-ab-final-report.json) includes all reported fields and the full list of 52 research events, except for the three `playerData[].publicKey` fields removed during export. The only other change was uniform JSON indentation. The Windows ARM64 release archive matched the official SHA-256 hash `d83027595e4d35ca4a494d712559c80b0698c56a921df5c06b4ad3dcb928c195`. Both games verify launch, activity on each side and result processing for this specific scenario. [Release 4.7.0](https://github.com/Warzone2100/warzone2100/releases/tag/4.7.0)

**Why the spectator has a dedicated slot.** In a control run on `Sk-HighGround` with Cobra in `player_0` and NullBot in `player_1`, the final report named both scripts and the process exited with code 0. Yet the engine log showed only the NullBot instance. Slot 0 had difficulty −2 and built no droids. This matches the offline host and autogame loading path in 4.7.0. The setup above verifies both instances, difficulties and production. The observer may appear in the report with a default AI name and an empty `usertype`. Only the designated active slots count toward the result. [Offline host](https://github.com/Warzone2100/warzone2100/blob/4.7.0/lib/netplay/netplay.cpp) · [Script loading](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/multiint.cpp) · [Autogame initialization](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/levels.cpp)

## Read logs and verify results

In the game profile, `logs/WZlog-*.txt` holds diagnostics and `logs/gamelog_*.log` holds machine-readable observations. Text markers surround each JSON record. `__REPORT__…__ENDREPORT__` contains an interim snapshot and `__REPORTextended__…__ENDREPORTextended__` contains the final state. Interim reports require logging to be enabled and a local spectator. Use default field names and `playerindex` ordering. [GameStoryLogger](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/gamehistorylogger.cpp)

```powershell
$log = Get-ChildItem -LiteralPath (Join-Path $run 'logs') -Filter 'gamelog_*.log' | Select-Object -First 1
$last = Get-Content -LiteralPath $log.FullName | Select-String '^__REPORTextended__(.+)__ENDREPORTextended__$' | Select-Object -Last 1
if (!$last) { throw 'Missing final report.' }
$end = $last.Matches[0].Groups[1].Value | ConvertFrom-Json
$end.game
$end.playerData | Where-Object { $_.index -in 1, 2 } | Select-Object index, position, ai, usertype, droidsBuilt, oilRigs
```

| Question | Values and checks |
|---|---|
| Did the requested game run? | `JSONversion` was 12. Compare `game.version`, `mapName`, `multiTechLevel`, `powerType`, `scavengers`, `baseType`, `mods` and `gameLimit` against the plan. `bases: 1` appears as `baseType: 0`. If `mapHash` is absent, identify the release or map file directly. |
| Did both opponents play? | Check `index`, `position`, `team`, `ai.scriptName` and `ai.difficulty` for each active slot. Both Hard values are 3 in this reference run. Verify activity through building, research or combat. Flag script loading errors, JS exceptions, unexpected players and unexplained inactivity for diagnosis. |
| What was the outcome? | Check `game.timeout` and `game.cheated` before scoring. A normal decisive 1v1 needs one `winner` and one `loser`. Classify missing final reports, contradictory states, crashes and external termination separately. Decide before the series whether timeouts count as draws or appear separately. |
| When did the AI fall behind? | `gameTime` and `researchComplete[].time` are in milliseconds. Track `oilRigs`, `power`, `droidsBuilt`, `droids`, `structs`, `recentPowerLost` and `recentPowerWon` in snapshots. `oilRigs` counts existing extractors. It cannot establish actual power output on its own. |
| What research was missing? | Events under `researchComplete[]` contain `name`, `player`, `struct` and `time`. Compare these with the expected topic ID and opponent strategy. The per-player `playerData[].researchComplete` count may include technologies granted at the start. |

Victory conditions apply to teams. A team with no factory and no droids is eliminated. Other cases involve teams left with only construction droids and no reachable oil. Neither a destroyed HQ nor a higher score proves victory. [End conditions](https://github.com/Warzone2100/warzone2100/blob/4.7.0/data/mp/multiplay/script/rules/endconditions.js) · [Log fields](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/gamehistorylogger.cpp)

**Replay limitation.** The [original first-game recording](gamma-ab.wzrp) is a 166,809-byte diagnostic sample from `replay/skirmish/`. Its format 3 header contains game settings, `randSeed` 31946 and only default player or bot names. The fresh temporary profile generated its own public game identity. Reloading in a fresh profile produced CRC synchronization errors in 4.7.0. The offline setup loads `observer.js` through `scripts.extra` in the test file. Before studying tactics, verify that the whole replay stays in sync and agrees with the final report. The live game reports provide the evidence for the two runs above. The general playback option is `--loadreplay=FILENAME.wzrp`, relative to the replay directory. [Replay loading](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/clparse.cpp) · [Replay recording](https://github.com/Warzone2100/warzone2100/blob/4.7.0/lib/netplay/netreplay.cpp)

### Verified replay for tactical review

For visual review, use the [built-in bot recording on Gamma](gamma-stock-sync.wzrp) and its [final report](gamma-stock-sync-final-report.json). This extra match ran without `scripts.extra`. The inactive local host in slot 0 shared a team with Cobra in slot 1 against NullBot in slot 2. The host built zero droids. Because it occupied a slot and belonged to a team, this game is for tactical review. Use the two neutral-spectator runs above for a fair 1v1 comparison.

Copy the recording into `replay/skirmish/` in a fresh 4.7.0 profile. Load it from the replay menu or with `--loadreplay=gamma-stock-sync.wzrp`. Headless playback in 4.7.0 reproduced the end time (693,002 ms), team results and production (0, 53 and 20 droids in slots 0, 1 and 2). The engine logged no CRC mismatch. The original file is unchanged at 127,686 bytes with SHA-256 `eeddec8140550b00cc101de07a86122233a183c3beb97847ebc971a3ed8ee497`. The final report retains every field except public player keys.

## Test cases for the future AI

| Question | Setup | Useful metric |
|---|---|---|
| Can the opening withstand pressure? | Play an aggressive bot profile from each starting side on Gamma and a second map. | Time to first mobile defense, first extractors and construction droids lost according to our telemetry |
| Does research respond in time? | Test against an early air opponent and a ground specialist. | Game time from first sighting to suitable technology, production and survival after the attack |
| Does expansion reach its targets? | Measure `Gamma`, `Monocot` and other maps with different connectivity. Record open positions and active bots. | Extractors per minute, failed construction orders and time constructors spend waiting |
| Does the new policy win? | Test the old build and candidate against the same opponents in identical positions. Hold back a third map and one opponent until selection. | Wins, losses, timeouts and technical failures by map and opponent. Test changes such as scouting or repair logic individually. |
| Do teams and large maps work? | `Sk-MizaMaze` has eight slots. Run separate team and FFA series with explicit seating, alliances and research sharing. | Team wins, survival time of each member and time to first effective assistance |

**Map selection.** `Gamma` and `Monocot` have three slots. `Sk-Rush`, `Sk-Mountain` and `Sk-FishNets` have four. `Sk-HighGround` has two and needs a separate host for a fair 1v1. The three-slot offline example cannot fit there. For true two-slot maps and sessions with human players, upstream documents `--autohost=<file>` under `autohost/` with `spectatorHost: true`, `--headless`, `--gameport` and `--startplayers`. The multiplayer path described here comes from the source. The control games ran offline. [Map identifiers](https://github.com/Warzone2100/warzone2100/blob/4.7.0/data/mp/addon.lev) · [Autohost configuration](../upstream/4.7.0/doc/hosting/AutohostConfig.md) · [Dedicated host](https://github.com/Warzone2100/warzone2100/blob/4.7.0/doc/hosting/DedicatedHost.md) · [Original HighGround test](../upstream/4.7.0/data/mp/tests/highground.json) · [Original MizaMaze test](../upstream/4.7.0/data/mp/tests/miza.json)

**Fairness.** With medium power, the standard rules set income modifiers of 75% for Easy, 160% for Hard and 215% for Insane. A Medium series with equal resources helps isolate strategic improvements. Treat a Hard or Insane opponent with a bonus as a separate stress test. What a bot knows about hidden objects also depends on its queries. Define TRAGEDY's permitted information separately from engine bonuses. A useful test hides enemy aircraft production beyond sight and checks when the AI actually receives an observation. `game.cheated` does not reliably capture this rule. [Power rules](https://github.com/Warzone2100/warzone2100/blob/4.7.0/data/mp/multiplay/script/rules/setup/powermodifier.js) · [Scripting visibility filters](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/wzapi.cpp)

**Planning a series.** Fix the opponent build, engine version, difficulty, mod hashes, initial settings, position pairs and scoring before the first comparison. A small pilot can expose broken configurations. Then specify repetition counts and evaluation rules in advance. Assign a run ID and pair ID to every scheduled game, including crashes. Identical maps and starts do not guarantee the same random sequence. The 4.7.0 parser examined here has no general `--seed` option. [CLI parser](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/clparse.cpp)

Report win rate, sample size and uncertainty by opponent and map type. A Wilson interval suits independent binary outcomes. For paired comparisons between builds, preserve the scenario pairs and consider McNemar's test on discordant pairs for binary outcomes. Report unscored cases and the predetermined timeout rule. A regression test can flag repeated failures to build a factory on a key map even when the overall win rate holds steady. [NIST on proportion intervals](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) · [Fagerland et al. on paired binary outcomes](https://pubmed.ncbi.nlm.nih.gov/24648355/)
