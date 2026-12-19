"""Refit the archived Linux timeline and reproduce its SVG without modifying Windows history."""
import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

from check_reference import check_records
from verify import (HERE, check_game, game_key, read_baseline, read_games, require,
                    roster, standings, table)
from elo_timeline import COLORS, timeline


def read(name):
    return json.loads((HERE / name).read_bytes())


def extra_leagues(reference, order, stock, reports):
    """The independent field has fresh stock games. The post-release run reuses the reference."""
    independent = (HERE / "independent_league.json").read_bytes()
    check_records(independent)
    reports["fresh60", 1] = {r["digest"] for r in read("independent_proof.json")["records"]
                             if r["key"][1] == "TRAGEDY"}
    plan, proof = read("remote211-plan.json"), read("remote211-check.json")
    post = read("remote211.json")
    require(plan["main"] == proof["main"] and plan["engine"] == reference["settings"]["engine_sha256"],
            "Unexpected post-release environment")
    require(plan["archive"] == proof["package"] == post["tragedy_sha256"], "Post-release build")
    require(plan["reference"] == post["stock_source_sha256"] ==
            hashlib.sha256((HERE / "reference.json").read_bytes()).hexdigest(), "Stock reference")
    require(proof["rating"] == post["ratings"]["TRAGEDY"], "Post-release result")
    require(proof["games"] == plan["games"] == len(proof["trials"]) == 28, "Trial count")
    for trial in proof["trials"]:
        game = post["games"][trial["game"] - 1]
        require(game_key(game) == (trial["map"], "TRAGEDY", trial["enemy"], trial["start"])
                and game["score"] == trial["score"] and game["seconds"] == trial["seconds"],
                "Post-release fixture")
        require(all(trial[k] == v for k, v in game["players"][0]["audit"].items()), "Input audit")
        reports["remote211", 1].add(trial["report"])
    require(sum(t["gestures"] for t in proof["trials"]) == proof["gestures"], "Gesture total")
    result = {}
    for batch, data in [("fresh60", json.loads(independent)), ("remote211", post)]:
        require(data["settings"] == reference["settings"] and data["model"] == reference["model"],
                "Different rating conditions")
        require([game_key(g) for g in data["games"]] == order, "Different schedule")
        for key, game in zip(order, data["games"]):
            check_game(key, game)
            if batch == "remote211" and key in stock:
                require(game == stock[key], "Post-release stock mismatch")
        require(standings(roster(), data["games"]) == data["ratings"], "Full league standings")
        result[batch, 1] = data
    return result


