"""Compare two frozen TRAGEDY builds in side-balanced native headless duels."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
from statistics import median
import sys
import tempfile
import time
from zipfile import ZipFile

from summarize_trials import primary_score, strategic_events
from elo_history import record_benchmark


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/04-testing"))
import run_matches as runner


PHASES = {
    "calibration": {
        "gamma-semperfi": (runner.HERE / "gamma-stock.json", "semperfi.js"),
        "gamma-cobra": (runner.HERE / "gamma-stock.json", "Cobra.js"),
        "gamma-nullbot": (runner.HERE / "gamma-stock.json", "nb_generic.js"),
    },
    "heldout": {
        "monocot-nexus": (ROOT / "tests/scenarios/monocot.json", "nexus.js"),
    },
    "direct": {
        "gamma-direct": (runner.HERE / "gamma-stock.json", "tragedy_previous.js"),
        "monocot-direct": (ROOT / "tests/scenarios/monocot.json", "tragedy_previous.js"),
    },
}
CHECKPOINTS = (60, 120, 240, 360, 480)
METRICS = {"oil": "oilRigs", "droids": "droids", "built": "droidsBuilt", "power": "power"}
SLOTS = {1: "tragedy", 2: "opponent"}
OIL_WINDOW = (180, 480)
OIL_INTERVAL = 30


def load_scenario(path, opponent):
    scenario = json.loads(path.read_bytes())
    for slot, bot in [(1, "tragedy.js"), (2, opponent)]:
        scenario[f"player_{slot}"].update(ai=f"multiplay/skirmish/{bot}",
                                          name=Path(bot).stem, difficulty="Medium")
    return scenario


def namespace_baseline(package, destination):
    """Keep the old gameplay modules byte-for-byte under a second script name."""
    original = "multiplay/skirmish/tragedy"
    aliased = original + "_previous"
    with ZipFile(package) as source, ZipFile(destination, "w") as output:
        for info in source.infolist():
            name = info.filename
            data = source.read(info)
            if name == original + ".js":
                data = data.replace(("/" + original + "/").encode(), ("/" + aliased + "/").encode())
                info.filename = aliased + ".js"
            elif name == original + ".json":
                descriptor = json.loads(data)
                descriptor["AI"].update(name="TRAGEDY Previous", js="tragedy_previous.js")
                data = (json.dumps(descriptor, indent=2) + "\n").encode()
                info.filename = aliased + ".json"
            elif name.startswith(original + "/"):
                info.filename = aliased + name[len(original):]
            output.writestr(info, data)


def checkpoint_frames(profile):
    """Use native spectator reports, with no look-ahead after a premature defeat."""
    filename, = (profile / "logs").glob("gamelog_*.log")
    prefix, suffix = "__REPORT__", "__ENDREPORT__"
    checkpoints = {}
    with filename.open(encoding="utf-8") as report:
        for line in report:
            line = line.rstrip()
            if line.startswith(prefix) and line.endswith(suffix):
                frame = json.loads(line[len(prefix):-len(suffix)])
                seconds = frame["gameTime"] // 1000
                if seconds in CHECKPOINTS:
                    checkpoints[str(seconds)] = {
                        SLOTS[player["index"]]: {label: player[field] for label, field in METRICS.items()}
                        for player in frame["playerData"] if player["index"] in SLOTS
                    }
                if seconds >= CHECKPOINTS[-1]:
                    break
    return checkpoints


def territory_metrics(profile, match):
    """Use a separate read-only referee journal for completed rigs and truck deaths."""
    journal = profile / "logs" / "observer.0.log"
    if not journal.is_file():
        return {}
    samples = {name: {} for name in SLOTS.values()}
    lost = {name: {} for name in SLOTS.values()}
    with journal.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if line.startswith("BENCH_OIL "):
                row = json.loads(line[len("BENCH_OIL "):])
                second = row["t"] // 1000
                for player in row["players"]:
                    if player["slot"] in SLOTS:
                        samples[SLOTS[player["slot"]]][second] = player["completedOil"]
            elif line.startswith("BENCH_CONSTRUCTOR_LOSS "):
                row = json.loads(line[len("BENCH_CONSTRUCTOR_LOSS "):])
                if row["slot"] in SLOTS:
                    lost[SLOTS[row["slot"]]].setdefault(row["id"], row)

    if not any(samples.values()):
        return {}

    first, last = OIL_WINDOW
    observed_end = min(last, match["sim_seconds"])
    expected = [s for s in range(first, last, OIL_INTERVAL) if s < observed_end]
    result = {}
    for player in match["players"]:
        name = SLOTS[player["slot"]]
        zeros_after_defeat = player["outcome"] == "loser" and observed_end < last
        measured_end = last if zeros_after_defeat else observed_end
        measured_seconds = max(0, measured_end - first)
        complete = all(s in samples[name] for s in expected)
        oil_seconds = (sum(samples[name][s] * (min(s + OIL_INTERVAL, observed_end) - s) for s in expected)
                       if complete and measured_seconds else None)
        result[name] = {
            "completed_oil": {str(s): count for s, count in sorted(samples[name].items()) if first <= s <= last},
            "completed_oil_mean_3_to_8m": round(oil_seconds / measured_seconds, 4) if oil_seconds is not None else None,
            "completed_oil_minutes_3_to_8m": round(oil_seconds / 60, 4) if oil_seconds is not None else None,
            "observed_window_seconds": round(max(0, observed_end - first), 3),
            "zeros_after_defeat": zeros_after_defeat,
            "constructors_lost_by_8m": len(lost[name]),
            "constructor_losses": list(lost[name].values()),
        }
    return result


def collect_match(number, folder, engine, scenario, packages, timeout, started):
    match = runner.play(number, folder, engine, scenario, packages, None, timeout, started)
    match["pair"] = (number + 1) // 2
    if "error" not in match:
        profile = folder / match["profile"]
        match["score"] = primary_score(match)
        match["checkpoints"] = checkpoint_frames(profile)
        match["strategy"] = strategic_events(profile, match["players"])
        if territory := territory_metrics(profile, match):
            match["territory"] = territory
    return match


def aggregate(matches, subject="tragedy"):
    scored = [match for match in matches if "score" in match]
    is_baseline_slot = subject == "opponent"
    scores = [1 - match["score"] if is_baseline_slot else match["score"] for match in scored]
    audits = [match["players"][int(is_baseline_slot)]["audit"] for match in scored]
    opponent = "tragedy" if is_baseline_slot else "opponent"
    perspectives = {"tragedy": subject, "opponent": opponent}
    checkpoints = {}
    for seconds in map(str, CHECKPOINTS):
        frames = [match["checkpoints"][seconds] for match in scored if seconds in match["checkpoints"]]
        if frames:
            checkpoints[seconds] = {
                "sample_size": len(frames),
                **{label: {metric: median(frame[name][metric] for frame in frames) for metric in METRICS}
                   for label, name in perspectives.items()},
            }
    territory = {}
    for label, name in perspectives.items():
        values = [match["territory"][name] for match in scored if name in match.get("territory", {})]
        territory[label] = {}
        for metric in ("completed_oil_mean_3_to_8m", "completed_oil_minutes_3_to_8m", "constructors_lost_by_8m"):
            samples = [value[metric] for value in values if value[metric] is not None]
            territory[label][metric] = {"median": median(samples) if samples else None, "sample_size": len(samples)}
    return {
        "games": len(matches), "wins": scores.count(1), "draws_or_timeouts": scores.count(0.5),
        "losses": scores.count(0), "technical_failures": len(matches) - len(scored),
        "points_per_scored_game": round(sum(scores) / len(scores), 4) if scores else None,
        "outcomes": dict(Counter(match["status"] for match in matches)),
        "checkpoint_medians": checkpoints,
        "territory_medians": territory,
        "input_audit": {"gestures": sum(audit["gestures"] for audit in audits),
                        "peak_second": max((audit["peak_second"] for audit in audits), default=0),
                        "peak_minute": max((audit["peak_minute"] for audit in audits), default=0)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="comparison build archive")
    parser.add_argument("--candidate", type=Path, required=True, help="candidate build archive")
    parser.add_argument("--phase", choices=PHASES, required=True)
    parser.add_argument("--case", action="append", help="case within the phase, repeatable; defaults to all cases")
    parser.add_argument("--pairs", type=runner.positive_int, default=4, help="starting-position pairs per case and build")
    parser.add_argument("--jobs", type=runner.positive_int, default=4)
    parser.add_argument("--wall-timeout", type=runner.positive_int, default=180, help="real seconds per engine process")
    parser.add_argument("--engine", type=Path, help=runner.ENGINE_HELP)
    parser.add_argument("--output", type=Path, default=runner.HERE / "runs", help="parent of the new comparison directory")
    args = parser.parse_args()
    engine = runner.resolve_engine(parser, args.engine)
    phase = PHASES[args.phase]
    selected = args.case or list(phase)
    if len(set(selected)) != len(selected) or not set(selected).issubset(phase):
        parser.error(f"select distinct cases for {args.phase}: {', '.join(phase)}")
    sources = {"baseline": args.baseline, "candidate": args.candidate}
    if any(not p.is_file() or p.suffix.lower() not in (".wz", ".zip") for p in sources.values()):
        parser.error("--baseline and --candidate require existing .wz or .zip archives")

    args.output.mkdir(parents=True, exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix=f"compare-{args.phase}-", dir=args.output)).resolve()
    packages = {}
    for label, archive in sources.items():
        package = batch / "frozen" / label / "TRAGEDY.wz"
        package.parent.mkdir(parents=True)
        shutil.copyfile(archive, package)
        packages[label] = package
    direct = args.phase == "direct"
    schedules = {label: [package] for label, package in packages.items()}
    if direct:
        challenger = batch / "frozen" / "baseline" / "TRAGEDY-Previous.wz"
        namespace_baseline(packages["baseline"], challenger)
        packages["baseline_namespaced"] = challenger
        schedules = {"direct": [packages["candidate"], challenger]}

    scenarios = {case: load_scenario(*phase[case]) for case in selected}
    for case, scenario in scenarios.items():
        (batch / case).mkdir()
        runner.write_json(batch / case / "scenario.json", scenario)

    totals = 2 * args.pairs * len(scenarios) * len(schedules)
    summary = {
        "phase": args.phase, "pairs_per_case_and_build": args.pairs, "cases": scenarios,
        "engine": str(engine), "engine_sha256": runner.checksum(engine),
        "packages": {label: runner.checksum(path) for label, path in packages.items()},
        "jobs": min(args.jobs, totals), "wall_timeout": args.wall_timeout, "games_requested": totals,
        "matches": [],
    }
    runner.write_json(batch / "summary.json", summary)
    print(batch, flush=True)
    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=summary["jobs"]) as pool:
        work = {}
        for pair in range(args.pairs):
            numbers = (2 * pair + 1, 2 * pair + 2)
            for case, scenario in scenarios.items():
                for number in numbers:
                    # Interleave builds per seat and reverse their launch order in the return game.
                    builds = list(schedules) if (pair + number) % 2 else list(reversed(schedules))
                    for label in builds:
                        future = pool.submit(collect_match, number, batch / case / label, engine, scenario,
                                             schedules[label], args.wall_timeout, started)
                        work[future] = (case, label)
        for future in as_completed(work):
            case, label = work[future]
            match = future.result()
            match.update(case=case, build=label)
            summary["matches"].append(match)
            status = match.get("score", match.get("error"))
            print(f"{len(summary['matches'])}/{totals} {case} {label} game {match['game']} "
                  f"{match['status']} {status}", flush=True)
    summary["matches"].sort(key=lambda m: (m["case"], m["game"], m["build"]))
    summary["results"] = {}
    for case in scenarios:
        summary["results"][case] = {}
        case_matches = [m for m in summary["matches"] if m["case"] == case]
        for label in sources:
            if direct:
                result = aggregate(case_matches, subject="opponent" if label == "baseline" else "tragedy")
            else:
                result = aggregate([m for m in case_matches if m["build"] == label])
            summary["results"][case][label] = result
            print(f"{case} {label}: {result['wins']} wins, {result['draws_or_timeouts']} draws/timeouts, "
                  f"{result['losses']} losses, {result['technical_failures']} technical failures")
    summary["wall_seconds"] = round(time.monotonic() - started, 2)
    runner.write_json(batch / "summary.json", summary)
    if not direct and len(selected) >= 2:
        record_benchmark([batch])
    return int(any("error" in match for match in summary["matches"]))


if __name__ == "__main__":
    sys.exit(main())
