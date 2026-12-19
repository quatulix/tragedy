"""Recompute the page-aware comparisons from published tables. Print JSON or check the report."""
import argparse
from collections import Counter
import json

from check_duels import read_duels
from check_purchases import registered
from check_formations import results as formations
from diagnose import breakdown
from paired_scores import grouped_scores, paired
from sensitivity import compare
from verify import HERE, read_baseline, read_games, require, roster, standings, table


def score(points):
    values = list(points)
    counts = Counter(values)
    require(set(counts) <= {0, 0.5, 1} and values, "Game scores")
    return dict(games=len(values), points=sum(values), wdl=[counts[k] for k in (1, 0.5, 0)])


def board(rows):
    results = score(float(g["points"]) for g in rows)
    inputs = sum(int(g["inputs"]) for g in rows)
    seconds = sum(float(g["seconds"]) for g in rows)
    results.update(inputs=inputs, seconds=seconds, pooled_apm=60*inputs/seconds,
                   peak_second=max(int(g["peak_1s"]) for g in rows),
                   peak_minute=max(int(g["peak_60s"]) for g in rows))
    return results


def reused_values(first, second):
    """Treat a seed shared by the same two opponents in the same fixture pair as one use."""
    require(first and set(first) == set(second), "Seed schedule")
    usage = Counter()
    for fixture in first:
        usage.update({first[fixture][1], second[fixture][1]})
    repeated = {value for value, n in usage.items() if n > 1}
    selected = [k for k in first if not {first[k][1], second[k][1]} & repeated]
    return dict(before_distinct=len({v for _, v in first.values()}),
                after_distinct=len({v for _, v in second.values()}),
                repeated_values=len(repeated), retained=len(selected),
                before_points=sum(first[k][0] for k in selected),
                after_points=sum(second[k][0] for k in selected),
                same_seed=sum(first[k][1] == second[k][1] for k in selected))


def contrast(left, right, *, league=False):
    first, second = grouped_scores(left), grouped_scores(right)
    require(set(first) == set(second), "Different schedules")
    pairs = paired(first, second)
    group = [k for k in sorted(first) if first[k][1] == second[k][1]]
    same = {side: sum(samples[k][0] for k in group)
            for side, samples in (("before", first), ("after", second))}
    same.update(n=len(group), better=sum(second[k][0] > first[k][0] for k in group),
                worse=sum(second[k][0] < first[k][0] for k in group))
    same["equal"] = same["n"]-same["better"]-same["worse"]
    result = dict(before=left, after=right, splits=pairs["splits"], same_seed=same,
                  score_rate_change_pp=pairs["delta"], by_start_95_pp=pairs["position_interval"],
                  by_map_opponent_95_pp=pairs["interval"])
    if league:
        result["unshared_across_fixtures"] = reused_values(first, second)
        names = [name.split("-", 1)[1] for name in (left, right)]
        fits = compare("tabs146", names)["fits"]
        result["sensitivity"] = fits
        summary = breakdown("tabs146", names)
        result["at_eight_minutes"] = summary["all"]
        result["against"] = {k: v for k, v in summary.items() if k in roster()}
    return result


def pressure(rows):
    """Report differences in eight-minute counts for a named cohort of actual player games."""
    fields = ("completed_oil_8", "units_8", "built_8", "research_8", "lost_trucks_8")
    measured = [{field: int(row[field])-int(row["enemy_"+field]) for field in fields} for row in rows
                if all(row[prefix+field] != "" for prefix in ("", "enemy_") for field in fields)]
    require(measured, "No eight-minute sample")
    result = score(float(g["points"]) for g in rows)
    result["observed"] = len(measured)
    result["built_at_least_as_many_but_fewer_alive"] = sum(
        m["built_8"] >= 0 and m["units_8"] < 0 for m in measured)
    for field in fields:
        values = [m[field] for m in measured]
        result[field] = dict(lower=sum(v < 0 for v in values), higher=sum(v > 0 for v in values),
                             equal=values.count(0), mean_gap=sum(values)/len(values))
    return result


