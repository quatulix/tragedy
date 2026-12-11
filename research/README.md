# Research for TRAGEDY, a Warzone 2100 AI

**As of December 10, 2026.** This collection covers skirmish and multiplayer in the official **4.7.0** release. The built-in bots, JavaScript documentation and balance data all come from the same commit. Additional bots and maps are stored in their original packages with sources and checksums. [Release 4.7.0](https://github.com/Warzone2100/warzone2100/releases/tag/4.7.0) · [Local source files](upstream/README.md)

| Design question | Resources |
|---|---|
| Which decisions could improve TRAGEDY's play? | [Six controlled comparisons, RTS research and human play](05-design/README.md) |
| How does the engine load an AI, what can it see and how does it issue orders? | [JavaScript integration, visibility, timers, orders and saved games](01-scripting/README.md) |
| What does it cost to unlock mortars, hover propulsion or VTOLs? Which weapons suit the opposing army? | [Economy, research paths, counters and sensors](02-game-mechanics/README.md) · [Offline research tree lookup](02-game-mechanics/research_tree.py) |
| How do oil distribution, bottlenecks and water affect the opening? | [Ten built-in maps](02-game-mechanics/maps.md) · [Two playable high-oil maps with 80 oil resources each](02-game-mechanics/community-maps/README.md) |
| Which bots are worth studying, and which might expose flaws in a design? | [Seven built-in opponent profiles, FishBot, PeacemakerAI and historical tournament data](03-opponents/README.md) |
| How can I verify that two active AIs actually played each other? | [Local setup, sample matches, result checks and benchmark design](04-testing/README.md) |
| Which match can I watch now to study tactics? | [Gamma replay verified to stay in sync](04-testing/gamma-stock-sync.wzrp) · [Matching end-of-game report from the live run](04-testing/gamma-stock-sync-final-report.json) |
| Which values come directly from Warzone, and how can I verify them? | [Guide to the 195 original files](upstream/README.md) · [File checksums](upstream/SHA256SUMS) |

## A first comparison

Use the documented run between built-in bots as a technical control. Once TRAGEDY can play its opening, replace one active bot with TRAGEDY. Vary **one** decision, such as whether to send an escort with a truck to an outlying oil resource. Start against SemperFi because its attack script prioritizes enemy derricks. Record the winner, how long the disputed site produces no income and how many trucks need replacing. Then swap starting positions and try another opponent. [Test setup](04-testing/README.md) · [SemperFi's target selection](upstream/4.7.0/data/mp/multiplay/skirmish/semperfi_includes/tactics.js)

Two series answer different questions. Equal starting conditions and income measure the effect of a strategy. Playing against an opponent with a higher income bonus measures how much of a disadvantage it can withstand. Record visibility rules, map, starting bases, tech level, both difficulty settings and how timeouts count. The documented games between built-in bots verify the setup. TRAGEDY's playing strength still needs to be measured at this stage. [Difficulty rules](upstream/4.7.0/data/mp/multiplay/script/rules/setup/powermodifier.js) · [API visibility rules](01-scripting/README.md)
