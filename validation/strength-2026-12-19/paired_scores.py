"""Recompute paired score differences by opponent, map, seat and round from matches.csv."""
import argparse
from collections import Counter, defaultdict
from random import Random
from statistics import mean

from verify import calculate, require, table


def batch_names(label, arms=("old", "new")):
    require(len(arms) == 2 and len(set(arms)) == 2, "Two different arms required")
    return [f"{label}-{suffix}" for suffix in arms]


def add_pair_arguments(parser):
    parser.add_argument("label", help="Prefix shared by the compared batches")
    parser.add_argument("--arms", nargs=2, default=("old", "new"), metavar=("BASELINE", "TRIAL"),
                        help="Batch suffixes from the same headless panel (default old new)")


def grouped_scores(batch):
    result = {}
    seeds = set()
    for row in table("matches.csv"):
        if row["batch"] != batch:
            continue
        key = (int(row["rep"]), row["map"], row["opponent"], int(row["position"]))
        require(key not in result, "Repeated fixture")
        result[key] = (float(row["points"]), int(row["seed"]))
        seeds.add(result[key][1])
    require(result and len(seeds) > 1, f"No fresh results for {batch}")
    return result


def percentile(values, count, seed):
    rng = Random(seed)
    n = len(values)
    trial = sorted(100*sum(rng.choices(values, k=n))/n for _ in range(count))
    return [trial[count//40], trial[-1-count//40]]


def paired(old, new):
    require(set(old) == set(new), "Fixtures differ")
    wins = [Counter(v[0] for v in group.values()) for group in (old, new)]
    paired_scores = defaultdict(list)
    splits = defaultdict(lambda: [0, 0, 0])
    shared = 0
    by_position = defaultdict(list)
    same_seed = []
    per_game = Counter()
    for key in sorted(old):
        a, b = old[key], new[key]
        rep, level, opponent, seat = key
        shared += a[1] == b[1]
        difference = b[0]-a[0]
        if a[1] == b[1]:
            same_seed.append(difference)
        per_game[difference] += 1
        by_position[level, opponent, seat].append(difference)
        paired_scores[rep, level, opponent].append(difference)
        for label in (level, opponent, f"position {seat}", f"round {rep}", "all"):
            splits[label][0] += a[0]
            splits[label][1] += b[0]
            splits[label][2] += 1
    require(all(len(row) == 2 for row in paired_scores.values()), "Missing swapped game")
    clusters = defaultdict(list)
    for (_, level, opponent), values in paired_scores.items():
        clusters[level, opponent].append(mean(values))
    require(len({len(x) for x in clusters.values()}) == 1, "Unequal repetition count")
    changes = [mean(values) for values in clusters.values()]
    require(len({len(x) for x in by_position.values()}) == 1, "Unbalanced positions")
    positions = [mean(values) for values in by_position.values()]
    # Primary interval keeps all repeats of a particular starting position in a block.
    # The second interval also groups the two starts on each map against that opponent.
    position_interval = percentile(positions, 20000, 82619)
    # Keep both starts and every repeated game against that opponent on that map together.
    low, high = percentile(changes, 20000, 82619)
    return dict(wdl=[[row[v] for v in (1, .5, 0)] for row in wins], shared=shared, splits=dict(splits),
                equal_seed_delta=100*mean(same_seed) if same_seed else None,
                position_interval=position_interval, positions=len(positions),
                game_deltas=dict(sorted(per_game.items())),
                delta=100*mean(changes), clusters=len(changes), interval=[low, high],
                better=sum(v>0 for v in changes), worse=sum(v<0 for v in changes), equal=changes.count(0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_pair_arguments(parser)
    args = parser.parse_args()
    estimates = calculate()
    names = batch_names(args.label, args.arms)
    print(*names)
    results = paired(*(grouped_scores(name) for name in names))
    print("All repeats stay together. The second grouping combines both starting positions.")
    print("The 95% resampling range describes variation across that set of opponents and maps.")
    print("This is an exploratory summary for any series used to choose the build.")
    print("               old    new  change / games")
    for label, (a, b, n) in sorted(results["splits"].items()):
        print(f"{label:13} {a:5.1f}  {b:5.1f}   {b-a:+5.1f}  /{n:4}")
    print(f"Shared seeds {results['shared']}, W/D/L {results['wdl']}")
    print(f"Per-game score changes and counts {results['game_deltas']}")
    if results["shared"]:
        print(f"Only pairs with identical seeds {results['equal_seed_delta']:+.1f} percentage points")
    lo, hi = results["position_interval"]
    print(f"95% resampling range for {results['positions']} map/opponent/start groups [{lo:+.1f}, {hi:+.1f}]")
    lo, hi = results["interval"]
    print(f"Delta {results['delta']:+.1f} percentage points, 95% cluster range [{lo:+.1f}, {hi:+.1f}]")
    print(f"Map/opponent pairs up {results['better']}, tied {results['equal']}, down {results['worse']}")
    if all(name in estimates for name in names):
        a, b = [mean(x[-1] for x in estimates[name]) for name in names]
        print(f"Average Elo {a:.2f} to {b:.2f}, change {b-a:+.2f}")


if __name__ == "__main__":
    main()
