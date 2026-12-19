"""Recompute the non-scoring observations, separately from the league table."""
from collections import defaultdict
from statistics import mean

from verify import require, table


def formations():
    costs = {r["code"]: int(r["cost"]) for r in table("vehicles.csv")}
    pairs = defaultdict(list)
    results = defaultdict(list)
    for r in table("formations.csv"):
        key = r["drill"], r["variant"]
        pairs[key, r["round"]].append((int(r["test_slot"]), r["control"], r["test"], r["research"]))
        for side in ("control", "test"):
            units = r[side].split()
            cost = sum(costs[u] for u in units)
            require(cost == int(r[side+"_cost"]), "Vehicle costs do not add up")
            require(0 <= int(r[side+"_active"]) <= len(units), "Firing count")
            require(0 <= float(r[side+"_value"]) <= cost+.01, "Residual value")
        delta = float(r["test_value"])-float(r["control_value"])
        require(abs(delta-float(r["delta"])) <= .021, "Residual difference")
        require(0 < int(r["duration_ms"]) <= 100000, "Duration")
        results[key].append(delta)
    for pair in pairs.values():
        require(sorted(v[0] for v in pair) == [1, 2], "Missing side swap")
        require(pair[0][1:] == pair[1][1:], "Changed formation or upgrades in side swap")
    print("Drill     formation      tests   mean remaining value difference")
    for (tag, name), values in sorted(results.items()):
        print(f"{tag:10}{name:16}{len(values):4}{mean(values):10.2f}")


def defenses():
    pairs = defaultdict(list)
    margins = defaultdict(list)
    for r in table("defenses.csv"):
        n = int(r["attackers"])
        support = r["support"]
        require(support in ("2 vehicles", "GuardTower1", "PillBox1"), "Unknown support")
        vehicles = 7 if support == "2 vehicles" else 5
        a, b = [float(r[k+"_units_hp_pct"]) for k in ("defending", "attacking")]
        fort = float(r["building_hp_pct"])
        require(0 <= a <= 100*vehicles and 0 <= b <= 100*n, "Vehicle condition")
        require(0 <= fort <= (0 if vehicles == 7 else 100), "Building condition")
        require(int(r["attacking_cost"]) == n*55 and
                int(r["defending_cost"]) == (385 if vehicles == 7 else 375), "Cost")
        delta = float(r["remaining_margin"])
        require(abs(.55*(a-b)+fort-delta) <= .00501, "Residual difference")
        require(len(bytes.fromhex(r["log_sha256"])) == 32, "Invalid drill digest")
        pairs[r["drill"], n, support, r["rep"]].append(int(r["defender"]))
        margins[r["drill"], n, support].append(delta)
    for pair in pairs.values():
        require(sorted(pair) == [1, 2], "Missing defender swap")
    for key, values in sorted(margins.items()):
        print(*key, len(values), round(mean(values), 2))


def openings():
    tags = {r["build"] for r in table("candidates.csv")}
    trials, opponents = defaultdict(list), defaultdict(set)
    unique = set()
    for r in table("openings.csv"):
        key = r["batch"], r["build"]
        scenario = r["map"], r["opponent"], int(r["position"])
        require(r["build"] in tags, "Unknown build")
        require((key, scenario) not in unique, "Repeated opening")
        cutoff = 1000 * int(r["until_s"])
        require(cutoff <= int(r["sample_ms"]) < cutoff + 100, "Sample outside time window")
        exact = int(r["inputs"])
        sample = int(r["inputs_at_sample"])
        require(exact <= sample <= exact + 1 and sample <= int(r["journal_inputs"]), "Inconsistent input totals")
        unique.add((key, scenario))
        opponents[key].add(scenario)
        require(0 < int(r["peak_1s"]) <= 10 and 0 < int(r["peak_60s"]) <= 300, "Input cap")
        require(0 <= int(r["armed_halftrack_end"]) <= int(r["armed_end"]), "Army size")
        require(len(bytes.fromhex(r["log_sha256"])) == len(bytes.fromhex(r["observer_sha256"])) == 32,
                "Invalid opening digest")
        for value in ("first_factory_order", "first_research_order", "first_combat", "first_halftrack",
                      "first_twin", "first_light_cannon"):
            require(not r[value] or 0 <= float(r[value]) <= int(r["until_s"]), "Invalid event time")
        if r["tracked"]:
            require(0 <= int(r["departed_90s"]) <= int(r["tracked"]), "Invalid movement count")
        trials[key].append(r)
    print("Batch        version          n   end(s)   oil   armed   half-tracks   moved/tracked")
    common = {}
    for key, games in trials.items():
        name, build = key
        require(opponents[key] == common.setdefault(name, opponents[key]), "Opening scenarios differ")
        require(len({g["until_s"] for g in games}) == 1, "Opening length changed")
        oil, army, half = [mean(int(r[k]) for r in games) for k in ("oil_end", "armed_end", "armed_halftrack_end")]
        movement = ""
        if games[0]["tracked"]:
            moved, count = [sum(int(g[k]) for g in games) for k in ("departed_90s", "tracked")]
            movement = f"{moved}/{count}"
        print(f"{name:13}{build:16}{len(games):2}{games[0]['until_s']:>8}{oil:7.2f}{army:8.2f}{half:13.2f}{movement:>16}")


if __name__ == "__main__":
    formations()
    defenses()
    openings()
