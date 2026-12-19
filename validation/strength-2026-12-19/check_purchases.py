"""Reconcile per-attempt panel counts with the historical and current gesture journals."""
from collections import Counter, defaultdict
import json

from verify import HERE, require, table


def recorded(rows, ledger, required):
    """Match the counters to exactly the journal hashes of the requested batches."""
    by_log = {r["inputs_sha256"]: r for r in ledger if r["batch"] in required}
    require(len(by_log) == sum(r["batch"] in required for r in ledger), "Duplicate ledger digest")
    require(by_log and {r["batch"] for r in by_log.values()} == required, "Unknown or empty batch")
    for row in rows:
        digest = row["journal"]
        require(digest in by_log, "Unknown or repeated input journal")
        match = by_log.pop(digest)
        require(match["batch"] == row["batch"], "Different batch for journal")
        counts = {k: int(v) for k, v in row.items() if k not in ("batch", "journal")}
        require(all(0 <= v <= int(match["inputs"]) for v in counts.values()), "Implausible input cost")
        yield row["batch"], counts, match
    require(not by_log, "Missing input journals")


def historical():
    expected = {"quay-repeat-old", "quay-repeat-new"}
    stats = defaultdict(Counter)
    for batch, counts, match in recorded(table("reused_panels.csv"), table("matches.csv"), expected):
        for kind in ("build", "research", "produce"):
            require(counts[kind+"_without_panel"] <= counts[kind], "Reuse above attempts")
        require(counts["build_ok_without_panel"] <= counts["build_without_panel"], "Accepted retry")
        require(sum(counts[k] for k in ("build", "research", "produce")) <=
                int(match["accepted"]) + int(match["rejected"]), "More purchases than commands")
        stats[batch].update(counts)
        stats[batch].update(games=1, with_reuse=int(counts["build_without_panel"] > 0))
    return dict(stats)


def fresh(batches, *, duels=False):
    """Check all numbered journals for league play or both players of a duel."""
    stats = defaultdict(Counter)
    if duels:
        ledger = []
        for game in table("direct.csv"):
            for side in ("old", "new"):
                item = {field: game[side+"_"+field]
                        for field in ("inputs", "accepted", "rejected", "inputs_sha256")}
                ledger.append(dict(batch=game["batch"]+"-"+side, **item))
    else:
        ledger = table("matches.csv")
    rows = table("duel_purchases.csv" if duels else "purchases.csv")
    for batch, counts, match in recorded(rows, ledger, batches):
        cost = 0
        attempts = 0
        for kind in ("build", "research", "produce"):
            require(counts[kind] <= counts[kind+"_menus"], "Missing menu")
            require(counts[kind] <= counts[kind+"_pages"] <= counts[kind+"_menus"], "Purchase page")
            cost += counts[kind]+counts[kind+"_menus"]+counts[kind+"_pages"]
            attempts += counts[kind]
        require(counts["build"] <= counts["icons"] <= counts["build_pages"], "Construction icon")
        require(counts["filters"] <= 1, "Repeated filter")
        if counts["produce_pages"] or counts["build_pages"] or counts["component_pages"]:
            require(counts["filters"] == 1, "Missing filter")
        require(4*counts["designs"] <= counts["component_pages"], "Design pages")
        cost += counts["component_pages"]+counts["filters"]
        require(counts["rejected"] <= min(attempts, int(match["rejected"])), "Rejected commands")
        require(attempts-counts["rejected"] <= int(match["accepted"]), "Accepted commands")
        require(attempts-counts["rejected"]+counts["other_accepted"] == int(match["accepted"]),
                "Missing accepted command")
        require(counts["rejected"]+counts["other_rejected"] == int(match["rejected"]),
                "Missing rejected command")
        require(counts["other_accepted"]+counts["other_rejected"]+8*counts["designs"] <= counts["other_inputs"],
                "More non-purchase commands than remaining steps")
        require(counts["scouts"] <= counts["alt"], "Missing scout modifier")
        other = counts["other_accepted"]+counts["other_rejected"]
        require(counts["scouts"] <= other and counts["groups"] <= other, "Excess group orders")
        require(counts["partial"] <= min(counts["groups"], counts["other_rejected"]),
                "Excess partial group orders")
        require(cost+counts["icons"]+counts["other_inputs"]+counts["alt"] == int(match["inputs"]),
                "Unbalanced input count")
        stats[batch].update(counts)
        stats[batch].update(games=1)
    return dict(stats)


