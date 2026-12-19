"""Recheck each native stock game and freeze a public, stock-only league."""
import argparse
from copy import deepcopy
from datetime import datetime
import json

from elo_reference import (LINUX, REFERENCE, ROUNDS, WINDOWS, digest, read,
                           settings_for_pool, validate)
from play_reference import RAW, fixtures
from run_elo import check_game, game_key, record, reuse_stock, runner


def archived():
    base = read(WINDOWS)
    linux = read(LINUX / "reference.json")
    ref = dict(model=base["model"], settings=settings_for_pool(base["settings"]),
               engines={"Windows": base["settings"]["engine_sha256"],
                        "Linux": linux["settings"]["engine_sha256"]}, rounds=[], games=[])
    for r, path in enumerate([WINDOWS, LINUX / "reference.json", LINUX / "independent_league.json"], 1):
        data = read(path)
        platform = "Windows" if r == 1 else "Linux"
        settings = dict(ref["settings"], engine_sha256=ref["engines"][platform])
        if data["stock_source_sha256"] is not None or data["model"] != ref["model"]:
            raise ValueError(f"{path.name} is not an independent reference")
        stock = reuse_stock(data, settings, fixtures())
        ref["rounds"].append(dict(platform=platform, date=data["date"],
                                  source=path.relative_to(WINDOWS.parent).as_posix(),
                                  evidence="archived game record SHA-256"))
        for key in fixtures():
            row = stock[key]
            ref["games"].append(dict(row, round=r, source_sha256=digest(row)))
    return ref


def verified(folder, key, scenario, observer):
    accepted = read(folder / "score.json")
    profile = folder / accepted["trial"] / f"game-{key[3]:03}"
    config = read(profile / "tests/duel.json")
    expected = deepcopy(scenario)
    expected["player_1"]["position"] = key[3]
    expected["player_2"]["position"] = 3-key[3]
    if config != expected or runner.checksum(profile / "tests/observer.js") != observer:
        raise ValueError(f"Scenario or observer mismatch in {folder.name}")
    log, = (profile / "logs").glob("gamelog_*.log")
    if runner.checksum(log) != accepted["log_sha256"]:
        raise ValueError(f"Log changed in {folder.name}")
    game = record(key, runner.read_result(profile, config, []))
    check_game(key, game)
    if game != accepted["game"] or game_key(game) != key:
        raise ValueError(f"Native result mismatch in {folder.name}")
    return dict(game, source_sha256=accepted["log_sha256"])


def collect():
    ref = archived()
    schedule = fixtures()
    for r in range(4, ROUNDS+1):
        for i, (key, scenario) in enumerate(schedule.items(), 1):
            folder = RAW / f"r{r:02}-{i:02}"
            game = verified(folder, key, scenario, ref["settings"]["observer_sha256"])
            ref["games"].append(dict(game, round=r))
        end = max(p.stat().st_mtime for p in RAW.glob(f"r{r:02}-*/score.json"))
        ref["rounds"].append(dict(platform="Windows", date=str(datetime.fromtimestamp(end).date()),
                                  source=f"r{r:02}", evidence="native game log SHA-256"))
        print(f"Checked round {r} of {ROUNDS}", flush=True)
    ref["sha256"] = digest(ref)
    return validate(ref)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the frozen public file without raw logs")
    args = parser.parse_args()
    if args.check:
        ref = validate(read(REFERENCE))
        if ref["games"][:252] != archived()["games"]:
            raise ValueError("Archived fixtures changed")
    else:
        ref = collect()
        if REFERENCE.exists():
            if read(REFERENCE) != ref:
                raise ValueError("Existing reference differs, refusing to replace it")
        else:
            with REFERENCE.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(ref, out, ensure_ascii=False, indent=2)
                out.write("\n")
    print(len(ref["games"]), ref["sha256"])


if __name__ == "__main__":
    main()
