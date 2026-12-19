"""Recompute the TRAGEDY match totals and Linux league estimates with the project scorer."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from run_elo import check_game, game_key, reuse_stock, roster, schedule, standings


def require(condition, message):
    if not condition:
        raise ValueError(message)


def table(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_baseline():
    reference = json.loads((HERE / "reference.json").read_bytes())
    settings, bots = reference["settings"], roster()
    require(settings["bots"] == bots and settings["difficulty"] == "Medium", "Unexpected roster")
    require(settings["limit_minutes"] == 30 and settings["version"] == "4.7.0", "Unexpected game")
    order = [key for key, _ in schedule(bots)]
    require(order == [game_key(g) for g in reference["games"]], "Reference fixtures")
    for key, game in zip(order, reference["games"]):
        check_game(key, game)
    frozen = reuse_stock(reference, settings, order)
    require(len(frozen) == 84, "Expected 84 stock games")
    require(standings(bots, reference["games"]) == reference["ratings"], "Reference Elo")
    return reference, order, frozen


def read_games(order, index):
    valid = {key for key in order if key[1] == "TRAGEDY"}
    batches, subjects, digests = defaultdict(dict), {}, set()
    outcomes, seeds = defaultdict(Counter), set()
    inputs = 0
    for row in table("matches.csv"):
        build, name, rep = row["build"], row["batch"], int(row["rep"])
        require(build in index and subjects.setdefault(name, build) == build, f"Mixed batch {name}")
        batch = batches[name, rep]
        leg = int(row["position"])
        key = row["map"], "TRAGEDY", row["opponent"], leg
        require(key in valid and key not in batch, f"Duplicate or invalid fixture {key}")
        digest = row["game_log_sha256"]
        require(digest not in digests and len(bytes.fromhex(digest)) == 32, "Duplicate or invalid log")
        digests.add(digest)
        require(len(bytes.fromhex(row["inputs_sha256"])) == 32, "Invalid input digest")
        seed = (name, key, int(row["seed"]))
        require(seed not in seeds, f"Repeated fixture seed in {name}")
        seeds.add(seed)
        audit = {"peak_second": int(row["peak_1s"]), "peak_minute": int(row["peak_60s"])}
        inputs += int(row["inputs"])
        require(0 < audit["peak_second"] <= audit["peak_minute"] <= int(row["inputs"]), "Input counts")
        points = float(row["points"])
        game = {"map": key[0], "left": key[1], "right": key[2], "leg": leg,
                "score": points, "status": row["result"], "seconds": float(row["seconds"]),
                "players": [{"position": leg, "outcome": row["us"], "audit": audit},
                            {"position": 3-leg, "outcome": row["them"]}]}
        check_game(key, game)
        batch[key] = game
        outcomes[build][points] += 1
    for build, entry in index.items():
        scores = outcomes[build]
        require(len(bytes.fromhex(entry["sha256"])) == 32, f"Invalid archive digest for {build}")
        require(sum(scores.values()) == int(entry["games"]), f"Count for {build}")
        require(scores[1] + scores[0.5]/2 == float(entry["points"]), f"Points for {build}")
        for column, score in (("wins", 1), ("draws", 0.5), ("losses", 0)):
            require(scores[score] == int(entry[column]), f"{column} for {build}")
    for (name, rep), batch in batches.items():
        require({(*key[:3], 3-key[3]) for key in batch} == set(batch), f"Unbalanced {name}/{rep}")
    return batches, subjects, inputs


def calculate():
    reference, order, frozen = read_baseline()
    entries = table("candidates.csv")
    index = {row["build"]: row for row in entries}
    require(len(index) == len(entries), "Repeated build name")
    require(index["origin"]["sha256"] == reference["tragedy_sha256"], "Wrong reference package")
    games, subjects, inputs = read_games(order, index)
    estimates = defaultdict(list)
    for (name, rep), batch in sorted(games.items()):
        if len(batch) != 28:
            continue
        fixture = {**frozen, **batch}
        ranking = standings(roster(), [fixture[k] for k in order])
        points = sum(g["score"] for g in batch.values())
        estimates[name].append((rep, points, ranking["TRAGEDY"]["elo"]))
    require(estimates["origin-panel"] == [(1, reference["ratings"]["TRAGEDY"]["points"],
                                            reference["ratings"]["TRAGEDY"]["elo"])], "Base fit")
    print(f"{len(entries)} builds, {sum(map(len, games.values()))} games, {inputs} inputs")
    print("Each estimate fits one balanced round plus the same 84 stock games.")
    for name in sorted(estimates):
        rows = estimates[name]
        rating = mean(row[2] for row in rows)
        points = sum(row[1] for row in rows)
        print(f"{name:28} {subjects[name]:18} {points:6.1f}/{28*len(rows)}   {rating:7.2f} Elo")
        if name.endswith("-new") and name[:-4]+"-old" in estimates:
            prior = estimates[name[:-4]+"-old"]
            require([v[0] for v in rows] == [v[0] for v in prior], f"Repetitions for {name}")
            deltas = [new[2]-old[2] for new, old in zip(rows, prior)]
            print(f"  paired Elo change {mean(deltas):+.2f}, " + ", ".join(f"{d:+.1f}" for d in deltas))
    return estimates


if __name__ == "__main__":
    calculate()
