"""Play local Warzone 2100 4.7.0 bot duels on Gamma with the original engine."""

import argparse
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from audit_inputs import audit_direct, audit_inputs


HERE = Path(__file__).resolve().parent
ENGINE_HELP = "path to Warzone 2100 4.7.0 (defaults to WZ2100_BIN, then warzone2100 on PATH)"
SCRIPT_ERROR = re.compile(
    r"failed to (?:load AI!|read (?:script|include) file)|syntax / compilation error in"
    r"|syntax error in|uncaught exception (?:in|calling function)", re.I
)


def resolve_engine(parser, engine):
    executable = engine or os.environ.get("WZ2100_BIN") or shutil.which("warzone2100")
    if not executable or not Path(executable).is_file():
        parser.error("Warzone 2100 4.7.0 not found. Use --engine, set WZ2100_BIN or add warzone2100 to PATH.")
    return Path(executable).resolve()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def bot_script(value):
    name = value.removeprefix("multiplay/skirmish/")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or path.suffix != ".js":
        raise argparse.ArgumentTypeError("expected an AI.js path relative to multiplay/skirmish/")
    return str(path)


def scenario_ai(script):
    # 4.7.0 resolveAIForPlayer compares the basename or the complete string
    # with the descriptor's js field. A prefixed subdirectory matches neither.
    script = bot_script(script)
    return script if "/" in script else "multiplay/skirmish/" + script


def read_result(profile, config, packages):
    engine_log, = (profile / "logs").glob("WZlog-*.txt")
    log = engine_log.read_text(encoding="utf-8", errors="replace")
    lines = log.splitlines()
    script_error = next((line for line in lines if SCRIPT_ERROR.search(line)), None)
    if script_error:
        raise ValueError(script_error)
    if "Attempting to initialize backend: (headless)" not in log:
        raise ValueError("Headless backend not confirmed")
    host_script = config.get("localHostBot")
    spectator = re.search(r"\[makePlayerSpectator:\d+\] player: 0 \(gameTime: 2\)", log)
    if not host_script and not spectator:
        raise ValueError("Slot 0 did not become a spectator at initialization")
    if host_script and spectator:
        raise ValueError("Playing host incorrectly became a spectator at initialization")
    gamelog, = (profile / "logs").glob("gamelog_*.log")
    prefix, suffix = "__REPORTextended__", "__ENDREPORTextended__"
    reports = []
    with gamelog.open(encoding="utf-8") as stream:
        for line in stream:
            line = line.rstrip()
            if line.startswith(prefix) and line.endswith(suffix):
                reports.append(json.loads(line[len(prefix):-len(suffix)]))
    if len(reports) != 1:
        raise ValueError(f"Expected one native end report, found {len(reports)}")
    end = reports[0]
    game = end["game"]
    setup = config["challenge"]
    expected = {"version": "4.7.0", "mapName": setup["map"], "maxPlayers": setup["maxPlayers"],
                "baseType": setup["bases"] - 1, "multiTechLevel": setup["techLevel"],
                "alliancesType": setup["alliances"], "scavengers": setup["scavengers"], "powerType": setup["powerLevel"],
                "cheated": False, "gameLimit": 1800000,
                "mods": ", ".join(sorted(p.name for p in packages))}
    for key, value in expected.items():
        if game[key] != value:
            raise ValueError(f"{key}: expected {value!r}, got {game[key]!r}")
    if end["JSONversion"] != 12 or not (end["gameTime"] == game["timeGameEnd"] > 0):
        raise ValueError("Unexpected report format or end time")
    slots = {p["index"]: p for p in end["playerData"]}
    if set(slots) != set(range(setup["maxPlayers"])) or (not host_script and any(
            slots[0][k] for k in ("droids", "structs", "droidsBuilt", "structuresBuilt"))):
        raise ValueError("Unexpected player slots or active observer")
    players = []
    for slot in range(0 if host_script else 1, setup["maxPlayers"]):
        player = slots[slot]
        spec = config[f"player_{slot}"]
        if spec.get("closed"):
            if player.get("ai", {}).get("difficulty", -1) > 0 or player["droidsBuilt"]:
                raise ValueError(f"Unexpected active bot in closed slot {slot}")
            continue
        if slot == 0:
            script = host_script
            context = "Destroying [0]:tests/host-ai"
            journal = "host-ai.0.log"
            if player.get("ai", {}).get("difficulty", -2) != -2 or any(
                    "Destroying [0]:multiplay/skirmish/" in line for line in lines):
                raise ValueError("Unexpected additional AI on local human slot")
        else:
            script = spec["ai"].removeprefix("multiplay/skirmish/")
            difficulty = {"Easy": 1, "Medium": 2, "Hard": 3, "Insane": 4}[spec["difficulty"]]
            if player.get("ai") != {"scriptName": script, "difficulty": difficulty}:
                raise ValueError(f"Expected {script} at difficulty {difficulty} in slot {slot}, got {player.get('ai')}")
            context = f"Destroying [{slot}]:multiplay/skirmish/{script[:-3]}"
            journal = f"{script[:-3]}.{slot}.log"
        if player["position"] != spec["position"] or player["team"] != spec["team"]:
            raise ValueError(f"Unexpected position/team in slot {slot}")
        if not any(line.endswith(context) for line in lines):
            raise ValueError(f"Missing script instance for slot {slot}: {script}")
        players.append({"slot": slot, "script": script, "position": player["position"], "team": player["team"],
                        "outcome": player["usertype"], "droids_built": player["droidsBuilt"],
                        "structures_built": player["structuresBuilt"], "kills": player["kills"],
                        "research": player["researchComplete"], "oil": player["oilRigs"]})
        if script in {"tragedy.js", "tragedy_base.js", "tragedy_previous.js"}:
            players[-1]["audit"] = audit_inputs(profile / "logs" / journal)
        if script == "tragedy_unleashed.js":
            players[-1]["direct"] = audit_direct(profile / "logs" / journal, slot)
    outcomes = {p["outcome"] for p in players}
    winners = {p["team"] for p in players if p["outcome"] == "winner"}
    if game["timeout"]:
        status = "game_timeout"
    elif outcomes == {"loser", "winner"} and len(winners) == 1 and all(
            (p["team"] in winners) == (p["outcome"] == "winner") for p in players):
        status = "finished"
    elif outcomes == {"loser"}:
        status = "draw"
    elif host_script and slots[0]["usertype"] == "loser" and slots[1]["usertype"] == "contender":
        # finalizeGame(false) for a defeated human host can write the end report
        # before the rule script updates the other team's label. Keep native labels.
        status = "host_eliminated"
    else:
        raise ValueError(f"Unresolved player outcomes: {outcomes!r}")
    return {"status": status, "sim_seconds": end["gameTime"] / 1000, "players": players,
            "mods": game["mods"]}