def transaction_sample():
    raw = json.loads((HERE / "receipts104.json").read_bytes())["records"]
    index = {r["journal"]: r for r in table("reused_panels.csv")}
    ledger = {r["inputs_sha256"]: r for r in table("matches.csv")}
    seen, pairs, total = set(), set(), Counter()
    require(len(raw) == 4, "Expected two completed pairs")
    for record in raw:
        previous = record["old"]
        source = previous["journal"]
        require(index[source]["batch"] == "quay-repeat-"+record["side"], "Wrong source")
        reference = ledger[source]
        fixture = [reference["map"], reference["opponent"], int(reference["position"])]
        require(fixture == record["fixture"] and int(reference["rep"]) == 1, "Changed pairing")
        for field in ("build", "build_without_panel", "research", "produce"):
            require(int(index[source][field]) == previous["costs"].get(field, 0), "Previous count")
        total.update(previous_attempts=int(index[source]["build"]),
                     previous_reuse=int(index[source]["build_without_panel"]))
        current = record["current"]
        journal = current["journal"]
        require(journal not in seen and journal not in index and len(bytes.fromhex(journal)) == 32,
                "Invalid new transaction log")
        seen.add(journal)
        pairs.add((record["side"], tuple(fixture)))
        if journal in ledger:
            require(ledger[journal]["batch"] == "strict104-"+record["side"] and
                    int(ledger[journal]["inputs"]) == current["inputs"], "Changed transaction log")
        commands = current["commands"]
        require(set(commands) == {"build", "produce", "research"}, "Purchase categories")
        require(all(type(n) is int and n > 0 for n in commands.values()), "Missing purchases")
        n = sum(commands.values())
        cases = ("missing menu", "wrong menu", "cancelled menu", "changed actor", "reused action",
                 "missing number")
        require(current["tests"] == {**dict.fromkeys(cases, n), "missing icon": commands["build"]},
                "Missing counterexamples")
        require(2*n + commands["build"] <= current["inputs"], "Transaction costs")
        total.update(purchases=n, builds=commands["build"], faults=sum(current["tests"].values()))
    require(pairs == {(side, key) for side in ("old", "new")
                      for key in (("Gamma", "Cobra", 2), ("Monocot", "SemperFi", 2))},
            "Incomplete sample")
    return total


def screen_schedule(order, size, experiment=None):
    """Match the registered opponent and map pairs even for short screens."""
    maps = {"Gamma": ("Cobra", "NullBot"), "Monocot": ("SemperFi", "BoneCrusher!")}
    if experiment == "ranks183":
        require(size == 8, "Formation schedule")
        maps = {level: ("Cobra", "SemperFi") for level in maps}
    opponents = {name for names in maps.values() for name in names}
    require(size in (8, 16, 28), "Invalid fixture count")
    result = {k for k in order if k[1] == "TRAGEDY" and
              (size == 28 or (size == 16 and k[2] in opponents) or
               (size == 8 and k[2] in maps.get(k[0], ())))}
    require(len(result) == size, "Registration disagrees with engine schedule")
    return result


def check_schedule(order, size, matches, experiment=None):
    require(set(matches) == screen_schedule(order, size, experiment), "Different or incomplete registered fixtures")


