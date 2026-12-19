"""Reconcile per-attempt panel counts with both versions of the gesture journal."""
from collections import Counter, defaultdict
import json

from verify import HERE, require, table


def recorded(rows, ledger, required):
    """Match the counters to exactly the journal hashes of the requested batches."""
    by_log = {r["inputs_sha256"]: r for r in ledger if r["batch"] in required}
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


def fresh(batches):
    stats = defaultdict(Counter)
    ledger = table("matches.csv")
    for batch, counts, match in recorded(table("purchases.csv"), ledger, batches):
        cost = 0
        attempts = 0
        for kind in ("build", "research", "produce"):
            require(counts[kind] <= counts[kind+"_menus"], "Missing menu")
            cost += counts[kind]+counts[kind+"_menus"]
            attempts += counts[kind]
        require(counts["build"] <= counts["icons"] <= counts["build_menus"], "Construction icon")
        require(counts["rejected"] <= min(attempts, int(match["rejected"])), "Rejected commands")
        require(attempts-counts["rejected"] <= int(match["accepted"]), "Accepted commands")
        require(cost + counts["icons"] <= int(match["inputs"]), "More steps than inputs")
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


if __name__ == "__main__":
    print("Transaction sample", dict(transaction_sample()))
    for key, counts in historical().items():
        print(key, dict(counts))