def play(number, batch, engine, scenario, packages, map_file, wall_timeout, batch_start):
    profile = batch / f"game-{number:03}"
    tests = profile / "tests"
    tests.mkdir(parents=True)
    result = {"game": number, "profile": profile.name}
    started = time.monotonic()
    try:
        config = deepcopy(scenario)
        host_script = config.get("localHostBot")
        for slot in range(1, config["challenge"]["maxPlayers"]):
            spec = config[f"player_{slot}"]
            if not spec.get("closed") and "ai" in spec:
                spec["ai"] = scenario_ai(spec["ai"])
        if number % 2 == 0:
            a, b = (config["player_0"], config["player_1"]) if host_script else (config["player_1"], config["player_2"])
            a["position"], b["position"] = b["position"], a["position"]
        write_json(tests / "duel.json", config)
        if host_script:
            virtual_path = json.dumps("/multiplay/skirmish/" + host_script)
            (tests / "host-ai.js").write_text(f"include({virtual_path});\n", encoding="utf-8")
        else:
            shutil.copyfile(HERE / "observer.js", tests / "observer.js")
        if map_file:
            (profile / "maps").mkdir()
            shutil.copyfile(map_file, profile / "maps" / map_file.name)
        if packages:
            autoload = profile / "mods/4.7.0/autoload"
            autoload.mkdir(parents=True)
            for package in packages:
                shutil.copyfile(package, autoload / package.name)
        command = [str(engine), f"--configdir={profile}", "--skirmish=duel.json", "--autogame",
                   "--headless", "--nosound", "--gametimelimit=30", "--gamelog-output=log",
                   "--gamelog-outputkey=playerindex", "--gamelog-frameinterval=30"]
        started = time.monotonic()
        with (profile / "console.log").open("wb") as console:
            subprocess.run(command, stdin=subprocess.DEVNULL, stdout=console, stderr=subprocess.STDOUT,
                           check=True, timeout=wall_timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        finished = time.monotonic()
        result.update(read_result(profile, config, packages))
    except subprocess.TimeoutExpired:
        finished = time.monotonic()
        result.update(status="wall_timeout", error=f"Engine exceeded {wall_timeout} real seconds")
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        finished = time.monotonic()
        result.update(status="error", error=str(error))
    result.update(start_offset_s=round(started - batch_start, 4), wall_seconds=round(finished - started, 4))
    write_json(profile / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help=ENGINE_HELP)
    parser.add_argument("--games", type=positive_int, default=4)
    parser.add_argument("--jobs", type=positive_int, default=4, help="maximum concurrent engine processes")
    parser.add_argument("--scenario", type=Path, default=HERE / "gamma-stock.json")
    parser.add_argument("--map-file", type=Path, help="copy this .wz map into each isolated profile")
    parser.add_argument("--bot-a", type=bot_script, help="override active slot 1")
    parser.add_argument("--bot-b", type=bot_script, help="override active slot 2")
    parser.add_argument("--difficulty", choices=("Easy", "Medium", "Hard", "Insane"), help="all active bots")
    parser.add_argument("--bases", type=int, choices=(1, 2, 3))
    parser.add_argument("--tech", type=int, choices=(1, 2, 3, 4))
    parser.add_argument("--mod", type=Path, action="append", default=[], help="AI package (.wz or .zip), repeatable")
    parser.add_argument("--wall-timeout", type=positive_int, default=180, help="real seconds per engine process")
    parser.add_argument("--output", type=Path, default=HERE / "runs", help="parent for a new batch directory")
    args = parser.parse_args()
    scenario = json.loads(args.scenario.read_text(encoding="utf-8"))
    setup = scenario["challenge"]
    host_script = scenario.get("localHostBot")
    if host_script:
        scenario["localHostBot"] = bot_script(args.bot_a or host_script)
        if args.difficulty not in (None, "Medium") or setup["maxPlayers"] != 2 or scenario["scripts"]["extra"] != "host-ai.js":
            parser.error("localHostBot requires a two-slot human-income scenario and host-ai.js")
    if args.bases:
        setup["bases"] = args.bases
    if args.tech:
        setup["techLevel"] = args.tech
    for slot in range(1, setup["maxPlayers"]):
        spec = scenario[f"player_{slot}"]
        if spec.get("closed"):
            continue
        if args.difficulty:
            spec["difficulty"] = args.difficulty
        override_bot = ({1: args.bot_b} if host_script else {1: args.bot_a, 2: args.bot_b}).get(slot)
        if override_bot:
            spec.update(ai=scenario_ai(override_bot), name=PurePosixPath(override_bot).stem)
    engine = resolve_engine(parser, args.engine)
    if any(not p.is_file() or p.suffix.lower() not in (".wz", ".zip") for p in args.mod):
        parser.error("--mod requires an existing .wz or .zip file")
    if len({p.stem.casefold() for p in args.mod}) != len(args.mod):
        parser.error("AI packages need distinct filenames")
    args.output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    batch = Path(tempfile.mkdtemp(prefix=stamp + "-", dir=args.output)).resolve()
    map_file = None
    if args.map_file:
        if not args.map_file.is_file() or args.map_file.suffix.lower() != ".wz":
            parser.error("--map-file requires an existing .wz")
        (batch / "maps").mkdir()
        map_file = batch / "maps" / args.map_file.name
        shutil.copyfile(args.map_file, map_file)
    packages = []
    for source in args.mod:
        dest = batch / "packages" / (source.stem + ".wz")
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, dest)
        packages.append(dest)
    jobs = min(args.jobs, args.games)
    summary = {"engine": str(engine), "engine_sha256": checksum(engine), "jobs": jobs, "scenario": scenario,
               "packages": {p.name: checksum(p) for p in packages}, "games_requested": args.games,
               "map_sha256": checksum(map_file) if map_file else None}
    print(batch, flush=True)
    matches = []
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        work = [pool.submit(play, n, batch, engine, scenario, packages, map_file,
                            args.wall_timeout, start) for n in range(1, args.games + 1)]
        for future in as_completed(work):
            match = future.result()
            print(f"Game {match['game']}: {match['status']}, {match['wall_seconds']:.2f}s"
                  + (f" - {match['error']}" if "error" in match else ""), flush=True)
            matches.append(match)
    wall = time.monotonic() - start
    sim = sum(match.get("sim_seconds", 0) for match in matches)
    summary.update(matches=sorted(matches, key=lambda match: match["game"]),
                   wall_seconds=round(wall, 4), sim_seconds=round(sim, 3),
                   sim_seconds_per_wall_second=round(sim / wall, 2))
    write_json(batch / "summary.json", summary)
    print(f"{sim:.1f}s simulated in {wall:.2f}s wall time ({sim / wall:.1f}x aggregate)")
    return int(any(m["status"] in ("error", "wall_timeout") for m in matches))


if __name__ == "__main__":
    sys.exit(main())
