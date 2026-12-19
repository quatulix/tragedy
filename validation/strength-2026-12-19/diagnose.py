"""Measure eight-minute deficits in paired leagues, including both players' actual results."""
import argparse
from statistics import mean

from paired_scores import add_pair_arguments, batch_names
from verify import require, table


FIELDS = ("completed_oil_8", "units_8", "built_8", "credited_losses_8", "lost_trucks_8", "research_8")


def groups(label, arms=("old", "new")):
    profiles = []
    for name in batch_names(label, arms):
        games = {}
        for r in table("matches.csv"):
            if r["batch"] != name:
                continue
            key = (int(r["rep"]), r["map"], r["opponent"], int(r["position"]))
            require(key not in games, "Game listed twice")
            games[key] = r
        profiles.append(games)
    old, new = profiles
    require(old and set(old) == set(new), "Unpaired matches")
    return [(old[k], new[k]) for k in sorted(old)]


def summarize(pairs):
    """Compare only pairs with all eight-minute measurements available."""
    valid = [pair for pair in pairs if all(r[team + k] for r in pair
             for team in ("", "enemy_") for k in FIELDS)]
    result = {"total_pairs": len(pairs), "observed": len(valid)}
    if valid:
        for field in FIELDS:
            samples = []
            for group in zip(*valid):
                own, opponent = [mean(int(r[prefix + field]) for r in group)
                                 for prefix in ("", "enemy_")]
                samples.append({"own": own, "opponent": opponent, "balance": own - opponent})
            result[field] = samples
    return result


def breakdown(label, arms=("old", "new")):
    pairs = groups(label, arms)
    matched = [(a, b) for a, b in pairs if a["seed"] == b["seed"]]
    report = {"all": summarize(pairs), "same seed": summarize(matched)}
    for condition, left, right in [("better", 0, 1), ("worse", 1, 0)]:
        report[condition] = summarize([p for p in matched
                                       if float(p[left]["points"]) < float(p[right]["points"])])
    for enemy in sorted({p[0]["opponent"] for p in pairs}):
        rows = [p for p in pairs if p[0]["opponent"] == enemy]
        report[enemy] = summarize(rows)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_pair_arguments(parser)
    args = parser.parse_args()
    print("Mean difference from the opposing force at 8 minutes. Counts include constructors.")
    print("Each column shows old / new. Kill credits against us and observed truck losses are separate counts.")
    print("Better and worse refer to final scores on same-seed pairs only. Descriptive, not causal.")
    print(f"{'group':17}{'n / total':>12}", *(f"{k:>16}" for k in ("wells", "units", "built", "enemy kills", "trucks lost", "research")))
    for name, result in breakdown(args.label, args.arms).items():
        n = result["observed"]
        values = []
        for field in FIELDS:
            value = " / ".join(f"{r['balance']:+.1f}" for r in result[field]) if n else "–"
            values.append(f"{value:>16}")
        print(f"{name:17}{n:5} / {result['total_pairs']:3}", *values)


if __name__ == "__main__":
    main()
