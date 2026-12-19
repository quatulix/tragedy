"""Check the side swaps and price of one-sided research in static native skirmishes."""
from collections import defaultdict
import json
from statistics import mean

from verify import ROOT, require, table


def upgrades():
    tech = json.loads((ROOT / "research/upstream/4.7.0/data/mp/stats/research.json").read_bytes())
    expected = {}
    sides = defaultdict(list)
    differences = defaultdict(dict)
    for row in table("upgrades.csv"):
        key = row["drill"], row["family"], row["ordinal"]
        where = key + (int(row["slot"]),)
        require(where[-1] in (1, 2), "Unknown slot")
        fixed = [row[k] for k in ("baseline", "opposing_bonus", "subject", "opponent", "initial", "other_initial")]
        require(fixed == expected.setdefault(key, fixed), "Changed base conditions")
        sides[key, row["plan"]].append(where[-1])
        for name, measure in [("power", "researchPower"), ("research", "researchPoints")]:
            require(int(row[name]) == sum(tech[t][measure] for t in row["extra"].split()), "Research cost")
        for group, prefix in [("subject", ""), ("opponent", "other_")]:
            require(0 <= int(row[prefix+"fired"]) <= len(row[group].split()), "Firing count")
            require(0 <= float(row[prefix+"left"]) <= float(row[prefix+"initial"])+.01, "Residual power")
        diff = float(row["left"]) - float(row["other_left"])
        require(abs(diff-float(row["diff"])) <= .021, "Residual margin")
        require(0 < int(row["duration_ms"]) <= 100000, "Duration")
        require(len(bytes.fromhex(row["log_sha256"])) == 32, "Invalid source log digest")
        differences[row["drill"], row["family"], row["plan"]][where] = diff
    for pair in sides.values():
        require(sorted(pair) == [1, 2], "Missing side swap")
    for (tag, family, plan), values in sorted(differences.items()):
        baseline = differences[tag, family, "standard"]
        require(values.keys() == baseline.keys(), "Different rounds")
        gain = [v-baseline[k] for k, v in values.items()]
        print(tag, family, plan, len(gain), round(mean(values.values()), 2), round(mean(gain), 2))


if __name__ == "__main__":
    upgrades()
