"""Count accepted orders followed by a ready building, before paying for the same site again."""
from collections import defaultdict
import math

from verify import require, table


def check():
    groups = {
        "core": {"A0LightFactory", "A0CyborgFactory", "A0PowerGenerator", "A0ResearchFacility", "A0CommandCentre"},
        "module": {"A0FacMod1", "A0ResearchModule1", "A0PowMod1"},
        "oil": {"A0ResourceExtractor"},
        "post": {"GuardTower1"},
    }
    traces, hashes = {}, set()
    for r in table("job_traces.csv"):
        key = int(r["trace"])
        require(key not in traces, "Repeated diagnostic match")
        traces[key] = int(r["stop_ms"])
        for column in ("inputs_sha256", "snapshots_sha256"):
            tag = bytes.fromhex(r[column])
            require(len(tag) == 32 and tag not in hashes, "Repeated or invalid hash")
            hashes.add(tag)
    require(set(traces) == set(range(1, 17)), "Incomplete diagnostics")
    commands, splits = set(), defaultdict(list)
    for r in table("assignments.csv"):
        trace, paid = int(r["trace"]), int(r["paid_ms"])
        require(trace in traces and (trace, paid) not in commands, "Repeated or unknown command")
        commands.add((trace, paid))
        horizon, distance = int(r["horizon_ms"]), float(r["distance"])
        require(math.isfinite(distance) and distance >= 0, "Invalid trip length")
        require(180002 <= paid <= traces[trace] - 60000, "Incomplete follow-up")
        require(horizon == (120000 if paid + 120000 <= traces[trace] else 60000), "Wrong window")
        ready = int(r["ready_after_ms"] or 0)
        repeat = int(r["repeat_after_ms"] or 0)
        require(not ready or (0 < ready <= horizon and (paid + ready) % 5000 == 2), "Observation tick")
        require(repeat >= 0, "Invalid second order")
        require(r["building"] in groups[r["group"]], "Building type")
        first = bool(ready and (not repeat or ready < repeat))
        span = "near" if distance < 14 else "far"
        splits[r["group"], span, 60].append(first and ready <= 60000)
        if horizon == 120000:
            splits[r["group"], span, 120].append(first)
            splits[r["group"], span, 61].append(first and ready <= 60000)
    require(len(commands) == 580, "Incomplete list of orders")
    print("Group         Distance     60s all    60s paired   120s paired")
    for group in groups:
        for span in ("near", "far"):
            out = []
            for horizon in (60, 61, 120):
                values = splits[group, span, horizon]
                out.append(f"{sum(values):>3}/{len(values):<3}")
            print(f"{group:13} {span:9}   " + "     ".join(out))


if __name__ == "__main__":
    check()
