# TRAGEDY

TRAGEDY is an AI player for Warzone 2100, developed entirely with AI. The experiment asks how well today's AI tools can design and build a strategy game opponent from scratch.

## Playing against TRAGEDY

Download [TRAGEDY.wz](dist/TRAGEDY.wz). In Warzone 2100 **4.7.0**, choose **Options → Open Configuration Directory**, copy the package into `mods/4.7.0/autoload/`, and restart the game. In a skirmish, select **TRAGEDY** for an AI slot. Choose **Medium** to give it the same power income rate as a human player. The mod runs locally without an external AI service.

To rebuild the package from the [skirmish AI source code](multiplay/skirmish/), run `python tools/package_ai.py`. The optional [fixed-strategy baseline](dist/TRAGEDY-Fixed.wz) follows the same visibility rules and input limits as TRAGEDY but keeps its strategic priorities fixed. Build it with `python tools/package_ai.py --baseline`.

### Standard player results

The [December 19 comparison](validation/strength-2026-12-19/README.md) measured the new strategy against the original strategy using the same input limits and costs. On Warzone 2100 4.7.0 for Linux, the standard player scored **48 of 84 points** against seven Medium opponents, up from 22.5. Mean Elo across three complete rounds went from **1257.3 to 1558.0 (+300.8)**. The Windows rating history stays separate.

The [Linux Elo history](validation/strength-2026-12-19/README.md#linux-elo-history) shows 230 benchmarks. In the last 28-game league, the package downloaded from GitHub finished fourth of eight players with **1565.4 Elo**.

The standard player pays for a [new menu](validation/strength-2026-12-19/fresh_menus.md) and a [list tab](validation/strength-2026-12-19/pages.md) on every purchase. Scouting requires a separate [Alt key and target click](validation/strength-2026-12-19/scout_inputs.md).

### TRAGEDY: UNLEASHED

Copy [TRAGEDY-Unleashed.wz](dist/TRAGEDY-Unleashed.wz) into the same autoload directory. Both packages can stay installed. Select the map first, then choose **TRAGEDY: UNLEASHED** for the opponent slot. Changing the map can reset the selection. Medium keeps the standard income rate.

UNLEASHED uses the same growth planner and issues multiple orders in a simulation tick without virtual clicks. It coordinates travel toward shared objectives, assigns nearby targets individually, and sends a spare builder to look for more oil. It uses Warzone's visibility filter across the map, including partial or fading contacts that standard TRAGEDY would need more time and evidence to identify. It has no global reveal or extra resources.

On 16 December, the optimized version scored **9 wins, 7 draws and 0 losses** against the standard build of that date. Seven draws came on Gamma. It won all eight games on Monocot. The [head-to-head and league comparison](validation/unleashed-tuning-2026-12-16/README.md) is separate from the human-limited Elo history.

Build the standalone package with `python tools/package_ai.py --unleashed`. The [control and observation overrides](variants/unleashed.js) load only in its own script context.

## Version 1 design

The [design document](design/README.md) describes how TRAGEDY identifies opponents, chooses counterstrategies, manages its economy, and commands its units within the visibility and input limits. The [implementation plan and acceptance tests](design/implementation-and-acceptance-tests.md) cover everything from loading the bot to evaluating it in duels, free-for-all matches, and team games.

## Research

The [Warzone 2100 4.7.0 research collection](research/README.md) includes the scripting API, multiplayer game data, opponent profiles, maps, and a tested setup for AI duels.

## Running AI duels

The match runner and release suite require Python 3.9 or later and Warzone 2100 4.7.0. Both use the executable specified by `--engine` first, then the `WZ2100_BIN` environment variable, then `warzone2100` on your `PATH`.

Run `python research/04-testing/run_matches.py` to play four duels in parallel using the original game engine in headless mode. By default, Cobra and NullBot swap starting positions between games. The [match runner guide](research/04-testing/README.md) explains how to run a series, load custom bot packages, and read the results.

The first command below runs TRAGEDY against SemperFi with equal power income. The second runs the JavaScript tests.

```powershell
python research/04-testing/run_matches.py --bot-a tragedy.js --bot-b semperfi.js --mod dist/TRAGEDY.wz --difficulty Medium --games 4 --jobs 4
node --test tests/*.test.js
```

The in-engine tests cover [visibility and radar](tests/visibility/README.md), [retreats, group orders, and air defense](tests/field/README.md), and [resuming production after loading a saved game](tests/savegame/README.md).

The [early oil report](validation/early-oil-2026-12-11.md) covers the 11 December headless experiments and the separate measurements for finding, building and holding wells. The [escorted expansion report](validation/escorted-oil-2026-12-11.md) and [playing-strength report](validation/iteration-2026-12-11.md) record the preceding iterations. The [v1 validation report](validation/README.md) records the original release results.

## License

You may redistribute and modify TRAGEDY under the [GNU General Public License](LICENSE), version 2 or, at your option, any later version (`GPL-2.0-or-later`). This covers the project's original code and documentation, including the TRAGEDY and TRAGEDY Fixed packages in `dist/`. TRAGEDY comes without any warranty.

Third-party materials retain their own licenses. See the notices for [Warzone 2100 source and data](research/upstream/README.md), [FishBot and PeacemakerAI](research/03-opponents/README.md), and the [community maps](research/02-game-mechanics/community-maps/README.md).