def registered():
    from check_duels import read_duels
    from verify import read_baseline, read_games

    plan = json.loads((HERE / "tabs146-plan.json").read_bytes())
    extra = json.loads((HERE / "tabs-extra-plan.json").read_bytes())
    require({k: plan["archives"][k] for k in ("origin3", "harbor3")} == extra["archives"], "Different registered packages")
    require(plan["rounds"] == 3 and extra["rounds"] == 2, "Changed repetitions")
    index = {row["build"]: row for row in table("candidates.csv")}
    for label, digest in plan["archives"].items():
        require(index[label]["sha256"] == digest, "Changed control package")
    _, order, _ = read_baseline()
    games, subjects, _ = read_games(order, index)
    leagues = {"tabs146-"+build: (build, 3, 28) for build in ("origin3", "harbor3", "levy3")}
    for experiment, candidate, n in (("field146", "bastion3", 16), ("optics147", "glint3", 8),
                                     ("accord190", "pincer", 28),
                                     ("survey195", "crisscross", 8),
                                     ("rescue197", "lifebuoy", 8),
                                     ("repeat207", "windmill", 16)):
        exploration = json.loads((HERE / (experiment+"-plan.json")).read_bytes())
        require(exploration["parent"] == "tabs146-plan.json" and exploration["games"] == n, "Screen")
        for arm, build in (("old", "harbor3"), ("new", candidate)):
            require(index[build]["sha256"] == exploration["archives"][build], "Exploratory archive")
            leagues[experiment+"-"+arm] = build, 1, n
    replication = json.loads((HERE / "survey195-plan.json").read_bytes())
    original = json.loads((HERE / "paths167-plan.json").read_bytes())
    require(replication["fixtures"] == original["fixtures"] and
            replication["archives"] == {k: original["archives"][k] for k in ("harbor3", "crisscross")},
            "Changed replication")
    rescue = json.loads((HERE / "rescue197-plan.json").read_bytes())
    require(rescue["fixtures"] == original["fixtures"] and rescue["rounds"] == 1 and
            set(rescue["archives"]) == {"harbor3", "lifebuoy"}, "Changed reinforcement schedule")
    repeat = json.loads((HERE / "repeat207-plan.json").read_bytes())
    original_start = json.loads((HERE / "starts173-plan.json").read_bytes())
    require(repeat["fixtures"] == original_start["fixtures"] and repeat["rounds"] == 1 and
            repeat["archives"] == {k: original_start["archives"][k] for k in ("harbor3", "windmill")},
            "Changed replication of the power generator experiment")
    for experiment, builds, n in (("refit165", ("harbor3", "rotation", "prospect"), 28),
                                  ("paths167", ("harbor3", "crisscross", "sextant"), 8),
                                  ("starts173", ("harbor3", "windmill", "livewire"), 16),
                                  ("ranks183", ("harbor3", "phalanx", "company"), 8)):
        screen = json.loads((HERE / (experiment+"-plan.json")).read_bytes())
        require(screen["parent"] == "tabs146-plan.json" and screen["games_per_arm_per_round"] == n and
                screen["rounds"] == 1 and set(screen["archives"]) == set(builds), "Exploratory screen")
        if experiment != "refit165":
            fixtures = screen_schedule(order, n, experiment)
            codes = {level[0]+foe[0]+str(seat) for level, _, foe, seat in fixtures}
            require(len(codes) == n == len(screen["fixtures"]) and codes == set(screen["fixtures"]),
                    "Changed exploratory schedule")
        for build, digest in screen["archives"].items():
            require(index[build]["sha256"] == digest, "Exploratory screen package")
            leagues[experiment+"-"+build] = build, 1, n
    for name, (build, n, size) in leagues.items():
        require(subjects.get(name) == build, "Missing or changed player")
        repeats = {rep for batch, rep in games if batch == name}
        require(repeats == set(range(1, n+1)), "Incomplete repetitions")
        for i in repeats:
            check_schedule(order, size, games[name, i], name.split("-", 1)[0])
    blocks, teams = read_duels(table("direct.csv"), set(index))
    duels = set()
    for name, key in (("tabs-direct", "ordinary"), ("tabs-extra", "extra")):
        require(teams.get(name) == ("origin3", "harbor3"), "Wrong head-to-head comparison")
        fixtures = blocks[name]
        require({f[1] for f in fixtures} == set(extra[key]), "Wrong duel maps")
        require(len(fixtures) == extra["games"][key] == 8*len(extra[key]), "Missing duel")
        duels.update([name+"-old", name+"-new"])
    supplement = json.loads((HERE / "tabs-rival-plan.json").read_bytes())
    name = supplement["name"]
    require(name == "tabs-rival" and teams.get(name) == ("harbor3", "levy3"), "Different economic duel")
    for key in ("ordinary", "positions", "slots", "rounds"):
        require(supplement[key] == extra[key], "Different supplementary setting")
    require(supplement["archives"] == {k: plan["archives"][k] for k in teams[name]}, "Economic duel packages")
    require({f[1] for f in blocks[name]} == set(extra["ordinary"]), "Economic duel boards")
    require(not supplement["extra"] and len(blocks[name]) == sum(supplement["games"].values()) == 16,
            "Incomplete economic duel")
    duels.update([name+"-old", name+"-new"])
    return set(leagues), duels


def check():
    print("Transaction sample", dict(transaction_sample()))
    league_batches, duel_batches = registered()
    for results in (historical(), fresh(league_batches), fresh(duel_batches, duels=True)):
        for key, counts in sorted(results.items()):
            print(key, dict(counts))


if __name__ == "__main__":
    check()
