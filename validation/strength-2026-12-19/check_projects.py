"""Reconcile both players' completed research against the stock event counts and prices."""
from collections import defaultdict
import hashlib
import json
from statistics import mean, median

from verify import ROOT, require, table


def check():
    data = (ROOT / "research/upstream/4.7.0/data/mp/stats/research.json").read_bytes()
    require(hashlib.sha256(data).hexdigest() == "40815905e0ce63468d6fd607fd9b8e318146693d1a797f3d612c1eb3f8fc1ba7",
            "Wrong research rules")
    stats = json.loads(data)
    games = {r["game_log_sha256"]: r for r in table("matches.csv")
             if r["batch"] in ("quay-repeat-old", "quay-repeat-new") and r["opponent"] in ("SemperFi", "Cobra")}
    require(len(games) == 48, "Research cohort")
    info = table("research_games.csv")
    require(len(info) == 48 and {r["game_log_sha256"] for r in info} == set(games), "Missing research game")
    directory = {int(r["trial"]): (r, games[r["game_log_sha256"]]) for r in info}
    require(sorted(directory) == list(range(1, 49)), "Trial numbers")
    events = defaultdict(dict)
    for project in table("projects.csv"):
        key = int(project["trial"]), int(project["side"])
        require(key[0] in directory and key[1] in (1, 2), "Unknown research subject")
        t = int(project["time_ms"])
        require(0 < t <= round(1000 * float(directory[key[0]][1]["seconds"])), "Research outside match")
        label = project["topic"]
        require(label in stats and label not in events[key], "Duplicate or unknown research")
        events[key][label] = t

    results = defaultdict(list)
    for i, (row, game) in directory.items():
        require(float(game["seconds"]) > 720, "Incomplete twelve-minute pair")
        for slot, character, prefix in ((1, "a", ""), (2, "b", "enemy_")):
            by_topic = events[i, slot]
            initial = int(row[character + "_start"])
            require(initial == 3 and initial + len(by_topic) == int(row[character + "_final"]), "Final count")
            count = sum(t <= 480002 for t in by_topic.values())
            require(count + initial == int(game[prefix + "research_8"]), "Eight-minute research count")
            cost = sum(stats[name].get("researchPoints", 0) for name, t in by_topic.items() if t <= 720002)
            require(cost == int(row[character + "_cost12"]), "Twelve-minute project cost")
            results[game["build"], slot].append((cost, by_topic))

    for (build, side), group in sorted(results.items()):
        require(len(group) == 24, "Unequal research samples")
        names = ["R-Sys-Sensor-Turret01", "R-Vehicle-Prop-Halftracks", "R-Wpn-MG-Damage03",
                 "R-Struc-Research-Module", "R-Struc-Research-Upgrade01", "R-Vehicle-Metals01"]
        print(f"{build}, side {side}, {len(group)} games. Mean completed research cost at 720 s",
              mean(cost for cost, _ in group))
        for name in names:
            times = [projects[name]/1000 for _, projects in group if name in projects]
            print(f"  {name:31}  {sum(t <= 720.002 for t in times):2} by 720 s, {len(times):2} by end,"
                  f" median among completions {round(median(times), 3) if times else 'n/a'} s")
    return results


if __name__ == "__main__":
    check()
