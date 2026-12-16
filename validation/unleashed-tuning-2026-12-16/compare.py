"""Recheck the frozen UNLEASHED reports and compute comparable local estimates."""

from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_elo as league


def read(path):
    return json.loads(path.read_bytes())


def tally(scores):
    count = Counter(scores)
    return dict(n=sum(count.values()), wins=count[1], draws=count[0.5], losses=count[0],
                points=sum(scores), rate=mean(scores))


def direct(data, variant_hash, normal_hash, settings):
    assert data["packages"] == {"TRAGEDY.wz":normal_hash, "TRAGEDY-Unleashed.wz":variant_hash}
    assert data["engine_sha256"] == settings["engine_sha256"]
    assert data["difficulty"] == settings["difficulty"] and data["limit_minutes"] == 30
    games = data["games"]
    assert len(games) == len({(g["map"], g["left"], g["leg"], g["seed"]) for g in games})
    assert Counter((g["map"], g["left"], g["leg"]) for g in games) == Counter(
        (m["map"], side, leg) for m in settings["maps"] for side in league.PACKAGES
        for leg in (1, 2) for _ in range(2))
    for g in games:
        assert {g["left"],g["right"]} == set(league.PACKAGES)
        league.check_game(league.game_key(g), g)
        assert g["unleashed_score"] == (g["score"] if g["left"] == "UNLEASHED" else 1 - g["score"])
    result = tally([g["unleashed_score"] for g in games])
    result["by_map"] = {m["map"]:tally([g["unleashed_score"] for g in games if g["map"]==m["map"]])
                        for m in settings["maps"]}
    for subject in league.PACKAGES:
        players = [g["players"][int(g["right"]==subject)] for g in games]
        frames = [p["opening_8m"] for p in players if "opening_8m" in p]
        orders = sum(f["actor_orders"] for f in frames)
        followups = sum(f["quick_followups"] for f in frames)
        result[subject] = dict(n=len(frames), actor_orders=orders, quick_followups=followups,
                               quick_fraction=followups/orders,
                               **{k:mean(f[k] for f in frames) for k in ("orders","oil","units","built","lost")})
    return result


def rating(data, variant_hash, ref):
    assert data["tragedy_sha256"] == variant_hash
    assert data["settings"] == ref["settings"] and data["model"] == ref["model"]
    roster = league.roster(unleashed=True)
    games = data["games"]
    assert [league.game_key(g) for g in games] == [k for k,_ in league.schedule(roster)]
    assert league.reuse_stock(data, ref["settings"], dict(league.schedule(roster))) == league.reuse_stock(
        ref, ref["settings"], dict(league.schedule(roster)))
    for row in games:
        league.check_game(league.game_key(row), row)
    ratings = league.standings(roster,games)
    assert ratings == data["ratings"]
    return ratings["UNLEASHED"]["elo"]


def comparison(directory, archive, reference):
    checksum = league.runner.checksum(archive)
    reports = [read(directory / f"league-{i}.json") for i in (1, 2)]
    ratings = [rating(r,checksum,reference) for r in reports]
    rows = [g for r in reports for g in r["games"] if g["left"]=="UNLEASHED"]
    assert len(rows)==56
    return dict(sha256=checksum, ratings=ratings, average_elo=mean(ratings),
                stock=tally([g["score"] for g in rows]),
                opponents={name:tally([g["score"] for g in rows if g["right"]==name])
                           for name in sorted({g["right"] for g in rows})},
                head_to_head=direct(read(directory/"direct.json"),checksum,
                                    league.runner.checksum(ROOT/"dist/TRAGEDY.wz"),reference["settings"]))


if __name__ == "__main__":
    old = HERE.parent / "unleashed-2026-12-16"
    ref = read(old / "league-1.json")
    before = comparison(old,HERE/"original.wz",ref)
    after = comparison(HERE,ROOT/"dist/TRAGEDY-Unleashed.wz",ref)
    league.runner.write_json(HERE/"comparison.json",dict(original=before,optimized=after,
        difference_elo=after["average_elo"]-before["average_elo"]))
    print(before["average_elo"],after["average_elo"],after["head_to_head"])
