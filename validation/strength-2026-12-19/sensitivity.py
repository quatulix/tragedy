"""Refit the whole league after dropping an opponent or a map, for each stock field."""
import argparse
import json
from statistics import mean

from check_reference import check_records
from paired_scores import add_pair_arguments, batch_names
from verify import (HERE, check_game, game_key, read_baseline, read_games, require,
                    reuse_stock, roster, standings, table)


def selection(order, field, two_sides, skip_bot=None, skip_map=None):
    """Keep complete round robins for exactly the requested players and maps."""
    bots = {name: script for name, script in roster().items() if name != skip_bot}
    levels = {key[0] for key in order} - {skip_map}
    require(skip_bot is None or skip_bot in roster() and skip_bot != "TRAGEDY", "Unknown opponent")
    require(skip_map is None or skip_map in {key[0] for key in order}, "Unknown level")
    require(len(two_sides) == 2, "Two arms required")
    fixture = [k for k in order if k[0] in levels and k[1] in bots and k[2] in bots]
    n = len(bots)*(len(bots)-1)*len(levels)
    require(len(fixture) == len(set(fixture)) == n, "Size of reduced league")
    estimates = []
    for side in two_sides:
        require(set(field).isdisjoint(side) and set(field) | set(side) == set(order),
                "Both original player schedules must be complete")
        combined = {**field, **side}
        require(all(game_key(combined[k]) == k for k in order), "Fixture changed before filtering")
        kept = [combined[k] for k in fixture]
        estimates.append(standings(bots, kept)["TRAGEDY"])
    return estimates


def compare(label, arms=("old", "new")):
    games, order, original = read_baseline()
    catalog = {row["build"]: row for row in table("candidates.csv")}
    rows, subjects, _ = read_games(order, catalog)
    sides = batch_names(label, arms)
    rounds = [sorted(i for k, i in rows if k == s) for s in sides]
    require(rounds[0] == rounds[1] and rounds[0], "Unpaired repetitions")
    require(all(len(rows[s, r]) == 28 for s in sides for r in rounds[0]), "Need complete leagues")
    raw = (HERE / "independent_league.json").read_bytes()
    check_records(raw)
    other = json.loads(raw)
    require(other["settings"] == games["settings"] and other["model"] == games["model"], "Conditions")
    require([game_key(q) for q in other["games"]] == order, "Independent schedule")
    for key, game in zip(order, other["games"]):
        check_game(key, game)
    independent = reuse_stock(other, games["settings"], order)
    cases = [("all", None, None)]
    cases += [("without "+name, name, None) for name in sorted(roster()) if name != "TRAGEDY"]
    cases += [("without "+level, None, level) for level in sorted({k[0] for k in order})]
    result = {}
    for case, opponent, level in cases:
        fields = {}
        for source, stock in (("original", original), ("independent", independent)):
            fits = [selection(order, stock, [rows[side, r] for side in sides], opponent, level)
                    for r in rounds[0]]
            points = [sum(pair[i]["points"] for pair in fits) for i in (0, 1)]
            elos = [mean(pair[i]["elo"] for pair in fits) for i in (0, 1)]
            fields[source] = dict(games_per_build=sum(pair[0]["games"] for pair in fits),
                                  points=points, mean_elo=elos, delta=elos[1]-elos[0],
                                  rounds=[y["elo"]-x["elo"] for x, y in fits])
        require(fields["original"]["points"] == fields["independent"]["points"], "Player games changed")
        result[case] = fields
    return dict(batches=sides, builds=[subjects[s] for s in sides], rounds=rounds[0], fits=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_pair_arguments(parser)
    parser.add_argument("--json", action="store_true", help="Print all estimates as JSON")
    args = parser.parse_args()
    output = compare(args.label, args.arms)
    if args.json:
        print(json.dumps(output, indent=2))
    else:
        print(*output["batches"])
        print("Each reduced pool has a different reference level. Compare within rows only.")
        print("                        games     points      Elo change by stock field")
        print("                       per arm   old    new     original    independent")
        for case, row in output["fits"].items():
            a, b = row["original"], row["independent"]
            x, y = a["points"]
            print(f"{case:23} {a['games_per_build']:5d} {x:6.1f} {y:6.1f}"
                  f" {a['delta']:+10.1f} {b['delta']:+14.1f}")
