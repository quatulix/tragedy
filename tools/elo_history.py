"""Record dated Elo benchmarks and rebuild the eight-series timeline."""

import argparse
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from elo import ratings
from elo_reference import (REFERENCE, digest, load_reference, paired_scores, scoring_games,
                           subject_digest)
from elo_timeline import timeline
from summarize_trials import primary_score


ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "validation/elo-history.json"


def timestamp(path):
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="milliseconds")


def point(kind, label, ended, build, games, bots, evidence):
    values = ratings(bots, games)
    tr = values["TRAGEDY"]
    identity = sorted(log for pair in evidence for log in pair["logs"]) if kind == "estimate" else evidence
    return {
        "id": digest([build, kind, identity]), "timestamp": ended, "kind": kind, "label": label,
        "sha256": build, "games": tr["games"], "points": tr["points"],
        "ratings": {name: v["elo"] for name, v in values.items()},
        "se": {name: v["se"] for name, v in values.items()}, "evidence": evidence,
    }


def league_point(data, ended):
    """The match records identify a run across rescoring and output file renames."""
    rows = sorted(scoring_games(data), key=lambda g: (g["map"], g["left"], g["right"], g["leg"]))
    games = [(g["left"], g["right"], g["score"]) for g in rows]
    evidence = ({"subject_digest": subject_digest(rows)} if "reference_sha256" in data
                else {"match_digest": digest(rows)})
    pt = point("league", "Full league", ended, data["tragedy_sha256"], games,
               data["settings"]["bots"], evidence)
    if "reference_sha256" in data:
        pt["subject_digest"] = evidence["subject_digest"]
        pt["pairs"] = paired_scores(rows)
        pt["engine_sha256"] = data["settings"]["engine_sha256"]
    if any(abs(value - data["ratings"][name]["elo"]) > 1e-8 for name, value in pt["ratings"].items()):
        raise ValueError("League scores do not reproduce the published Elo")
    return pt


