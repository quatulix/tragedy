"""Recompute the page bounds, exclusions, archive and input-audit checks."""
from collections import Counter
import hashlib
import json
from verify import HERE, ROOT, require


def read(key):
    return json.loads((HERE / (key+".json")).read_bytes())


def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


def exclusions():
    removed = read("superseded144")["batches"]
    require(set(removed) == {"full116", "compass119", "outlets120", "estuary134",
                             "full-direct", "full-extra", "combat124"}, "Missing schedule")
    seen, index, stopped = set(), {}, 0
    for series in removed.values():
        stopped += series["interrupted"]
        for name, run in series["runs"].items():
            require(run["completed"] == len(run["records"]) < run["planned"], "Wrong count")
            require(len(bytes.fromhex(run["plan"])) == 32, "Invalid schedule digest")
            for r in run["records"]:
                key = name, r["game"]
                require(key not in index and 0 < r["game"] <= run["planned"], "Repeated fixture")
                require(r["match"] not in seen and len(bytes.fromhex(r["match"])) == 32,
                        "Repeated or invalid native log")
                index[key] = r["match"]
                seen.add(r["match"])
    return index, stopped


def lower_bound(index):
    tree = json.loads((ROOT / "research/upstream/4.7.0/data/mp/stats/research.json").read_bytes())
    icons = ["DROIDTECH", "WEAPONTECH", "COMPUTERTECH", "POWERTECH", "SYSTEMTECH",
             "STRUCTURETECH", "CYBORGTECH", "DEFENCE"]

    def order(name):
        return icons.index(tree[name]["iconID"].removeprefix("IMAGE_RES_")), name

    candidates = {k: set(v["requiredResearch"]) for k, v in tree.items() if v.get("requiredResearch")
                  and not v.get("disabledWhen") and not v.get("requiredStructures")}
    raw = read("research149")["batches"]
    summaries = read("sample143")["batches"]
    require(set(raw) == set(summaries) == {"full116-"+s for s in ("ground", "harbor", "levy")},
            "Incomplete comparison")
    tested, affected, totals = set(), 0, Counter()
    for arm, batch in raw.items():
        local, hits = Counter(), 0
        for g in batch["games"]:
            key = arm, g["game"]
            require(g["batch"] == arm and key not in tested and g["sha"] == index[key], "Unknown game")
            tested.add(key)
            finished = dict(g.pop("completed"))
            seen, events, previous = set(), [], -1
            orders = g.pop("orders")
            for topic, start, clicked in orders:
                require(previous < start < clicked <= round(1000*g["time"]), "Invalid order times")
                previous = clicked
                done = {item for item, moment in finished.items() if moment < start}
                prior = sorted((k for k, deps in candidates.items() if k not in done and k not in seen
                                and order(k) < order(topic) and deps <= done), key=order)
                if len(prior) >= 12:
                    events.append((start, topic, prior))
                seen.add(topic)
            require(len(g["events"]) == len(events), "Incorrect page count")
            for recorded, (stamp, topic, prior) in zip(g["events"], events):
                require((recorded["t"], recorded["topic"], recorded["predecessors"]) ==
                        (stamp, topic, prior), "Earlier options differ")
                require(recorded["n"] == len(prior) and recorded["steps"][-2:] == ["panel", "command"],
                        "Unexpected page event")
            counts = Counter(started=len(orders), after_first=len(events))
            require(counts == Counter(g["counts"]), "Game totals")
            hits += int(bool(events))
            local.update(counts)
        require(batch == summaries[arm] and local == batch["counts"] and hits == batch["affected"],
                "Input summary")
        affected += hits
        totals.update(local)
    return len(tested), affected, totals


def prefixes(plan):
    data = read("paired148")
    actual, sums, digests = set(), Counter(), set()
    for r in data["records"]:
        key, h = (r["arm"], r["fixture"]), r["sha"]
        require(key not in actual and h not in digests and len(bytes.fromhex(h)) == 32, "Repeated sample")
        actual.add(key)
        digests.add(h)
        c = Counter(r["counts"])
        require(all(type(v) is int and v >= 0 for v in c.values()), "Invalid counts")
        require(c["pages"] >= c["purchases"] and c["filters"] == c["filter"] == 1, "Missing input")
        require(c["components"] >= c["component"] and c["components"] >= 4*c["designs"], "Design steps")
        require(c["alt"] >= c["scouts"] and c["partial"] <= c["groups"], "Order count")
        require(c["scouts"]+c["alt"]+c["components"]+c["pages"]+2*c["purchases"]+1 <= c["inputs"],
                "Input budget")
        for field in ("missing", "duplicated", "wrong", "downgrade"):
            require(c["purchases"] == c[field], "Incomplete counterexamples")
        sums.update(c)
    require(actual == {(arm, i) for arm in plan["archives"] for i in range(1, 9)}, "Wrong sample")
    require(sums == data["totals"], "Aggregate prefix counts")
    experiments = data["experiments"]
    require(experiments["after_sha256"] == digest(ROOT / "research/04-testing/audit_inputs.py"),
            "Wrong input reader")
    require(experiments["before_sha256"] == read("paired117")["experiments"]["after_sha256"],
            "Wrong earlier reader")
    expected = {key: sums[key] for key in ("missing", "duplicated", "wrong", "downgrade",
                                           "filter", "component")}
    require(experiments["attempts"] == experiments["after_rejected"] == expected, "Counterexample count")
    require(experiments["before_rejected"] == {}, "Earlier checks")
    return len(actual), sums["inputs"], sum(expected.values())


def check_native(plan):
    reports = read("tabs-functional")["runs"]
    require([r["build"] for r in reports] == ["harbor3", "levy3"], "Missing native cases")
    for run in reports:
        cases = run["results"]
        expected = plan["archives"][run["build"]]
        require(run["passes"] == len(cases) == 14 and run["sha256"] == expected, "Wrong release")
        require(cases["savegame"]["premature_repeat_orders"] == 0, "Restored input queue")
        scenes = ("ground", "vtol", "satellite", "blip", "ecm", "derrick")
        require(sum(len(cases[scene]["samples"]) for scene in scenes) == 24, "Visibility sample count")
        traffic = cases["traffic"]
        require(traffic["releasePackageSHA256"] == expected, "Traffic package")
        evidence = traffic["evidence"]
        require(evidence["altInputs"] == 1 and evidence["selectionAndOrderInputs"] == 14, "Alt step")
        require(evidence["vehicles"] == 12 and evidence["orderMs"] == 4702
                and evidence["allEightTilesAwayMs"] == 21602, "Traffic timing")


def check():
    plan = read("tabs146-plan")
    for module in ("motor", "orders"):
        path = ROOT / ("multiplay/skirmish/tragedy/"+module+".js")
        require(digest(path) == plan[module+"_sha256"], "Unexpected module")
    index, stopped = exclusions()
    games, affected, totals = lower_bound(index)
    print(f"Excluded {len(index)} finished and {stopped} interrupted matches")
    print(f"At least {totals['after_first']} of {totals['started']} orders in {affected}/{games} games")
    count, inputs, anomalies = prefixes(plan)
    print(f"{count} prefixes, {inputs} inputs, {anomalies} mutations")
    check_native(plan)
    print("Both sets of 14 native tests verified")


if __name__ == "__main__":
    check()
