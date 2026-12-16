"""Verify and summarize swapped TRAGEDY vs UNLEASHED duels without publishing Elo."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean

from run_elo import MAPS, PACKAGES, ROOT, check_game, record, runner


NAMES = {"tragedy.js": "TRAGEDY", "tragedy_unleashed.js": "UNLEASHED"}


def seed(profile, packages):
    replay, = (profile / "replay/skirmish").glob("*.wzrp")
    with replay.open("rb") as stream:
        if stream.read(4) != b"WZrp":
            raise ValueError("Invalid replay")
        size = int.from_bytes(stream.read(4), "big")
        options = json.loads(stream.read(size))["gameOptions"]
        if sorted(options["game"]["modHashes"]) != sorted(packages.values()):
            raise ValueError("Replay package hashes differ from the benchmark")
        return options["randSeed"]


def opening(profile, player, frame):
    """Compare final accepted orders over the same eight minutes of play."""
    logs = profile / "logs"
    stem, slot = Path(player["script"]).stem, player["slot"]
    prefix = "TRDIRECT " if "direct" in player else "TRGEST "
    counts = Counter()
    last_order = {}
    actor_orders = quick_followups = 0
    with (logs / f"{stem}.{slot}.log").open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith(prefix):
                event = json.loads(line[len(prefix):])
                if event["t"] > 480000:
                    break
                if event["result"] and event["kind"] != "look":
                    counts[event["kind"]] += 1
                    if event["kind"] in {"move", "scout", "attack"}:
                        for actor in event["actors"]:
                            actor_orders += 1
                            if actor in last_order and event["t"] - last_order[actor] < 1000:
                                quick_followups += 1
                            last_order[actor] = event["t"]
    with (logs / "observer.0.log").open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("BENCH_OIL "):
                sample = json.loads(line[len("BENCH_OIL "):])
                if 480000 <= sample["t"] < 481000:
                    oil, = (p["completedOil"] for p in sample["players"] if p["slot"] == slot)
                    p, = (p for p in frame["playerData"] if p["index"] == slot)
                    return {"orders": sum(counts.values()), "by_kind": dict(counts), "oil": oil,
                            "actor_orders": actor_orders, "quick_followups": quick_followups,
                            "built": p["droidsBuilt"], "lost": p["droidsLost"], "units": p["droids"]}
    raise ValueError("Missing eight-minute observer sample")


def verify(profile, packages):
    config = json.loads((profile / "tests/duel.json").read_bytes())
    if not any(config["challenge"] == json.loads(path.read_bytes())["challenge"] for path in MAPS):
        raise ValueError("Different maps or rules")
    mods = sorted((profile / "mods/4.7.0/autoload").glob("*.wz"))
    if {p.name: runner.checksum(p) for p in mods} != packages:
        raise ValueError("Unexpected AI packages")
    if runner.checksum(profile / "tests/observer.js") != runner.checksum(runner.HERE / "observer.js"):
        raise ValueError("Unexpected observer")
    match = runner.read_result(profile, config, mods)
    names = [NAMES[p["script"]] for p in match["players"]]
    if set(names) != set(NAMES.values()) or any(config[f"player_{i}"]["difficulty"] != "Medium" for i in [1, 2]):
        raise ValueError("Expected normal and UNLEASHED on Medium")
    key = (config["challenge"]["map"], *names, match["players"][0]["position"])
    row = record(key, match)
    check_game(key, row)
    if row["seconds"] >= 481:
        log, = (profile / "logs").glob("gamelog_*.log")
        with log.open(encoding="utf-8") as stream:
            samples = (json.loads(line[len("__REPORT__"):-len("__ENDREPORT__")])
                       for line in map(str.strip, stream)
                       if line.startswith("__REPORT__") and line.endswith("__ENDREPORT__"))
            frame, = (s for s in samples if 480000 <= s["gameTime"] < 481000)
        for p, original in zip(row["players"], match["players"]):
            p["opening_8m"] = opening(profile, original, frame)
    row["seed"] = seed(profile, packages)
    row["unleashed_score"] = row["score"] if names[0] == "UNLEASHED" else 1 - row["score"]
    return row


def summary(games):
    scores = Counter(row["unleashed_score"] for row in games)
    return dict(games=len(games), wins=scores[1], draws=scores[0.5], losses=scores[0],
                points=scores[1] + scores[0.5]/2, score_rate=mean(row["unleashed_score"] for row in games))


def score(batches, variant=None):
    packages = {name: runner.checksum(variant if key == "UNLEASHED" and variant else ROOT / "dist" / name)
                for key, name in PACKAGES.items()}
    games, seen = [], set()
    duplicates = 0
    engine = None
    for batch in batches:
        data = json.loads((batch / "summary.json").read_bytes())
        engine = engine or data["engine_sha256"]
        if data["engine_sha256"] != engine or data["packages"] != packages:
            raise ValueError("Mismatched engine or build")
        matches = sorted(data["matches"], key=lambda match: match["game"])
        if [m["game"] for m in matches] != list(range(1, data["games_requested"] + 1)) or len(matches)%2:
            raise ValueError("Incomplete series")
        for idx in range(0, len(matches), 2):
            pair = [verify(batch / m["profile"], packages) for m in matches[idx:idx+2]]
            if [r["leg"] for r in pair] != [1, 2] or len({(r["map"], r["left"]) for r in pair}) != 1:
                raise ValueError("Expected swapped starts")
            keys = {(r["map"], r["left"], r["leg"], r["seed"]) for r in pair}
            if keys & seen:
                duplicates += 1
                continue
            seen.update(keys)
            games.extend(pair)
    return {"engine_sha256": engine, "packages": packages, "difficulty": "Medium", "limit_minutes": 30,
            "excluded_pairs_with_duplicate_seed_and_fixture": duplicates, "unleashed": summary(games),
            "by_map": {level: summary([g for g in games if g["map"] == level])
                       for level in sorted({g["map"] for g in games})}, "games": games}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batches", nargs="+", type=Path, help="run_matches.py directories with summary.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--package", type=Path, help="Verify against a frozen UNLEASHED archive")
    args = parser.parse_args()
    result = score(args.batches, args.package)
    runner.write_json(args.output, result)
    print(result["unleashed"], result["by_map"])
