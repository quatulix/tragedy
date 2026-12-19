"""Reconcile two overlapping views of the opening experiments without counting games twice."""
from collections import Counter
from verify import require, table


SHARED = (("until_s", "cutoff_s"), ("trucks_end", "trucks"), ("armed_end", "combatants"),
          ("oil_end", "derricks"), ("plants_end", "factories"), ("labs_end", "labs"),
          ("inputs_at_sample", "inputs_at_frame"), ("journal_inputs", "inputs_at_stop"))
IDENTIFIERS = ("batch", "build", "map", "opponent", "position", "seed", "observer_sha256")


def reconcile(stopped, openings, scored):
    by_stop = {r["journal_sha256"]: r for r in stopped}
    by_opening = {r["log_sha256"]: r for r in openings}
    require(len(by_stop) == len(stopped) and len(by_opening) == len(openings), "Duplicate opening log")
    only_stopped = Counter(by_stop[k]["batch"] for k in by_stop.keys()-by_opening.keys())
    only_opening = Counter(by_opening[k]["batch"] for k in by_opening.keys()-by_stop.keys())
    require(only_stopped == Counter(vision31=12, labtrace=2, site09=4), "Unexpected stopped inventory")
    require(only_opening == Counter(opening01=12, opening02=8), "Unexpected six-minute inventory")
    shared = by_stop.keys() & by_opening.keys()
    for k in shared:
        a, b = by_opening[k], by_stop[k]
        require(all(a[key] == b[key] for key in IDENTIFIERS), "Different opening fixture")
        require(all(int(a[x]) == int(b[y]) for x, y in SHARED), "Different opening measurement")
    require(all(int(by_opening[k]["until_s"]) == 360 for k in by_opening.keys()-by_stop.keys()),
            "Expected six-minute opening")
    total = by_stop.keys() | by_opening.keys()
    require(not total.intersection(scored), "Opening counted as scored game")
    return dict(shared=len(shared), stopped=len(stopped), openings=len(openings), distinct=len(total))


def inventory():
    games = {r["inputs_sha256"] for r in table("matches.csv")}
    for row in table("direct.csv"):
        games.update([row["old_inputs_sha256"], row["new_inputs_sha256"]])
    return reconcile(table("diagnostics.csv"), table("openings.csv"), games)


if __name__ == "__main__":
    print(inventory())
