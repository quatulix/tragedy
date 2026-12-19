"""Reproduce the 636 original Windows/Linux observations, then refit with a shared pool."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from statistics import mean, pstdev
import sys

from elo_reference import (LINUX, VALIDATION, digest, load_reference, paired_scores, published_league,
                           read, settings_for_pool, subject_digest, subject_games)
from run_elo import check_game, game_key, roster, schedule, standings
sys.path.insert(0, str(LINUX))
from verify import read_games, table

ORIGINAL = VALIDATION / "elo-history-windows.json"
LINUX_HISTORY = LINUX / "elo-history-linux.json"
REPORT = VALIDATION / "elo-recalibration"
KEYS = [k for k, _ in schedule(roster())]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def windows_leagues():
    """Each Windows league contributes its own 28 games. The 84 stock games are shared."""
    rounds = {}
    with (REPORT / "windows-leagues.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            require(row["id"] not in rounds, "Repeated Windows league")
            rounds[row["id"]] = row
    require(len(rounds) == 279, "Incomplete Windows league archive")
    return rounds


def original_stock(path, history):
    raw = path.read_bytes()
    checksums = {hashlib.sha256(b).hexdigest() for b in
                 (raw, raw.replace(b"\r\n", b"\n"), raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))}
    require(history["reference_sha256"] in checksums, "Changed original reference")
    data = read(path)
    require(history["settings"] == data["settings"] and history["model"] == data["model"], "Settings changed")
    require([game_key(g) for g in data["games"]] == KEYS, "Reference fixtures")
    for g in data["games"]:
        check_game(game_key(g), g)
    return [g for g in data["games"] if g["left"] != "TRAGEDY"]


def partial(p):
    rows, logs = [], set()
    for pair in p["evidence"]:
        require(len(pair["scores"]) == len(pair["logs"]) == 2, "Unpaired game")
        for leg, (score, log) in enumerate(zip(pair["scores"], pair["logs"]), 1):
            key = pair["map"], "TRAGEDY", pair["opponent"], leg
            require(key in KEYS and log not in logs and len(bytes.fromhex(log)) == 32, "Invalid pair")
            logs.add(log)
            rows.append(dict(zip(("map", "left", "right", "leg", "score"), (*key, score))))
    require(len({g["right"] for g in rows}) >= 2, "Too few opponents")
    return rows, logs


def linux_ledger():
    builds = {r["build"]: r for r in table("candidates.csv")}
    games, subjects, _ = read_games(KEYS, builds)
    logs = {}
    for row in table("matches.csv"):
        key = row["batch"], int(row["rep"])
        logs.setdefault(key, set()).add(row["game_log_sha256"])
    return {k: (list(rows.values()), builds[subjects[k[0]]]["sha256"], logs[k])
            for k, rows in games.items()}


def original_runs():
    windows = windows_leagues()
    linux_files = {"origin-panel": "reference.json", "fresh60": "independent_league.json",
                   "remote211": "remote211.json"}
    ledger = linux_ledger()
    seen, logs, subjects = set(), set(), set()
    for platform, path in (("Windows", ORIGINAL), ("Linux", LINUX_HISTORY)):
        history = read(path)
        default = original_stock(path.parent / history["reference"], history)
        for p in history["benchmarks"]:
            stock = default
            evidence = p["evidence"]
            records = set()
            if p["kind"] == "estimate":
                rows, records = partial(p)
            elif "match_digest" in evidence:
                if platform == "Windows":
                    entry = windows.pop(p["id"])
                    require(entry["sha256"] == p["sha256"], "Mismatched Windows build")
                    rows = entry["games"]
                    require([game_key(g) for g in rows] == [k for k in KEYS if k[1] == "TRAGEDY"],
                            "Incomplete Windows schedule")
                else:
                    data = read(LINUX / linux_files[p["batch"]])
                    require(data["settings"] == history["settings"] and data["model"] == history["model"]
                            and data["tragedy_sha256"] == p["sha256"], "Mismatched league or build")
                    require([game_key(g) for g in data["games"]] == KEYS, "Incomplete original league")
                    rows = subject_games(data["games"])
                    stock = [g for g in data["games"] if g["left"] != "TRAGEDY"]
                    require(stock == default or p["batch"] == "fresh60", "Stock mismatch")
                require(digest(sorted(stock + rows, key=game_key)) == evidence["match_digest"],
                        "Original 112-game digest mismatch")
                for g in stock + rows:
                    check_game(game_key(g), g)
            else:
                rows = ledger[p["batch"], p["round"]][0]
            if platform == "Linux":
                key = (p["batch"], p["round"])
                if key in ledger:
                    recorded, build, reports = ledger[key]
                    actual = Counter((game_key(g), g["score"]) for g in rows)
                    require(actual == Counter((game_key(g), g["score"]) for g in recorded)
                            and build == p["sha256"], "Linux ledger mismatch")
                elif key == ("fresh60", 1):
                    reports = {r["digest"] for r in read(LINUX / "independent_proof.json")["records"]
                               if r["key"][1] == "TRAGEDY"}
                elif key == ("remote211", 1):
                    reports = {r["report"] for r in read(LINUX / "remote211-check.json")["trials"]}
                else:
                    raise ValueError(f"Unknown Linux batch {key}")
                require(reports == set(p["reports"]) and (not records or records == reports),
                        "Linux report mismatch")
                records = reports
            require(not (logs & records) and (not records or len(records) == p["games"]), "Reused log")
            logs.update(records)
            identity = sorted(records) if p["kind"] == "estimate" else evidence
            require(p["id"] == digest([p["sha256"], p["kind"], identity]) and p["id"] not in seen,
                    "Duplicate or changed benchmark")
            seen.add(p["id"])
            if p["kind"] == "league":
                require(sorted(map(game_key, rows)) == sorted(k for k in KEYS if k[1] == "TRAGEDY"),
                        "Missing TRAGEDY fixture")
                token = subject_digest(rows)
                require(token not in subjects, "Reused TRAGEDY round")
                subjects.add(token)
            fit = standings(roster(), stock + rows)
            require(all(abs(p["ratings"][k]-v["elo"]) < 1e-8 for k, v in fit.items())
                    and all(p[k] == fit["TRAGEDY"][k] for k in ("games", "points")), f"Original Elo {p['id']}")
            yield platform, history["settings"], p, rows
    require(not windows, "Unused Windows league")


def archive():
    runs = list(original_runs())
    require(len(runs) == 636 and sum(p["games"] for _, _, p, _ in runs) == 12128,
            "Incomplete development archive")
    dates = [datetime.fromisoformat(p["timestamp"]) for _, _, p, _ in runs]
    require(dates == sorted(dates), "Chronology changed")
    require(sum(p["kind"] == "league" for _, _, p, _ in runs) == 334, "League count")
    return runs


def refit(runs, reference):
    series = []
    for platform, settings, p, games in runs:
        require(settings_for_pool(settings) == reference["settings"]
                and reference["engines"][platform] == settings["engine_sha256"], "Conditions")
        table_new = standings(roster(), reference["games"] + games)
        new = dict(p, platform=platform, engine_sha256=settings["engine_sha256"],
                   original_elo=p["ratings"]["TRAGEDY"],
                   ratings={k: v["elo"] for k, v in table_new.items()},
                   se={k: v["se"] for k, v in table_new.items()})
        if p["kind"] == "league":
            new["subject_digest"] = subject_digest(games)
            new["pairs"] = paired_scores(games)
        require(new["points"] == table_new["TRAGEDY"]["points"]
                and new["games"] == table_new["TRAGEDY"]["games"], "Subject results changed")
        series.append(new)
    _, settings, p, games = runs[-1]
    require(p["batch"] == "remote211" and p["kind"] == "league", "Expected post-release league")
    league = published_league(settings, p["timestamp"][:10], p["sha256"], games, reference)
    require(series[-1]["ratings"] == {k: v["elo"] for k, v in league["ratings"].items()}, "Latest league")
    return series, league


def comparison(runs, series, ref):
    old = [p for _, _, p, _ in runs]
    stock = list(roster())[1:]
    def change(points, index):
        return {name: points[index]["ratings"][name] - points[index-1]["ratings"][name] for name in stock}

    def metrics(points):
        shift = change(points, 406)
        registered = {name: [p["ratings"]["TRAGEDY"] for p in points
                             if p.get("batch") == "tabs146-" + name] for name in ("origin3", "harbor3")}
        require(all(len(values) == 3 for values in registered.values()), "Registered comparison incomplete")
        return dict(first=points[0]["ratings"]["TRAGEDY"], current=points[-1]["ratings"]["TRAGEDY"],
                    registered=registered, registered_delta=mean(registered["harbor3"])-mean(registered["origin3"]),
                    boundary_shift=shift, mean_absolute_boundary_shift=mean(map(abs, shift.values())),
                    mean_stock_sd=mean(pstdev(p["ratings"][k] for p in points) for k in stock),
                    mean_stock_model_se=mean(p["se"][k] for k in stock for p in points),
                    current_build_rounds=[p["ratings"]["TRAGEDY"] for p in points
                                          if p["kind"] == "league" and p["sha256"] == points[-1]["sha256"]])
    # Hold the last 28 TRAGEDY games fixed. Vary only the stock evidence.
    games = runs[-1][-1]
    stock_rows = ref["games"]
    def fit(rows):
        return {k: v["elo"] for k, v in standings(roster(), rows+games).items()}

    individual = [fit(stock_rows[i:i+84]) for i in range(0, len(stock_rows), 84)]
    leave_one_out = [fit(stock_rows[:i]+stock_rows[i+84:]) for i in range(0, len(stock_rows), 84)]
    return dict(reference_sha256=ref["sha256"], rounds_by_platform=Counter(r["platform"] for r in ref["rounds"]),
                stock_games=len(ref["games"]), benchmarks=len(old), subject_games=sum(p["games"] for p in old),
                kinds=Counter(p["kind"] for p in old), current_sha256=old[-1]["sha256"],
                sensitivity=dict(subject="remote211", one_round=individual, omit_one_round=leave_one_out),
                originals={f.relative_to(VALIDATION).as_posix(): hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                           for f in (ORIGINAL, LINUX_HISTORY)},
                old=metrics(old), new=metrics(series))


def main():
    from elo_history import HISTORY, update, replace
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Migrate the original history, preserving later runs")
    parser.add_argument("--originals-only", action="store_true", help="Audit the pre-migration archive only")
    args = parser.parse_args()
    runs = archive()
    print("Verified 636 original benchmarks, 334 leagues and 12,128 subject games.")
    if args.originals_only:
        return
    ref = load_reference()
    series, league = refit(runs, ref)
    report = comparison(runs, series, ref)
    if args.publish:
        update(series, HISTORY, migrate_from=ORIGINAL, league=league)
        REPORT.mkdir(exist_ok=True)
        replace(REPORT / "comparison.json", json.dumps(report, indent=2) + "\n")
    history = read(HISTORY)
    require(history["reference_sha256"] == ref["sha256"], "Different published reference")
    by_id = {p["id"]: p for p in history["benchmarks"]}
    require(len(by_id) == len(history["benchmarks"]), "Duplicate history")
    for p in series:
        stored = by_id[p["id"]]
        for k in p["ratings"]:
            require(abs(p["ratings"][k]-stored["ratings"][k]) < 1e-8, "Published Elo mismatch")
        require(all(p[k] == stored[k] for k in ("sha256", "timestamp", "games", "points", "kind", "evidence")),
                "Benchmark identity changed")
    print("Verified 5,088 recalculated ratings. Post-release Elo", round(report["new"]["current"], 3))


if __name__ == "__main__":
    main()
