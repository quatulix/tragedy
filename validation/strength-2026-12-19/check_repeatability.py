"""Recompute the equal-archive comparison separately from all league estimates."""
import json
from statistics import median

from verify import HERE, check_game, read_baseline, require, table


def summarize(rows):
    a = [r["games"][0] for r in rows]
    b = [r["games"][1] for r in rows]
    times = [r["first_change_ms"] / 1000 for r in rows if r["first_change_ms"] is not None]
    return {
        "n": len(rows),
        "identical_scores": sum(x["points"] == y["points"] for x, y in zip(a, b)),
        "identical_duration": sum(x["seconds"] == y["seconds"] for x, y in zip(a, b)),
        "identical_inputs": len(rows) - len(times),
        "median_change_s": median(times) if times else None,
        "points": [sum(g["points"] for g in arm) for arm in (a, b)],
    }


def check(doc):
    _, order, _ = read_baseline()
    registered = doc["plan"]
    require(registered["pairs"] == 16 and registered["arms"] == 2, "Control size")
    archives = {r["build"]: r["sha256"] for r in table("candidates.csv")}
    require(registered["sha256"] == archives["quay"], "Controls need the same released player")
    keep = {"NullBot", "Cobra", "BoneCrusher!", "SemperFi"}
    keys = sorted(k for k in order if k[1] == "TRAGEDY" and k[2] in keep)
    rows = doc["rows"]
    require([tuple(r["fixture"]) for r in rows] == keys and len(rows) == 16, "Control fixtures")
    excluded = {r["game_log_sha256"] for r in table("matches.csv")}
    controls = set()
    for r in rows:
        key = tuple(r["fixture"])
        pair = r["games"]
        require(len(pair) == 2, "Incomplete pair")
        for g in pair:
            require(g["profile"] not in excluded, "Control also counted in league")
            require(len(bytes.fromhex(g["profile"])) == len(bytes.fromhex(g["journal"])) == 32, "Digests")
            require(g["profile"] not in controls, "Duplicated game")
            controls.add(g["profile"])
            require(type(g["seed"]) is int and g["seed"] >= 0, "Replay seed")
            a = {"peak_second": g["second"], "peak_minute": g["minute"]}
            require(0 < g["second"] <= g["minute"] <= g["inputs"], "Input totals")
            game = {"map": key[0], "left": key[1], "right": key[2], "leg": key[3],
                    "players": [{"position": key[3], "outcome": g["us"], "audit": a},
                                {"position": 3 - key[3], "outcome": g["them"]}],
                    "score": g["points"], "seconds": g["seconds"], "status": g["status"]}
            check_game(key, game)
        x, y = pair
        require(r["shared_seed"] is (x["seed"] == y["seed"]), "Common-seed subset changed")
        n, t = r["same_prefix"], r["first_change_ms"]
        require(0 <= n <= min(g["inputs"] for g in pair), "Invalid common prefix")
        if t is None:
            require(n == x["inputs"] == y["inputs"], "Short identical trace")
        else:
            require(n < max(g["inputs"] for g in pair), "No differing gesture")
            require(x["journal"] != y["journal"], "Same journal, different gestures")
            require(0 < t <= max(g["seconds"] for g in pair) * 1000 + 1, "Change outside game")
    for title, group in (("all", rows), ("common", [r for r in rows if r["shared_seed"]])):
        stat = summarize(group)
        require(stat == doc[title], f"Incorrect {title} statistics")
        print(title, stat)


if __name__ == "__main__":
    check(json.loads((HERE / "mirror84-report.json").read_bytes()))
