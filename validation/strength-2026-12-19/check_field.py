"""Audit the non-scoring physical and simulated controls in this directory."""
from collections import defaultdict
from statistics import median

from verify import require, table


def rows(name):
    """Match the package to the experiment index before aggregating trials."""
    builds = {r["build"]: r["sha256"] for r in table("candidates.csv")}
    for row in table(name):
        require(builds[row["build"]] == row["archive"], "Package mismatch")
        require(len(bytes.fromhex(row["log"])) == 32, "Invalid journal digest")
        yield row


def stacks():
    trials = defaultdict(dict)
    for r in rows("stacks.csv"):
        n = int(r["n"])
        key = r["experiment"], r["build"]
        require(n not in trials[key], "Duplicate stack")
        moved = int(r["displaced"])
        require(0 <= moved <= n, "Count outside fixture")
        require(bool(r["eighty_pct_ms"]) == (moved * 5 >= n * 4), "Departure threshold")
        require(bool(r["first_ms"]) == bool(int(r["orders"])), "Order timestamp")
        if r["eighty_pct_ms"]:
            require(int(r["first_ms"]) <= int(r["eighty_pct_ms"]) <= 32102, "Departure time")
        trials[key][n] = moved, int(r["inputs"])
    for key, group in trials.items():
        require(set(group) == {6, 8, 12, 16}, "Incomplete stack sizes")
        print(*key, sum(x for x, _ in group.values()), "of", sum(group),
              "moved, inputs", sum(y for _, y in group.values()))


def recovery():
    trials = defaultdict(dict)
    for r in rows("recovery.csv"):
        key = int(r["side"]), int(r["site"])
        group = trials[r["build"]]
        require(key not in group, "Duplicate recovery")
        require(0 <= float(r["attacked_s"]) <= float(r["original_lost_s"]) <= 240, "Hit window")
        require(0 <= int(r["armed_by_oil"]) <= int(r["total_by_oil"]), "Local gun count")
        require(bool(r["first_armed_s"]) == bool(int(r["armed_by_oil"])), "Gun timing")
        require(int(r["armed_away"]) >= int(r["armed_by_oil"]), "Dispersed output")
        if r["first_armed_s"]:
            require(float(r["ready_s"]) <= float(r["first_armed_s"]) <= 240, "Factory readiness")
        group[key] = r
    for name, group in trials.items():
        require(set(group) == {(i, j) for i in [1, 2] for j in [0, 1]}, "Unbalanced recovery")
        fields = ["armed_by_oil", "armed_away", "survivors", "inputs"]
        print("recovery", name, {k: sum(int(r[k]) for r in group.values()) for k in fields})


def simulated():
    cases = defaultdict(dict)
    for r in table("movement_receipts.csv"):
        n = int(r["n"])
        group = cases[r["version"]]
        require(n not in group and int(r["delivered"]) == n, "Missing or duplicate move")
        group[n] = int(r["failed"]), int(r["retry_ms"])
    for name, group in cases.items():
        require(set(group) == {5, 6, 7}, "Incomplete recipient set")
        print("simulated", name, "recipients marked on failure", sum(x for x, _ in group.values()),
              "median retry in ms", median(y for _, y in group.values()))
    timings = defaultdict(dict)
    for r in table("site_selection.csv"):
        group = timings[int(r["tiles"])]
        require(len(bytes.fromhex(r["decisions"])) == 32, "Invalid site digest")
        require(r["seed"] not in group and int(r["queries"]) == 48, "Site sample")
        group[r["seed"]] = int(r["old_us"]), int(r["new_us"])
    for n, group in timings.items():
        require(len(group) == 7, "Insufficient timing repetitions")
        print("site selection", n, "tiles, median microseconds",
              median(t[0] for t in group.values()), median(t[1] for t in group.values()))


if __name__ == "__main__":
    stacks()
    recovery()
    simulated()