def repetitions(ledger, samples):
    """Refit each arm and keep the original score and rating in each repetition."""
    _, order, stock = read_baseline()
    builds = {item["build"]: item for item in table("candidates.csv")}
    schedule, _, _ = read_games(order, builds)
    results = {}
    for batch in sorted(k for k in samples if k.startswith("tabs146-")):
        runs = []
        for rep in range(1, 4):
            matches = {**stock, **schedule[batch, rep]}
            fit = standings(roster(), [matches[k] for k in order])["TRAGEDY"]
            scored = score(float(g["points"]) for g in ledger
                           if g["batch"] == batch and int(g["rep"]) == rep)
            require(fit["points"] == scored["points"] and scored["games"] == 28, "Round score")
            runs.append(dict(rep=rep, elo=fit["elo"], **scored))
        require(abs(sum(g["elo"] for g in runs)/len(runs)-samples[batch]["mean_elo"]) < 1e-8,
                "Mismatched league rating")
        results[batch] = runs
    return results


def current():
    batches, duels = registered()
    ledger = table("matches.csv")
    samples = {b: board([r for r in ledger if r["batch"] == b]) for b in sorted(batches)}
    league = {}
    for a, b in (("origin3", "harbor3"), ("harbor3", "levy3"), ("origin3", "levy3")):
        old, new = "tabs146-"+a, "tabs146-"+b
        test = contrast(old, new, league=True)
        for i, name in enumerate((old, new)):
            results = test["sensitivity"]["all"]["original"]
            require(results["points"][i] == samples[name]["points"], "Fit and ledger points")
            samples[name]["mean_elo"] = results["mean_elo"][i]
        league[a+"/"+b] = test
    rounds = repetitions(ledger, samples)
    cohorts = {}
    for batch in rounds:
        panel = [r for r in ledger if r["batch"] == batch]
        difficult = [r for r in panel if r["opponent"] in ("Cobra", "SemperFi")]
        require(len(difficult) == 24, "Need all starts against these two opponents")
        cohorts[batch] = dict(cobra_and_semperfi=pressure(difficult),
                              losses=pressure([r for r in panel if float(r["points"]) == 0]))
    screens = {}
    for batch in ("field146", "optics147", "refit165", "paths167", "starts173", "ranks183", "accord190", "survey195", "rescue197", "repeat207"):
        other = sorted(k for k in batches if k.startswith(batch+"-"))
        base = next(k for k in other if k in (batch+"-old", batch+"-harbor3"))
        for k in other:
            if k != base:
                screens[k] = contrast(base, k)
    blocks, teams = read_duels(table("direct.csv"), {r["build"] for r in table("candidates.csv")})
    direct = {}
    for key in sorted({s.rsplit("-", 1)[0] for s in duels}):
        rows = blocks[key]
        splits = {level: score(value for k, value in rows.items() if k[1] == level)
                  for level in sorted({k[1] for k in rows})}
        direct[key] = dict(before=teams[key][0], after=teams[key][1], maps=splits,
                           **score(rows.values()))
    return dict(method="Primary estimate from three separate Linux Elo fits. All reported score "
                "intervals describe paired fixture resampling. WDL is wins, draws, losses. "
                "The direct scores describe the second build. Screens and duels are unranked.",
                samples=samples, rounds=rounds, league=league, screens=screens, direct=direct,
                formation_orders=formations(), at_eight_minutes_by_cohort=cohorts)


def rounded(data):
    if isinstance(data, dict):
        return {key: rounded(value) for key, value in data.items()}
    if isinstance(data, (tuple, list)):
        return [rounded(value) for value in data]
    if isinstance(data, float):
        return round(data, 6)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the published machine-readable results")
    options = parser.parse_args()
    report = rounded(current())
    if options.check:
        require(json.loads((HERE / "current.json").read_bytes()) == report, "Result summary changed")
        print("Current result summary verified")
    else:
        print(json.dumps(report, indent=2))
