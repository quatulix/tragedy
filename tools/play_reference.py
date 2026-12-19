"""Play the 17 additional stock-only rounds for the 1,680-game reference."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import tempfile
import time

from run_elo import ROOT, MAPS, runner, roster, schedule, record, check_game


RAW = runner.HERE / "runs" / "reference-1680"
BASE = ROOT / "validation" / "elo-2026-12-12.json"


def fixtures():
    return {k: v for k, v in schedule(roster()) if "TRAGEDY" not in k[1:3]}


def play_one(task, engine, started):
    folder, key, scenario = task
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "score.json").exists():
        return
    for _ in range(3):
        trial = Path(tempfile.mkdtemp(dir=folder, prefix="trial-"))
        match = runner.play(key[3], trial, engine, scenario, [], None, 600, started)
        if "error" in match:
            print(folder.name, match["error"], flush=True)
            time.sleep(2)
            continue
        game = record(key, match)
        check_game(key, game)
        profile = trial / match["profile"]
        log, = (profile / "logs").glob("gamelog_*.log")
        result = dict(game=game, log_sha256=runner.checksum(log), trial=trial.name,
                      wall_seconds=match["wall_seconds"])
        runner.write_json(trial / "accepted.json", result)
        (trial / "accepted.json").replace(folder / "score.json")
        return
    raise RuntimeError(f"Three technical failures for {folder}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help=runner.ENGINE_HELP)
    parser.add_argument("--jobs", type=runner.positive_int, default=8)
    args = parser.parse_args()
    engine = runner.resolve_engine(parser, args.engine)
    settings = json.loads(BASE.read_bytes())["settings"]
    if (runner.checksum(engine) != settings["engine_sha256"] or roster() != settings["bots"]
            or runner.checksum(runner.HERE / "observer.js") != settings["observer_sha256"]
            or [json.loads(p.read_bytes())["challenge"] for p in MAPS] != settings["maps"]):
        raise ValueError("Reference settings have changed")
    games = fixtures()
    if len(games) != 84:
        raise ValueError("Unexpected stock schedule")
    tasks = [(RAW / f"r{r:02}-{i:02}", key, scenario)
             for r in range(4, 21) for i, (key, scenario) in enumerate(games.items(), 1)]
    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = [pool.submit(play_one, t, engine, started) for t in tasks]
        for n, job in enumerate(as_completed(jobs), 1):
            try:
                job.result()
            except Exception:
                for pending in jobs:
                    pending.cancel()
                raise
            if n == 1 or n % 20 == 0 or n == len(tasks):
                print(f"{n}/{len(tasks)} after {time.monotonic()-started:.1f}s", flush=True)


if __name__ == "__main__":
    main()
