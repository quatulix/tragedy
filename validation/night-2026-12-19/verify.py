"""Replay each full Windows rating and summarize independent 28-game leagues."""

from collections import defaultdict
from pathlib import Path
import csv
import json
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from elo_reference import load_reference, published_league, subject_digest


def verified():
    ref = load_reference()
    plan = json.loads((HERE / "confirmation.json").read_bytes())
    history = json.loads((HERE.parent / "elo-history.json").read_bytes())["benchmarks"]
    index = {p["subject_digest"]: p for p in history if "subject_digest" in p}
    seen = set()
    hashes = {name: plan[name] for name in ("control", "reload")}
    order = {}
    groups = defaultdict(list)
    for path in sorted(HERE.glob("*.json")):
        m = re.fullmatch(r"([a-z]+)([0-9]+)", path.stem)
        if not m:
            continue
        data = json.loads(path.read_bytes())
        key, number = m.group(1), int(m.group(2))
        package = data["tragedy_sha256"]
        if hashes.setdefault(key, package) != package:
            raise ValueError(f"{key} mixes different builds")
        if data["settings"]["engine_sha256"] != ref["engines"]["Windows"] or ref["sha256"] != plan["reference"]:
            raise ValueError(f"Different engine in {path.name}")
        games = data["games"]
        tag = subject_digest(games)
        if tag in seen or index[tag]["sha256"] != package:
            raise ValueError(f"Duplicate evidence or incorrect build in {path.name}")
        seen.add(tag)
        if path.stem in plan["order"]:
            order[index[tag]["timestamp"]] = path.stem
        rebuilt = published_league(data["settings"], data["date"], package, games, ref)
        if rebuilt != data:
            raise ValueError(f"Unable to reproduce {path.name}")
        for name, rating in data["ratings"].items():
            if abs(index[tag]["ratings"][name] - rating["elo"]) > 1e-8:
                raise ValueError(f"Rating mismatch for {name} in {path.name}")
        groups[key].append((number, data))
    if [order[k] for k in sorted(order)] != plan["order"][:len(order)]:
        raise ValueError("Unexpected confirmation order")
    for name, rows in groups.items():
        if sorted(i for i, _ in rows) != list(range(1, len(rows) + 1)):
            raise ValueError(f"Missing league in {name}")
    return {key: [d for _, d in sorted(rows)] for key, rows in groups.items()}


def summary(leagues):
    games = [g for d in leagues for g in d["games"]]
    ratings = [d["ratings"]["TRAGEDY"] for d in leagues]
    checks = [g["players"][0]["audit"] for g in games]
    return {
        "games": len(games),
        "points": sum(g["score"] for g in games),
        "elo": mean(r["elo"] for r in ratings),
        "wins": sum(r["wins"] for r in ratings),
        "draws": sum(r["draws"] for r in ratings),
        "losses": sum(r["losses"] for r in ratings),
        "maps": {m: sum(g["score"] for g in games if g["map"] == m) for m in ("Gamma", "Monocot")},
        "positions": [sum(g["score"] for g in games if g["leg"] == i) for i in (1, 2)],
        "inputs_per_minute": mean(g["players"][0]["audit"]["gestures"] * 60 / g["seconds"] for g in games),
        "peak_second": max(a["peak_second"] for a in checks),
        "peak_minute": max(a["peak_minute"] for a in checks),
    }


def check_audit(groups):
    expected = {
        (f"{name}{i}", g["map"], g["right"], g["leg"]): g["score"]
        for name, leagues in groups.items() for i, league in enumerate(leagues, 1)
        for g in league["games"]
    }
    seen = set()
    times = defaultdict(list)
    with (HERE / "audit.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["league"], row["map"], row["opponent"], int(row["position"]))
            log = row["game_sha256"]
            if log in seen or expected.pop(key, None) != float(row["score"]):
                raise ValueError(f"Unexpected or duplicate evidence for {key}")
            seen.add(log)
            if any(len(bytes.fromhex(s)) != 32 for s in (log, row["journal_sha256"])):
                raise ValueError(f"Bad digest for {key}")
            if row["damage02_order_ms"]:
                times[row["league"]].append(int(row["damage02_order_ms"]) / 1000)
    if expected:
        raise ValueError("Missing audit entries")
    return times


def compare(groups, times, first, last):
    """Keep two starts together when describing sensitivity to the opponent mix."""
    samples = [groups[k][first - 1:last] for k in ("control", "reload")]
    if any(len(rows) != last - first + 1 for rows in samples):
        raise ValueError("Missing comparison rounds")
    print(f"Rounds {first} to {last}")
    for name, leagues in zip(("control", "reload"), samples):
        seconds = [v for i in range(first, last + 1) for v in times[f"{name}{i}"]]
        print(name, json.dumps(summary(leagues)), "MG II", len(seconds), mean(seconds))
    games = [[g for d in rows for g in d["games"]] for rows in samples]
    for opponent in sorted({g["right"] for g in games[0]}):
        left, right = [sum(g["score"] for g in rows if g["right"] != opponent) for rows in games]
        print(f"Excluding {opponent}: {right - left:+g} points")


if __name__ == "__main__":
    groups = verified()
    times = check_audit(groups)
    for key, leagues in groups.items():
        print(key, json.dumps(summary(leagues)))
    compare(groups, times, 6, 11)
    compare(groups, times, 1, min(len(groups["control"]), len(groups["reload"])))
