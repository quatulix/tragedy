"""Reproduce the v1 calibration, held-out and multiplayer trials on Warzone 2100."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

from elo_history import record_benchmark


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/04-testing"))
import run_matches as runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("calibration", "heldout", "coverage"), required=True)
    parser.add_argument("--pairs", type=runner.positive_int, help="override default sample size per variant and opponent")
    parser.add_argument("--jobs", type=runner.positive_int, default=4)
    parser.add_argument("--engine", type=Path, help=runner.ENGINE_HELP)
    parser.add_argument("--packages", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    engine = runner.resolve_engine(parser, args.engine)
    tests = ROOT / "tests/scenarios"
    gamma = ROOT / "research/04-testing/gamma-stock.json"
    stock = ["semperfi.js","Cobra.js","nb_generic.js"]
    # Freeze this choice before the first held-out trial. Never tune on these results.
    if args.phase == "calibration":
        cases = [(gamma, enemy, None) for enemy in stock]
        pairs = args.pairs or 8
    elif args.phase == "heldout":
        cases = [(tests / "monocot.json", "nexus.js", None)]
        pairs = args.pairs or 20
    else:
        cases = [(tests / "rush-ffa.json", None, None), (tests / "bloat-teams.json", None, None),
                 (tests / "highground.json", "nb_generic.js", None),
                 (tests / "startup-t2.json", "FishBot_v0_5_3.js", None),
                 (tests / "ntw.json", "PeacemakerAI.js", ROOT / "research/02-game-mechanics/community-maps/2p-NTWFor2.wz")]
        pairs = args.pairs or 1
    root = ROOT / "research/04-testing/runs"
    root.mkdir(exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix=args.phase+"-",dir=root))
    frozen = batch / "frozen"
    frozen.mkdir()
    packages = {}
    for name in (["TRAGEDY"] if args.phase == "coverage" else ["TRAGEDY","TRAGEDY-Fixed"]):
        packages[name] = frozen / (name+".wz")
        shutil.copyfile(args.packages / (name+".wz"), packages[name])
    extra = {}
    if args.phase == "coverage":
        for bot, path in [("FishBot_v0_5_3.js","fishbot-v0.5.3/fishbot-v0.5.3.zip"),
                          ("PeacemakerAI.js","peacemaker-v0.14/PeacemakerAI.wz")]:
            package = ROOT/"research/03-opponents/packages"/path
            extra[bot] = frozen/(package.stem+".wz")
            shutil.copyfile(package,extra[bot])
    result = {"phase":args.phase,"jobs":args.jobs,"pairs":pairs,"engine_sha256":runner.checksum(engine),
              "packages":{p.name:runner.checksum(p) for p in frozen.iterdir()},"matches":[]}
    print(batch,flush=True)
    started = time.monotonic()
    launched = {}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for number in range(1,2*pairs+1):
            for path, enemy, map_file in cases:
                for name, package in packages.items():
                    scenario = json.loads(path.read_bytes())
                    script = "tragedy.js" if name == "TRAGEDY" else "tragedy_base.js"
                    host = bool(scenario.get("localHostBot"))
                    if host:
                        scenario["localHostBot"] = script
                    else:
                        scenario["player_1"]["ai"] = "multiplay/skirmish/"+script
                    if enemy:
                        scenario["player_1" if host else "player_2"]["ai"] = "multiplay/skirmish/"+enemy
                    for slot in range(1,scenario["challenge"]["maxPlayers"]):
                        scenario[f"player_{slot}"]["difficulty"] = "Medium"
                    label = f"{path.stem}-{Path(enemy).stem if enemy else 'mixed'}-{name}"
                    case = batch / label
                    case.mkdir(exist_ok=True)
                    if number == 1:
                        runner.write_json(case/"scenario.json",scenario)
                    mods = [package] + ([extra[enemy]] if enemy in extra else [])
                    job = pool.submit(runner.play,number,case,engine,scenario,mods,
                                      map_file,600,started)
                    launched[job] = label
        for job in as_completed(launched):
            match = job.result()
            match["case"] = launched[job]
            result["matches"].append(match)
            result["wall_seconds"] = round(time.monotonic()-started,2)
            runner.write_json(batch/"summary.json", result)
            score = [(p["script"],p["outcome"],p["droids_built"]) for p in match.get("players",[])]
            print(f"{len(result['matches'])}/{len(launched)} {match['case']} {match['status']} {score} {match.get('error','')}",flush=True)
    if args.phase == "calibration":
        record_benchmark([batch])
    return int(any(m["status"] in ("error","wall_timeout") for m in result["matches"]))


if __name__ == "__main__":
    sys.exit(main())