def estimate(reference, label, build, observations):
    """Fit the same field on stock results plus the benchmark's complete pairs."""
    bots = reference["settings"]["bots"]
    allowed = {m["map"] for m in reference["settings"]["maps"]}
    paired = defaultdict(dict)
    for row in observations:
        if row["map"] not in allowed or row["opponent"] not in bots or row["opponent"] == "TRAGEDY":
            continue
        group = (row["run"], row["map"], row["opponent"], (row["number"] + 1) // 2)
        if row["seat"] not in (1, 2) or row["seat"] in paired[group]:
            raise ValueError(f"Invalid starting position in {group}")
        paired[group][row["seat"]] = row
    pairs = [(k, v) for k, v in sorted(paired.items()) if len(v) == 2]
    if len({k[2] for k, _ in pairs}) < 2:
        return None

    games = [(g["left"], g["right"], g["score"]) for g in reference["games"]
             if "TRAGEDY" not in (g["left"], g["right"])]
    evidence = []
    for (run, level, opponent, number), legs in pairs:
        scores = [legs[seat]["score"] for seat in (1, 2)]
        games.extend(("TRAGEDY", opponent, score) for score in scores)
        evidence.append({"run": run, "map": level, "opponent": opponent, "pair": number,
                         "scores": scores, "logs": [legs[s]["log"] for s in (1, 2)]})
    ended = max(leg["time"] for _, legs in pairs for leg in legs.values())
    return point("estimate", label, ended, build, games, bots, evidence)


def replace(path, text):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write(text)
    Path(tmp.name).replace(path)


def update(points, path=HISTORY, *, migrate_from=None, league=None):
    """Serialize the full read, merge and render when several leagues end at once."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # Replacing JSON changes its file identity. Lock a stable sibling instead
    # and keep that file in place for queued writers. Closing releases the lock,
    # including on exceptions or process exit.
    with path.with_name("." + path.stem + ".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        _merge(points, path, migrate_from, league)


def _merge(points, path, migrate_from, league):
    """Merge by game identity, never by date or package hash alone."""
    reference = load_reference()
    data = {"model": reference["model"], "settings": reference["settings"],
            "reference": REFERENCE.name, "reference_sha256": reference["sha256"],
            "reference_games": len(reference["games"]), "engines": reference["engines"],
            "benchmarks": []}
    if path.exists() and not (migrate_from and path.read_bytes() == migrate_from.read_bytes()):
        previous = json.loads(path.read_bytes())
        if any(previous[k] != data[k] for k in ("settings", "model", "reference_sha256")):
            raise ValueError("The Elo history uses a different reference league")
        data = previous
    known = {p["id"] for p in data["benchmarks"]}

    def reports(p):
        if p["kind"] == "estimate":
            return [log for pair in p["evidence"] for log in pair["logs"]]
        return p.get("reports", [])

    logs = {log for p in data["benchmarks"] for log in reports(p)}
    rounds = {p["subject_digest"]: p["sha256"] for p in data["benchmarks"] if "subject_digest" in p}
    for p in points:
        if p["id"] in known:
            continue
        if p.get("subject_digest") in rounds:
            if rounds[p["subject_digest"]] != p["sha256"]:
                raise ValueError("A league already belongs to a different build")
            continue
        if "subject_digest" in p:
            rounds[p["subject_digest"]] = p["sha256"]
        for log in reports(p):
            if log in logs:
                raise ValueError("A match already belongs to another benchmark")
            logs.add(log)
        data["benchmarks"].append(p)
        known.add(p["id"])
    if not data["benchmarks"]:
        return
    data["benchmarks"].sort(key=lambda p: (datetime.fromisoformat(p["timestamp"]), p["id"]))
    options = dict(reference_games=data["reference_games"]) if path == HISTORY else {}
    svg = timeline(data["benchmarks"], data["settings"], **options)
    replace(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    replace(path.with_suffix(".svg"), svg)
    if path == HISTORY:
        from elo_exports import export
        export(data, path, svg, league)


def record_league(data, batch, path=HISTORY):
    if "reference_sha256" not in data:
        raise ValueError("Only shared-reference leagues can extend the standard history")
    scores = [p for p in batch.glob("*/score.json") if json.loads(p.read_bytes())["left"] == "TRAGEDY"]
    if len(scores) != 28:
        raise ValueError("Incomplete subject round")
    if subject_digest([json.loads(p.read_bytes()) for p in scores]) != subject_digest(data["games"]):
        raise ValueError("Raw scores differ from league")
    pt = league_point(data, max(timestamp(p) for p in scores))
    pt["platform"] = platform_for(pt["engine_sha256"], load_reference())
    update([pt], path, league=data)


def platform_for(engine, ref):
    return next(name for name, value in ref["engines"].items() if engine == value)


def record_benchmark(batches, label=None, path=HISTORY):
    """Import one benchmark from one or more match, release or comparison batches."""
    ref = load_reference()
    settings = ref["settings"]
    opponents = {script: name for name, script in settings["bots"].items() if name != "TRAGEDY"}
    by_build = defaultdict(list)
    for batch in batches:
        meta = json.loads((batch / "summary.json").read_bytes())
        engine = meta["engine_sha256"]
        if engine not in ref["engines"].values():
            continue
        for result in batch.rglob("game-*/result.json"):
            game = json.loads(result.read_bytes())
            if "error" in game or len(game.get("players", [])) != 2:
                continue
            a, b = game["players"]
            if a["script"] != "tragedy.js" or b["script"] not in opponents:
                continue
            profile = result.parent
            config = json.loads((profile / "tests/duel.json").read_bytes())
            if (config["challenge"] not in settings["maps"] or config.get("localHostBot")
                    or [a["slot"], b["slot"]] != [1, 2] or a["team"] == b["team"]
                    or any(config[f"player_{i}"]["difficulty"] != "Medium" for i in (1, 2))):
                continue
            audit = a.get("audit")
            if not audit or audit["peak_second"] > 10 or audit["peak_minute"] > 300:
                continue
            mods = list((profile / "mods/4.7.0/autoload").glob("*.wz"))
            if len(mods) != 1:
                continue
            build = sha256(mods[0].read_bytes()).hexdigest()
            if build not in meta["packages"].values():
                raise ValueError(f"Unexpected package in {profile}")
            log, = (profile / "logs").glob("gamelog_*.log")
            by_build[build, engine].append({
                "map": config["challenge"]["map"], "opponent": opponents[b["script"]],
                "run": profile.parent.relative_to(batch.parent).as_posix(), "number": game["game"],
                "seat": a["position"], "score": primary_score(game), "time": timestamp(result),
                "log": sha256(log.read_bytes()).hexdigest(),
            })
    points = []
    for (build, engine), rows in by_build.items():
        pt = estimate(ref, label or batches[0].name, build, rows)
        if pt:
            points.append(dict(pt, engine_sha256=engine, platform=platform_for(engine, ref)))
    if points:
        update(points, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batches", nargs="+", type=Path, help="directories in a single benchmark")
    parser.add_argument("--label", help="short name of this benchmark")
    args = parser.parse_args()
    record_benchmark(args.batches, args.label)
