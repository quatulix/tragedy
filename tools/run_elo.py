"""Play all stock Warzone 2100 4.7.0 AIs and the current TRAGEDY in one league."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from datetime import date
from itertools import combinations
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

from summarize_trials import primary_score
from elo import ratings
from elo_chart import chart
from elo_history import HISTORY, record_league
from elo_reference import (REFERENCE, compatible, load_reference, published_league,
                           subject_games)


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/04-testing"))
import run_matches as runner


STOCK = ROOT / "research/upstream/4.7.0/data/mp/multiplay/skirmish"
MAPS = (runner.HERE / "gamma-stock.json", ROOT / "tests/scenarios/monocot.json")
PACKAGES = {"TRAGEDY": "TRAGEDY.wz", "UNLEASHED": "TRAGEDY-Unleashed.wz"}


def roster(unleashed=False):
    descriptors = sorted(STOCK.glob("*.json"), key=lambda p: p.name.casefold())
    entries = [json.loads(path.read_bytes())["AI"] for path in descriptors]
    subject = {"UNLEASHED": "tragedy_unleashed.js"} if unleashed else {"TRAGEDY": "tragedy.js"}
    return {**subject, **{entry["name"]: entry["js"] for entry in entries}}


def package_name(bots):
    """The frozen roster determines the archive, including on resume and rescore."""
    subject, = PACKAGES.keys() & bots.keys()
    return PACKAGES[subject]


def schedule(bots):
    """Keep the same script slots and let runner.play swap positions on game two."""
    for level in MAPS:
        base = json.loads(level.read_bytes())
        for left, right in combinations(bots, 2):
            scenario = deepcopy(base)
            for slot, name in enumerate((left, right), 1):
                scenario[f"player_{slot}"].update(
                    name=name, ai=runner.scenario_ai(bots[name]), difficulty="Medium")
            for number in (1, 2):
                yield (base["challenge"]["map"], left, right, number), scenario


def record(key, match):
    level, left, right, number = key
    fields = ("position", "outcome", "kills", "droids_built", "research", "oil", "audit", "direct")
    return {"map": level, "left": left, "right": right, "leg": number,
            "score": primary_score(match), "status": match["status"], "seconds": match["sim_seconds"],
            "players": [{k: p[k] for k in fields if k in p} for p in match["players"]]}


def game_key(row):
    return tuple(row[k] for k in ("map", "left", "right", "leg"))


def check_game(key, row):
    a, b = row["players"]
    outcomes = (a["outcome"], b["outcome"])
    valid = {"finished": {("winner", "loser"), ("loser", "winner")},
             "draw": {("loser", "loser")},
             "game_timeout": {("contender", "contender"), ("winner", "loser"), ("loser", "winner")}}
    if (game_key(row) != key or [a["position"], b["position"]] != [key[3], 3-key[3]]
            or outcomes not in valid.get(row["status"], set())
            or row["score"] != primary_score(row)):
        raise ValueError(f"Invalid result for {key}")
    for name, player in zip(key[1:3], (a, b)):
        if name == "TRAGEDY":
            audit = player["audit"]
            if audit["peak_second"] > 10 or audit["peak_minute"] > 300:
                raise ValueError(f"Input cap exceeded for {key}")
        if name == "UNLEASHED" and player.get("direct", {}).get("commands", 0) <= 0:
            raise ValueError(f"No direct commands verified for {key}")


def reuse_stock(previous, settings, schedule_keys):
    """Only stock vs stock matches are independent of the current TRAGEDY package."""
    source = previous["settings"]
    # The standard reference supplies only stock games to the experimental league.
    if source != settings and not (settings["bots"] == roster(True) and source == dict(settings, bots=roster())):
        raise ValueError("The engine, roster or scenarios have changed. Run a fresh league.")
    expected = {key for key in schedule_keys if PACKAGES.keys().isdisjoint(key[1:3])}
    rows = {}
    for row in previous["games"]:
        key = game_key(row)
        if any(name in PACKAGES and name in source["bots"] for name in key[1:3]):
            continue
        if key in rows or key not in expected:
            raise ValueError(f"Unexpected stock fixture {key}")
        check_game(key, row)
        rows[key] = row
    if set(rows) != expected:
        raise ValueError("Missing stock fixtures")
    return rows


def standings(bots, rows):
    games = [(g["left"], g["right"], g["score"]) for g in rows]
    table = ratings(list(bots), games)
    return dict(sorted(table.items(), key=lambda item: -item[1]["elo"]))


def finish(batch, output, *, standard=False):
    data = json.loads((batch / "league.json").read_bytes())
    bots = data["settings"]["bots"]
    if runner.checksum(batch / package_name(bots)) != data["tragedy_sha256"]:
        raise ValueError("The frozen archive has changed")
    data.setdefault("date", date.fromtimestamp((batch / "league.json").stat().st_mtime).isoformat())
    results = {}
    for path in sorted(batch.glob("*/score.json")):
        row = json.loads(path.read_bytes())
        key = game_key(row)
        check_game(key, row)
        if key in results:
            raise ValueError(f"Duplicate fixture {key}")
        results[key] = row
    expected = [key for key, _ in schedule(bots)]
    if "reference_sha256" in data:
        expected = [k for k in expected if k[1] == "TRAGEDY"]
        standard = True
    if set(results) != set(expected):
        raise ValueError(f"Incomplete league, {len(results)} of {len(expected)} results")
    data["games"] = [results[key] for key in expected]
    if standard:
        ref = load_reference()
        if data.get("reference_sha256", ref["sha256"]) != ref["sha256"]:
            raise ValueError("Frozen stock reference changed")
        data = published_league(data["settings"], data["date"], data["tragedy_sha256"],
                                subject_games(data["games"]), ref)
    else:
        data["model"] = {"scale": 400, "mean": 1500, "prior_sd": 300, "method": "regularized batch Elo"}
        data["ratings"] = standings(bots, data["games"])
        data["ratings_by_map"] = {
            level: standings(bots, [g for g in data["games"] if g["map"] == level])
            for level in sorted({g["map"] for g in data["games"]})
        }
    path = output or batch / ("ratings-1680.json" if standard else "ratings.json")
    if path.suffix.lower() != ".json":
        raise ValueError("Choose a .json destination for the league results")
    if path.resolve() in (HISTORY.resolve(), REFERENCE.resolve()):
        raise ValueError("Choose an output path separate from the Elo history and reference")
    path.parent.mkdir(parents=True, exist_ok=True)
    runner.write_json(path, data)
    path.with_suffix(".svg").write_text(chart(data), encoding="utf-8")
    for name, result in data["ratings"].items():
        print(f"{name:16} {result['elo']:6.1f} Elo  {result['points']:4.1f}/{result['games']}")
    print(path)
    return data


def launch_order(fixtures, previous=None):
    """Keep canonical folder numbers and start historically long games first."""
    jobs = list(enumerate(fixtures.items(), 1))
    if previous is not None:
        seconds = {game_key(row): row["seconds"] for row in previous["games"]}
        required = {k for k in fixtures if k[1] == "TRAGEDY"}
        if len(seconds) != len(previous["games"]) or (set(seconds) != set(fixtures)
                and not ("reference_sha256" in previous and set(seconds) == required)):
            raise ValueError("Expected one duration per fixture")
        jobs.sort(key=lambda job: -seconds.get(job[1][0], 0))
    return jobs


def run_games(batch, engine, fixtures, cached, jobs, timeout, previous=None, *, subject_only=False):
    """Keep accepted results intact, even when resuming an interrupted league."""
    started = time.monotonic()
    tasks = {}
    failed = []
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for i, (key, scenario) in launch_order(fixtures, previous):
            if subject_only and key[1] != "TRAGEDY":
                continue  # Retain canonical directory numbers for the native audit tools.
            folder = batch / f"{i:03}"
            folder.mkdir(exist_ok=True)
            score = folder / "score.json"
            if score.exists():
                check_game(key, json.loads(score.read_bytes()))
                continue
            if key in cached:
                runner.write_json(score, cached[key])
                continue
            attempt = folder
            if (folder / f"game-{key[3]:03}").exists():
                attempt = Path(tempfile.mkdtemp(prefix="retry-", dir=folder))
            packages = [batch / PACKAGES[name] for name in key[1:3] if name in PACKAGES]
            job = pool.submit(runner.play, key[3], attempt, engine, scenario, packages,
                              None, timeout, started)
            tasks[job] = (key, score)
        for n, job in enumerate(as_completed(tasks), 1):
            key, score = tasks[job]
            match = job.result()
            if "error" in match:
                failed.append(key)
            else:
                runner.write_json(score, record(key, match))
            print(f"{n}/{len(tasks)} {key} {match.get('error', match['status'])}", flush=True)
    if failed:
        sys.exit(f"Unscored technical failures: {failed}. Retry with --resume {batch}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help=runner.ENGINE_HELP)
    parser.add_argument("--package", type=Path, help="Override the selected variant's archive in dist/")
    parser.add_argument("--unleashed", action="store_true",
                        help="Rate UNLEASHED separately, without changing the standard Elo history")
    parser.add_argument("--no-history", action="store_true",
                        help="Write the league JSON and chart without appending to the standard Elo history")
    parser.add_argument("--legacy", action="store_true",
                        help="Reproduce a historical 112-game league separately without updating history")
    parser.add_argument("--jobs", type=runner.positive_int, default=4)
    parser.add_argument("--wall-timeout", type=runner.positive_int, default=600)
    parser.add_argument("--order-by", type=Path, help="Start longer fixtures first using only prior game durations")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--reuse-stock", type=Path, help="Check a matching reference, or supply an 84-game cache in legacy mode")
    source.add_argument("--resume", type=Path, help="Retry missing games in a stopped raw league")
    parser.add_argument("--output", type=Path, help="Destination .json file, with a matching .svg bar chart")
    source.add_argument("--score", type=Path, help="Score an existing, complete raw league directory")
    args = parser.parse_args()
    if args.resume or args.score:
        batch = (args.resume or args.score).resolve()
        meta = json.loads((batch / "league.json").read_bytes())
        unleashed = "UNLEASHED" in meta["settings"]["bots"]
        if args.unleashed and not unleashed:
            parser.error("--unleashed cannot be used with a standard league batch")
        args.unleashed = unleashed
    standard = not (args.legacy or args.unleashed)
    if (args.resume or args.score) and "reference_sha256" in meta and not standard:
        parser.error("A shared-reference batch cannot be converted to a legacy league")
    if args.score:
        return publish(batch, args.output, record=not args.no_history and standard, standard=standard)
    engine = runner.resolve_engine(parser, args.engine)
    bots = roster(args.unleashed)
    fixtures = dict(schedule(bots))
    settings = {"engine_sha256": runner.checksum(engine), "version": "4.7.0",
                "bots": bots, "difficulty": "Medium", "limit_minutes": 30,
                "maps": [json.loads(p.read_bytes())["challenge"] for p in MAPS],
                "observer_sha256": runner.checksum(runner.HERE / "observer.js")}
    cached = {}
    previous = None
    shared = load_reference() if standard else None
    if shared and not compatible(shared, settings):
        parser.error("Unrecognized engine or conditions for the shared reference. Use --legacy for an isolated league.")
    if args.order_by:
        previous = json.loads(args.order_by.read_bytes())
        if previous["settings"] != settings:
            parser.error("Mismatched league settings for the scheduling reference")
    if args.reuse_stock:
        supplied = json.loads(args.reuse_stock.read_bytes())
        if shared:
            # Existing scripts may pass one of the original 84-game sub-leagues.
            # Keep all 20 rounds in the rating, never append the submitted games.
            if supplied != shared and supplied.get("reference_sha256") != shared["sha256"]:
                old = reuse_stock(supplied, settings, fixtures)
                rounds = [shared["games"][i:i+84] for i in range(0, len(shared["games"]), 84)]
                if not any(all(old[game_key(g)] == {k: v for k, v in g.items()
                                                   if k not in ("round", "source_sha256")}
                               for g in rows) for rows in rounds):
                    parser.error("This stock cache is outside the standard pool. Use --legacy to score it separately.")
            print("Using all 1,680 stock games from the shared reference.", file=sys.stderr)
        else:
            cached = reuse_stock(supplied, settings, fixtures)
    if args.resume:
        if settings != meta["settings"] or runner.checksum(batch / package_name(bots)) != meta["tragedy_sha256"]:
            parser.error("The frozen build or league settings have changed")
    else:
        runs = runner.HERE / "runs"
        runs.mkdir(exist_ok=True)
        batch = Path(tempfile.mkdtemp(prefix="elo-", dir=runs)).resolve()
        package = batch / package_name(bots)
        shutil.copyfile(args.package or ROOT / "dist" / package.name, package)
        meta = {"settings": settings, "date": date.today().isoformat(),
            "tragedy_sha256": runner.checksum(package),
            "stock_source_sha256": runner.checksum(args.reuse_stock) if args.reuse_stock else None}
        if shared:
            meta["reference_sha256"] = shared["sha256"]
        runner.write_json(batch / "league.json", meta)
    if shared and meta.get("reference_sha256", shared["sha256"]) != shared["sha256"]:
        parser.error("Stock reference changed since this league was started")
    print(batch, flush=True)
    run_games(batch, engine, fixtures, cached, args.jobs, args.wall_timeout, previous,
              subject_only="reference_sha256" in meta)
    publish(batch, args.output, record=not args.no_history and standard, standard=standard)


def publish(batch, output, *, record=True, standard=False):
    data = finish(batch, output, standard=standard)
    if record and "UNLEASHED" not in data["settings"]["bots"]:
        record_league(data, batch)


if __name__ == "__main__":
    main()
