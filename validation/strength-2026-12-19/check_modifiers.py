"""Reconcile the controlled input tests with the paired log prefixes and superseded plans."""
from collections import Counter
import json

from verify import HERE, require


def read(name):
    return json.loads((HERE / (name+".json")).read_bytes())


def fixture(samples, plan):
    pairs = [("entry", "ground"), ("berth", "harbor"), ("excise", "levy"),
             ("profit", "yield"), ("jetty", "jetty2"), ("atlas", "atlas2"), ("sieve", "sieve2")]
    require(set(samples) == {b for pair in pairs for b in pair}, "Archive coverage")
    for first, second in pairs:
        for i, key in enumerate((first, second)):
            row = samples[key]
            if key in plan["archives"]:
                require(row["archive"] == plan["archives"][key], "Registered version")
            for kind, details in row["trial"].items():
                require(len(details["completed"]) == len(set(details["completed"])) == 2, "Two commands")
                gestures = details["gestures"]
                require([g["action"] for g in gestures if g["step"] == "command"] == [1, 2], "Actions")
                if kind == "priority":
                    require(details["completed"][0] == ("older" if i else "younger"), "Tie order")
                    continue
                require(kind in ("normal", "ground", "air", "mixed"), "Scenario")
                second_steps = [g["step"] for g in gestures if g["action"] == 2]
                expected = ["alt", "command"] if i and kind != "normal" else ["command"]
                require(second_steps == expected and len(second_steps) == details["repeat"], "Input price")
                calls = [[10, "MOVE" if kind == "normal" else "SCOUT"]]
                if kind == "mixed":
                    calls.append([11, "PATROL" if i else "SCOUT"])
                if kind == "air" and i:
                    calls[0][1] = "PATROL"
                require(details["orders"] == calls*2, "Wrong command adapter")
            require(set(row["trial"]) == {"normal", "ground", "air", "mixed", "priority"}, "Missing case")
    return len(pairs)


def prefixes(sample, plan):
    actual, sums, digests = set(), Counter(), set()
    for r in sample["records"]:
        key, index, digest = r["arm"], r["fixture"], r["sha"]
        require(digest not in digests and len(bytes.fromhex(digest)) == 32, "Duplicate prefix")
        require(r["prefix"] > 0 and (key, index) not in actual, "Invalid prefix")
        actual.add((key, index))
        digests.add(digest)
        counts = Counter(r["counts"])
        require(all(type(v) is int and v >= 0 for v in counts.values()), "Negative cost")
        require(counts["alt"] >= counts["scouts"], "Missing modifier")
        require(counts["scouts"]+counts["alt"]+2*counts["purchases"] <= counts["inputs"], "Input budget")
        require(counts["partial"] <= counts["groups"] and counts["new_recipient"] <=
                min(counts["groups"], counts["scouts"]), "Group counts")
        for field in ("missing", "duplicate", "stale", "changed_actor", "downgrade"):
            require(counts[field] == counts["scouts"], "Incomplete counterexamples")
        sums.update(counts)
    require(actual == {(arm, i) for arm in plan["archives"] for i in range(1, 9)}, "Wrong sample")
    require(sums == sample["totals"], "Aggregate prefix counts")
    experiments = sample["experiments"]
    # Reader at 752d160, before the tab audit. A checkout of the current
    # source contains the next version, checked separately by check_pages.py.
    require(experiments["after_sha256"] ==
            "bc16bc6ea260d75a8639771efc5f23ae0f92dc1d205a4b9a1b36e5348c7d125f", "Reader at 752d160")
    expected = {key: sums[key] for key in ("missing", "duplicate", "changed_actor", "new_recipient",
                                           "stale", "downgrade")}
    require(experiments["attempts"] == experiments["after_rejected"] == expected, "Counterexample count")
    require(experiments["before_rejected"] == {"changed_actor": sums["scouts"]}, "Earlier checks")
    return len(actual), sums["inputs"], sum(expected.values())


def superseded(document):
    completed, interrupted, digests = 0, 0, set()
    require(set(document["batches"]) == {"strict104", "ledger103", "strict-direct", "strict-extra"},
            "Missing superseded comparison")
    for batch in document["batches"].values():
        interrupted += batch["interrupted"]
        for run in batch["runs"].values():
            require(run["completed"] == len(run["records"]) < run["planned"], "Wrong completion count")
            completed += run["completed"]
            require(len({r["game"] for r in run["records"]}) == run["completed"], "Duplicate game")
            for r in run["records"]:
                require(r["match"] not in digests and len(bytes.fromhex(r["match"])) == 32, "Repeated log")
                digests.add(r["match"])
    return completed, interrupted


def check_traffic(plan):
    recorded = read("traffic119")["records"]
    versions = read("scout-functional")["runs"]
    require([item["build"] for item in versions] == ["origin", "harbor", "levy"], "Native cases")
    require([item["passes"] for item in versions] == [13, 14, 14], "Case count")
    for item in versions[1:]:
        name, cases = item["build"], item["results"]
        expected = plan["archives"][name]
        require(len(cases) == item["passes"] and item["sha256"] == expected, "Native package")
        require(cases["savegame"]["premature_repeat_orders"] == 0, "Restored input queue")
        scenes = ("ground", "vtol", "satellite", "blip", "ecm", "derrick")
        require(sum(len(cases[scene]["samples"]) for scene in scenes) == 24, "Visibility sample count")
        original, fresh = recorded[name], cases["traffic"]
        require(original["releasePackageSHA256"] == fresh["releasePackageSHA256"] == expected, "Archive")
        require(original["inputs"] == fresh["inputs"], "Replayed inputs")
        evidence = original["evidence"].copy()
        for key in ("source_inputs", "source_observer"):
            require(len(bytes.fromhex(evidence.pop(key))) == 32, "Replayed source")
        require(evidence == fresh["evidence"], "Replayed observations")
        require(evidence["altInputs"] == 1 and evidence["selectionAndOrderInputs"] == 14, "Alt step")
        require(evidence["vehicles"] == 12 and evidence["orderMs"] == 4702
                and evidence["allEightTilesAwayMs"] == 21602, "Traffic timing")


def check():
    plan = read("full116-plan")
    check_traffic(plan)
    n = fixture(read("alt117")["results"], plan)
    games, inputs, anomalies = prefixes(read("paired117"), plan)
    omitted, stopped = superseded(read("superseded115"))
    print(f"{n} paired control fixtures, {games} prefixes, {inputs} inputs, {anomalies} mutations")
    print(f"Superseded comparisons excluded in full. {omitted} completed and {stopped} interrupted.")


if __name__ == "__main__":
    check()
