"""Recompute the reserved FishNets evaluation from all three frozen packages."""
from collections import Counter
import json
from pathlib import Path
import random
from statistics import mean

from verify import HERE, check_game, require, table


def interval(blocks):
    rng = random.Random(59040)
    samples = sorted(100*sum(rng.choices(blocks, k=len(blocks))) / len(blocks)
                     for _ in range(20000))
    return [round(samples[500], 3), round(samples[19499], 3)]


def compare(games, left, right, rounds):
    gaps = []
    matched = []
    for r in range(1, rounds + 1):
        diff = []
        for pos in (1, 2):
            a, b = [games[name, r, pos] for name in (left, right)]
            gain = b["score"] - a["score"]
            diff.append(gain)
            if a["seed"] == b["seed"]:
                matched.append(gain)
        gaps.append(mean(diff))
    return {"previous": left, "candidate": right, "pairs": rounds,
            "points_delta": 2*sum(gaps), "percentage_points": round(100*mean(gaps), 3),
            "paired_95_percentage_points": interval(gaps),
            "same_seed_games": len(matched),
            "same_seed_points_delta": sum(matched) if matched else None}


def description(rows):
    g = Counter(r["score"] for r in rows)
    return {"games": len(rows), "wdl": [g[1], g[0.5], g[0]],
            "points": sum(r["score"] for r in rows),
            "timeouts": sum(r["status"] == "game_timeout" for r in rows),
            "inputs_per_minute": round(sum(r["players"][0]["audit"]["gestures"] for r in rows)
                                      * 60/sum(r["seconds"] for r in rows), 3)}


def summarize(data, plan, packages):
    require(plan["map"] == "Sk-FishNets" and plan["opponent"] == "NullBot", "Pairing changed")
    require(plan["rounds"] == 20 and plan["total"] == 120, "Unexpected test size")
    require(set(plan["builds"]) == {"origin", "fixed", "quay"}, "Unexpected subject")
    games, checks, scenarios, identities = {}, set(), {}, set()
    for r in data["games"]:
        name, rep, pos = r["build"], r["round"], r["leg"]
        key = name, rep, pos
        require(1 <= rep <= 20 and pos in (1, 2) and key not in games, "Repeated or invalid fixture")
        require(r["game"] == 2*(rep-1) + pos, "Unexpected ordering")
        require(r["sha256"] == plan["builds"][name]["sha256"] == packages[name], "Package changed")
        check_game((plan["map"], "TRAGEDY", plan["opponent"], pos), r)
        require(r["players"][0]["audit"]["gestures"] > 0, "Empty input journal")
        for digest in (r["inputs"], r["report"]):
            require(len(bytes.fromhex(digest)) == 32 and digest not in checks, "Duplicated logs")
            checks.add(digest)
        scenario = (plan["builds"][name]["script"], pos)
        require(scenarios.setdefault(scenario, r["config"]) == r["config"], "Changed configuration")
        identity = (name, pos, r["seed"])
        require(identity not in identities, "Duplicate seed for same position")
        identities.add(identity)
        games[key] = r
    require(len(games) == plan["total"], "Missing games")
    by_build = {}
    for build in plan["builds"]:
        rows = [r for (name, rep, pos), r in games.items() if name == build]
        by_build[build] = {"all": description(rows)}
        for p in (1, 2):
            by_build[build][f"position {p}"] = description([r for r in rows if r["leg"] == p])
    differences = [compare(games, base, "quay", plan["rounds"]) for base in ("fixed", "origin")]
    return {"results": by_build, "comparisons": differences,
            "unscored_technical_failures": len(data["failed_attempts"])}


if __name__ == "__main__":
    p = json.loads((HERE / "fish59-plan.json").read_bytes())
    recording = json.loads((HERE / "fish59.json").read_bytes())
    reference = json.loads((HERE / "reference.json").read_bytes())["settings"]
    require(reference["engine_sha256"] == p["engine"], "Executable differs from league")
    require(reference["observer_sha256"] == p["observer"], "Observer differs from league")
    index = {r["build"]: r["sha256"] for r in table("candidates.csv")}
    # SHA-256 of dist/TRAGEDY-Fixed.wz in the announced commit 5222b7c.
    index["fixed"] = "e1afe35dfd678c11ad1da807dbfc96782a8bc39cb4d103adbebd1b5449fdf065"
    answer = summarize(recording, p, index)
    require(answer == recording["summary"], "Printed result differs from the ledger")
    print(json.dumps(answer, indent=2))
