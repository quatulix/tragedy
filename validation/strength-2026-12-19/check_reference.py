"""Re-estimate the same comparison against two independently played stock fields."""
import hashlib
import json
from statistics import mean

from verify import (HERE, check_game, game_key, read_baseline, read_games, require,
                    reuse_stock, roster, standings, table)


def evaluate(other, comparison="quay-repeat"):
    first, order, stock_a = read_baseline()
    catalog = {r["build"]: r for r in table("candidates.csv")}
    require(other["settings"] == first["settings"], "Changed match conditions")
    require(other["model"] == first["model"], "Rating method changed")
    require(other["tragedy_sha256"] == catalog["quay"]["sha256"], "Unexpected player")
    require(first["stock_source_sha256"] is None and other["stock_source_sha256"] is None,
            "The two stock fields must be fresh")
    require([game_key(r) for r in other["games"]] == order, "Wrong second league schedule")
    for k, row in zip(order, other["games"]):
        check_game(k, row)
    require(standings(roster(), other["games"]) == other["ratings"], "Second league ratings")
    stock_b = reuse_stock(other, first["settings"], order)
    require(len(stock_b) == 84, "Incomplete second field")
    rows, subjects, _ = read_games(order, catalog)
    result = {"stock_score_changes": sum(stock_a[k]["score"] != stock_b[k]["score"] for k in stock_a),
              "fresh_leagues": [f["ratings"]["TRAGEDY"] for f in (first, other)],
              "series": comparison, "reestimates": []}
    sides = [comparison+"-old", comparison+"-new"]
    rounds = [[i for band, i in rows if band == s] for s in sides]
    require(rounds[0] and sorted(rounds[0]) == sorted(rounds[1]), "Unpaired repetitions")
    result["builds"] = [subjects[b] for b in sides]
    for label, field in (("original", stock_a), ("independent", stock_b)):
        scores = []
        for rep in sorted(rounds[0]):
            estimates = []
            for side in sides:
                record = rows[side, rep]
                require(len(record) == 28 and set(record).isdisjoint(field), "Incomplete player slate")
                combined = {**record, **field}
                estimate = standings(roster(), [combined[k] for k in order])["TRAGEDY"]["elo"]
                estimates.append(estimate)
            scores.append([*estimates, estimates[1]-estimates[0]])
        result["reestimates"].append({"field": label, "rounds": scores,
                                       "means": [mean(values) for values in zip(*scores)]})
    return result


def check_records(raw):
    proof = json.loads((HERE / "independent_proof.json").read_bytes())
    require(hashlib.sha256(raw).hexdigest() == proof["league"], "Independent league changed")
    games = json.loads(raw)["games"]
    require(len(games) == len(proof["records"]) == 112, "Independent game count")
    prior = {row["game_log_sha256"] for row in table("matches.csv")}
    seen, inputs = set(), set()
    for game, row in zip(games, proof["records"]):
        k = game_key(game)
        require(tuple(row["key"]) == k, "Record order or pairing changed")
        digest = row["digest"]
        require(len(bytes.fromhex(digest)) == 32 and digest not in prior and digest not in seen,
                "Invalid or reused match log")
        seen.add(digest)
        if "TRAGEDY" in k[1:3]:
            journal = row["inputs"]
            require(len(bytes.fromhex(journal)) == 32 and journal not in inputs, "Input log")
            require(isinstance(row["seed"], int) and 0 <= row["seed"] < 2**32, "Replay seed")
            inputs.add(journal)
    require(len(inputs) == 28, "Incomplete audit index")


if __name__ == "__main__":
    raw = (HERE / "independent_league.json").read_bytes()
    check_records(raw)
    data = json.loads(raw)
    print(json.dumps(evaluate(data), indent=2))
