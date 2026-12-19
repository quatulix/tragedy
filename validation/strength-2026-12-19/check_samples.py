"""Verify common observation windows and summarize the three additional diagnostic panels."""
from collections import defaultdict
from statistics import mean

from verify import require, table


def check():
    limits = {"course87": 900, "docks90": 780, "early92": 840}
    journal = {r["log_sha256"]: r for r in table("openings.csv") if r["batch"] in limits}
    require(len(journal) == 56, "Unexpected number of opening records")
    groups, seen, ends = defaultdict(list), set(), []
    for r in table("measured_openings.csv"):
        key = r["inputs_sha256"]
        require(key in journal, "Missing or repeated scenario")
        game = journal.pop(key)
        name = r["batch"]
        require(game["batch"] == name and r["build"] == game["build"], "Wrong opening")
        groups[name, r["build"]].append(r)
        require(len(bytes.fromhex(r["trace_sha256"])) == 32 and r["trace_sha256"] not in seen, "Trace reused")
        seen.add(r["trace_sha256"])
        require(int(game["until_s"]) == int(r["sampled_s"]) == limits[name], "Unequal observation window")
        stop = int(r["end_ms"])
        require(stop >= int(game["sample_ms"]), "Match ended before common sample")
        require(r["inputs_at_sample"] == game["inputs_at_sample"] and r["wells"] == game["oil_end"] and
                r["surviving"] == game["armed_end"], "Inconsistent last frame")
        if r["natural_result"]:
            ends.append((name, r["build"], game["opponent"], game["map"], game["position"], stop, r["natural_result"]))
            require(stop < int(r["requested_s"])*1000, "Early outcome outside intended window")
        else:
            require(1200 <= stop-1000*int(r["requested_s"]) < 2500, "Observer stop")
        if name == "docks90":
            require(int(r["departed"]) <= int(r["tested"]), "Too many departures")
            for column in ("stopped_s", "deployed_s"):
                require(int(r[column]) >= 0 and int(r[column]) % 5 == 0, "Invalid sampling interval")
        else:
            require(0 < int(r["cost12"]) <= int(r["cost_end"]), "Nonmonotone project totals")
            require(int(r["speed_by12"]) == (float(r["speed_s"]) <= 720.002), "Completion date mismatch")
            for column in ("sensor_s", "half_s", "speed_s", "power_s"):
                require(0 < float(r[column]) <= limits[name], "Capped milestone outside sample")
    require(not journal and len(groups) == 14, "Incomplete panels")
    require(ends == [("early92", "graduate", "Cobra", "Gamma", "1", 855002, "loser")], "Missing early loss")
    for (name, build), rows in sorted(groups.items()):
        require(len(rows) == 4, "Unbalanced opening screen")
        columns = ["inputs_at_sample", "surviving", "losses", "opposing_losses", "wells"]
        if name == "docks90":
            columns += ["stopped_s", "deployed_s", "purchases"]
        else:
            columns += ["sensor_s", "half_s", "speed_s", "power_s", "cost_end"]
        fields = {}
        for label in columns:
            if label in ("sensor_s", "half_s", "speed_s", "power_s"):
                fields[label] = round(mean(float(r[label]) for r in rows), 2)
            else:
                fields[label] = sum(int(r[label]) for r in rows)
        print(name, build, fields)
    return groups


if __name__ == "__main__":
    check()