def refit():
    history = read("elo-history-linux.json")
    reference, order, stock = read_baseline()
    require(all(history[k] == reference[k] for k in ("settings", "model")), "Timeline conditions")
    builds = {r["build"]: r for r in table("candidates.csv")}
    games, subjects, _ = read_games(order, builds)
    reports = defaultdict(set)
    current = {r["journal"] for r in table("purchases.csv")}
    controllers = defaultdict(set)
    for r in table("matches.csv"):
        key = r["batch"], int(r["rep"])
        reports[key].add(r["game_log_sha256"])
        controllers[key].add("current" if r["inputs_sha256"] in current else "historical")
    extra = extra_leagues(reference, order, stock, reports)
    controllers["remote211", 1].add("current")
    controllers["fresh60", 1].add("historical")
    eligible = {k for k, rows in games.items() if len({g[2] for g in rows}) >= 2}
    require(games.keys() - eligible == {("assist", 1)}, "Unexpected exclusions")
    remaining = eligible | extra.keys()
    points, summary = history["benchmarks"], table("elo-history-linux.csv")
    require(len(points) == len(summary) == len(remaining) == 230, "Benchmark count")
    used = set()
    previous = None
    for i, (p, row) in enumerate(zip(points, summary), 1):
        key = p["batch"], p["round"]
        require(key in remaining and controllers[key] == {p["controller"]}, f"Unexpected run {key}")
        remaining.remove(key)
        time = datetime.fromisoformat(p["timestamp"])
        require(time.tzinfo and (previous is None or time > previous), f"Order at {i}")
        previous = time
        if key in extra:
            league = extra[key]["games"]
            package = extra[key]["tragedy_sha256"]
        else:
            league = [*stock.values(), *games[key].values()]
            package = builds[subjects[key[0]]]["sha256"]
        require(package == p["sha256"] == builds[p["build"]]["sha256"], f"Build at {i}")
        require(set(p["reports"]) == reports[key] and len(reports[key]) == len(p["reports"]) == p["games"]
                and used.isdisjoint(reports[key]), f"Repeated or missing game at {i}")
        used.update(reports[key])
        require(p["kind"] == ("league" if len(league) == 112 else "estimate"), f"Type at {i}")
        fit = standings(roster(), league)
        require(all(abs(p["ratings"][bot] - values["elo"]) < 1e-8 for bot, values in fit.items()),
                f"Rating at {i}")
        require(all(fit["TRAGEDY"][k] == p[k] for k in ("games", "points")), f"Score at {i}")
        fields = ("timestamp", "batch", "build", "round", "controller", "kind", "games", "points", "sha256")
        expected = {"n": i, **{k: p[k] for k in fields}, **p["ratings"]}
        require(row == {k: str(v) for k, v in expected.items()}, f"CSV at {i}")
    require(len(used) == 3124 and not remaining, "Game count")
    return points, history["settings"]


def render(points, settings):
    """Keep the original timeline geometry and make the 230 observations legible."""
    svg = timeline(points, settings)
    svg = svg.replace("Arial, sans-serif", "Liberation Sans, Arial, sans-serif")
    svg = svg.replace("4.7.0   ·   Medium", "Linux 4.7.0   ·   Medium")
    for bot, color in COLORS.items():
        old, new = ("2.4", "0.94") if bot == "TRAGEDY" else ("1.8", "0.6")
        prefix = f'stroke="{color}" stroke-width="'
        svg = svg.replace(prefix + old + '" stroke-linejoin', prefix + new + '" stroke-linejoin')
    svg = svg.replace('r="4.4"', 'r="1.70"').replace('r="3.2"', 'r="1.03"')
    svg = svg.replace('stroke-width="2.5" data-kind', 'stroke-width="0.88" data-kind')
    svg = svg.replace('stroke-width="1.8" data-kind', 'stroke-width="0.58" data-kind')
    svg = svg.replace('stroke-width="9" stroke-linecap', 'stroke-width="8.5" stroke-linecap')
    index = next(i for i, p in enumerate(points) if p["controller"] == "current")
    require(all(p["controller"] == "current" for p in points[index:]), "Mixed input rules")
    x = 87 + (index - 0.5) * 798 / (len(points) - 1)
    marker = (f'<rect x="{x:.2f}" y="135" width="{893-x:.2f}" height="436" fill="#68d6fa" opacity="0.055"/>\n'
              f'<path d="M{x:.2f} 132v439" stroke="#91afc8" stroke-dasharray="4 4" stroke-width="1"/>\n'
              '<text x="892" y="118" font-size="13" fill="#afc3d6" font-weight="400" text-anchor="end">'
              f'Current input rules from #{index+1}</text>\n')
    svg = svg.replace('<g data-bot=', marker + '<g data-bot=', 1)
    return re.sub(r'(?<=>)([^<>]+?)(?=</text>)', lambda m: " ".join(m.group(1).split()), svg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, help="Also write a new copy of the reproduced chart")
    args = parser.parse_args()
    series, config = refit()
    output = render(series, config)
    require(output == (HERE / "elo-history-linux.svg").read_text(encoding="utf-8"), "SVG mismatch")
    if args.svg:
        with args.svg.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(output)
    print("Verified 230 benchmarks, 3124 TRAGEDY games, 1840 ratings, CSV and SVG.")
