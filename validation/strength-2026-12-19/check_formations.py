"""Reconcile paid gathering commands with native games and the isolated purchase totals."""
from collections import Counter, defaultdict
from verify import require, table


def verify(rows, games, purchases):
    native = {g["inputs_sha256"]: g for g in games if g["batch"].startswith("ranks183-")}
    receipts = {p["journal"]: p for p in purchases if p["batch"].startswith("ranks183-")}
    require(len(native) == len(receipts) == len(rows) == 24, "Formation schedule size")
    summary = defaultdict(Counter)
    for row in rows:
        digest, batch = row["journal"], row["batch"]
        require(digest in native and digest in receipts, "Unknown or repeated formation log")
        match, journal = native.pop(digest), receipts.pop(digest)
        require(match["batch"] == journal["batch"] == batch, "Different formation player")
        n = {k: int(v) for k, v in row.items() if k not in ("journal", "batch")}
        require(min(n.values()) >= 0, "Negative formation counter")
        require(n["success"] <= n["commands"] <= int(journal["scouts"]), "More orders than scouts")
        require(2*n["commands"] <= n["inputs"] <= int(match["inputs"]), "Formation order cost")
        require(n["unique"]+n["repeated"] == n["recipients"] >= n["success"], "Recipients")
        require(n["peak"] <= min(n["commands"], n["repeated"]+1), "Orders per vehicle")
        require(n["recipients"] <= n["peak"]*n["unique"], "Unreachable recipient total")
        require(n["first_wave_ms"] <= 1000*float(match["seconds"])+1000, "Late wave")
        if batch == "ranks183-harbor3":
            require(n["inputs"] == n["commands"] == n["recipients"] == 0, "Wrong controller")
        group = summary[batch]
        peak = max(group["peak"], n.pop("peak"))
        first = n.pop("first_wave_ms")
        group.update(n)
        group.update(games=1, with_wave=int(first > 0), first_wave_ms=first)
        group["peak"] = peak
    require(not native and not receipts and len(summary) == 3 and
            {g["games"] for g in summary.values()} == {8}, "Incomplete comparison")
    return {k: dict(v) for k, v in sorted(summary.items())}


def results():
    return verify(table("formation_orders.csv"), table("matches.csv"), table("purchases.csv"))


if __name__ == "__main__":
    for name, result in results().items():
        print(name, result)
