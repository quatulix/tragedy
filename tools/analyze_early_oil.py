"""Summarize early oil from compare_builds.py results and their raw journals."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median


CHECKPOINTS = (90, 150, 180, 210, 270, 300, 480)
OIL_COMMAND = "economy/build/A0ResourceExtractor/"
OBSERVER_TAGS = {"BENCH_DERRICK_TRACE", "BENCH_DERRICK", "BENCH_OIL"}


def journal_rows(path, tags):
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            tag, _, payload = line.partition(" ")
            if tag in tags:
                yield tag, json.loads(payload)


def native_rig_counts(logs):
    report, = logs.glob("gamelog_*.log")
    prefix, suffix = "__REPORT__", "__ENDREPORT__"
    counts = {}
    with report.open(encoding="utf-8") as stream:
        for line in stream:
            line = line.rstrip()
            if line.startswith(prefix) and line.endswith(suffix):
                frame = json.loads(line[len(prefix):-len(suffix)])
                second = frame["gameTime"] // 1000
                if second in CHECKPOINTS:
                    counts[second] = next(p["oilRigs"] for p in frame["playerData"] if p["index"] == 1)
                if second >= CHECKPOINTS[-1]:
                    break
    return counts


def derrick_site(row):
    return row["x"], row["y"]


def command_site(row):
    return tuple(map(int, row["key"].removeprefix(OIL_COMMAND).split("/")))


def opening_milestones(commands):
    accepted = [row for row in commands if row["result"] is True]
    return {
        "tower_research": next((row["t"] / 1000 for row in accepted
                                if row["key"].endswith("/R-Defense-Tower01")), None),
        "tower_build": next((row["t"] / 1000 for row in accepted
                             if row["key"].startswith("economy/build/GuardTower1/")), None),
        "halftracks_research": next((row["t"] / 1000 for row in accepted
                                     if row["key"].endswith("/R-Vehicle-Prop-Halftracks")), None),
    }


def last_economy_command(commands, loss):
    last = next((row for row in reversed(commands) if row["result"] is True
                 and row["t"] <= loss["t"] and loss["id"] in row.get("actors", [])), None)
    if last is None:
        return "none"
    if last["key"].startswith(OIL_COMMAND):
        return "derrick_build"
    return last["key"].split("/")[1]


def lifecycle(rows, starts, horizon):
    if not any(tag == "BENCH_DERRICK_TRACE" for tag, _ in rows):
        return {"trace": "unavailable"}

    traces = defaultdict(dict)
    completed_ids = set()
    checks = []
    for tag, row in rows:
        if tag == "BENCH_DERRICK" and row["slot"] == 1:
            traces[row["id"]][row["event"]] = row
            if row["event"] == "completed":
                completed_ids.add(row["id"])
            if row["event"] == "destroyed":
                completed_ids.discard(row["id"])
        if tag == "BENCH_OIL" and row["t"] < horizon:
            actual = next(player["completedOil"] for player in row["players"] if player["slot"] == 1)
            checks.append(actual == len(completed_ids))

    matches = []
    for trace in traces.values():
        foundation = trace.get("foundation_seen")
        completed = trace.get("completed")
        destroyed = trace.get("destroyed")
        first_event = min(trace.values(), key=lambda event: event["t"])
        site = derrick_site(first_event)
        lost_before = max((other["destroyed"]["t"] for other in traces.values()
                           if "destroyed" in other and derrick_site(other["destroyed"]) == site
                           and other["destroyed"]["t"] < first_event["t"]), default=-1)
        first_command = next((t for t in starts[site] if lost_before < t <= first_event["t"]), None)
        matches.append({"site": site, "command_ms": first_command,
                        "foundation_seen_ms": foundation["t"] if foundation else None,
                        "completed_ms": completed["t"] if completed else None,
                        "destroyed_ms": destroyed["t"] if destroyed else None})

    # The configured no-base scenarios start with zero rigs. Verify exact events against
    # completed-count samples before using their lifecycle metrics.
    return {"trace": "reconciled" if checks and all(checks) else "inconsistent",
            "horizon_ms": horizon, "derricks": sorted(matches, key=lambda row: row["site"])}


def analyze_match(batch, match):
    row = {key: match[key] for key in ("case", "build", "game", "pair", "status")}
    if "error" in match:
        return dict(row, error=match["error"])

    player = match["players"][0]
    profile = batch / row["case"] / row["build"] / match["profile"]
    territory = match["territory"]["tragedy"]
    horizon = min(480000, round(match["sim_seconds"] * 1000))
    states, commands = [], []
    for tag, event in journal_rows(profile / "logs/tragedy.1.log", {"TRSTATE", "TRGEST"}):
        if tag == "TRSTATE" and "oil" in event and event["t"] // 1000 <= 480:
            states.append(event)
        if (tag == "TRGEST" and event["t"] < horizon and event["step"] == "command"
                and event["key"].startswith("economy/")):
            commands.append(event)

    attempts = [command for command in commands if command["key"].startswith(OIL_COMMAND)]
    starts = defaultdict(list)
    for command in attempts:
        if command["result"] is True:
            starts[command_site(command)].append(command["t"])
    observer_rows = list(journal_rows(profile / "logs/observer.0.log", OBSERVER_TAGS))
    samples = [(frame["t"], p["completedOil"]) for tag, frame in observer_rows if tag == "BENCH_OIL"
               for p in frame["players"] if p["slot"] == 1 and frame["t"] // 1000 <= 480]
    completed_counts = {t // 1000: count for t, count in samples}
    opponent_counts = {frame["t"] // 1000: p["completedOil"] for tag, frame in observer_rows
                       if tag == "BENCH_OIL" for p in frame["players"] if p["slot"] == 2}
    native_counts = native_rig_counts(profile / "logs")
    checkpoints = {}
    for deadline in CHECKPOINTS:
        reached = deadline * 1000 <= horizon
        known = next((r["oil"] for r in reversed(states) if r["t"] // 1000 <= deadline), None)
        sites = sum(times[0] < deadline * 1000 for times in starts.values())
        checkpoints[str(deadline)] = {"known_oil": known if reached else None,
                                      "sites_with_accepted_build": sites if reached else None,
                                      "native_rigs": native_counts.get(deadline),
                                      "completed_derricks": completed_counts.get(deadline),
                                      "opponent_completed_derricks": opponent_counts.get(deadline)}
    observed = [count for _, count in samples]
    changes = [after - before for before, after in zip([0, *observed], observed)]
    first_discovery = next((state["t"] / 1000 for state in states if state["oil"] > states[0]["oil"]), None)
    return dict(row, score=match["score"], position=player["position"], sim_seconds=match["sim_seconds"],
                input_audit=player["audit"], territory=territory, checkpoints=checkpoints,
                first_new_oil_sample_seconds=first_discovery,
                first_accepted_order_seconds=opening_milestones(commands),
                derrick_build_commands_accepted=sum(map(len, starts.values())),
                derrick_build_commands_rejected=sum(command["result"] is False for command in attempts),
                derrick_completions_lower_bound=sum(change for change in changes if change > 0) if observed else None,
                derrick_losses_lower_bound=-sum(change for change in changes if change < 0) if observed else None,
                truck_losses_by_last_economy_command=dict(Counter(last_economy_command(commands, loss)
                                                                 for loss in territory["constructor_losses"])),
                **lifecycle(observer_rows, starts, horizon))


def summarize(rows):
    scored = [row for row in rows if "score" in row]
    scores = Counter(row["score"] for row in scored)
    checkpoint_medians = {}
    for time in map(str, CHECKPOINTS):
        checkpoint_medians[time] = {field: metric(row["checkpoints"][time][field] for row in scored)
                                    for field in ("known_oil", "sites_with_accepted_build", "native_rigs",
                                                  "completed_derricks", "opponent_completed_derricks")}
    order_medians = {field: metric(row["first_accepted_order_seconds"][field] for row in scored)
                     for field in ("tower_research", "tower_build", "halftracks_research")}
    audits = [row["input_audit"] for row in scored]
    exact = [row for row in scored if row["trace"] == "reconciled"]
    command_to_foundation, command_to_completion, completed_life_when_destroyed = [], [], []
    completed = destroyed_unfinished = 0
    eligible, survived = Counter(), Counter()
    for row in exact:
        for derrick in row["derricks"]:
            command = derrick["command_ms"]
            foundation = derrick["foundation_seen_ms"]
            built = derrick["completed_ms"]
            dead = derrick["destroyed_ms"]
            if command is not None and foundation is not None:
                command_to_foundation.append((foundation - command) / 1000)
            if built is None:
                destroyed_unfinished += dead is not None
                continue
            completed += 1
            if dead is not None:
                completed_life_when_destroyed.append((dead - built) / 1000)
            if command is not None:
                command_to_completion.append((built - command) / 1000)
            for seconds in (60, 120, 180):
                followup = built + seconds * 1000
                if followup <= row["horizon_ms"]:
                    eligible[seconds] += 1
                    survived[seconds] += dead is None or followup <= dead

    losses = Counter()
    for row in scored:
        losses.update(row["truck_losses_by_last_economy_command"])
    return {"scored": len(scored), "technical_failures": len(rows) - len(scored),
            "wins": scores[1], "draws_or_timeouts": scores[0.5], "losses": scores[0],
            "completed_oil_3_to_8m": metric(row["territory"]["completed_oil_mean_3_to_8m"] for row in scored),
            "truck_losses_by_8m": sum(row["territory"]["constructors_lost_by_8m"] for row in scored),
            "truck_losses_by_last_economy_command": dict(losses), "checkpoint_medians": checkpoint_medians,
            "first_accepted_order_seconds": order_medians,
            "input_audit": {"gestures": sum(audit["gestures"] for audit in audits),
                            "peak_second": max((audit["peak_second"] for audit in audits), default=0),
                            "peak_minute": max((audit["peak_minute"] for audit in audits), default=0)},
            "median_completions_lower_bound": metric(row["derrick_completions_lower_bound"] for row in scored),
            "median_losses_lower_bound": metric(row["derrick_losses_lower_bound"] for row in scored),
            "accepted_builds": sum(row["derrick_build_commands_accepted"] for row in scored),
            "rejected_builds": sum(row["derrick_build_commands_rejected"] for row in scored),
            "life_cycle": {"games_reconciled": len(exact), "completed": completed,
                           "destroyed_unfinished": destroyed_unfinished,
                           "destroyed_after_completion": len(completed_life_when_destroyed),
                           "hold_seconds_of_destroyed": metric(completed_life_when_destroyed),
                           "retention_after_seconds": {str(seconds): {"eligible": eligible[seconds],
                                                                      "survived": survived[seconds]}
                                                       for seconds in (60, 120, 180)},
                           "command_to_foundation_seen_seconds": metric(command_to_foundation),
                           "command_to_completion_seconds": metric(command_to_completion)}}


def metric(samples):
    observed = [sample for sample in samples if sample is not None]
    return {"median": round(median(observed), 4) if observed else None, "n": len(observed)}


def load_batch(batch):
    summary = json.loads((batch / "summary.json").read_bytes())
    if summary["phase"] not in ("calibration", "heldout") or len(summary["matches"]) != summary["games_requested"]:
        raise ValueError(f"{batch}: expected a finished calibration or heldout comparison")
    matches = [analyze_match(batch, match) for match in summary["matches"]]
    results = {case: {build: summarize([row for row in matches if row["case"] == case and row["build"] == build])
                      for build in summary["packages"]} for case in summary["cases"]}
    return {"run": batch.name, "phase": summary["phase"], "engine_sha256": summary["engine_sha256"],
            "packages": summary["packages"], "cases": summary["cases"], "results": results, "matches": matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batches", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, help="write to this JSON file instead of stdout")
    args = parser.parse_args()
    runs = [load_batch(batch) for batch in args.batches]
    groups = defaultdict(list)
    for run in runs:
        for row in run["matches"]:
            checksum = run["packages"][row["build"]]
            groups[row["case"], checksum, "all"].append(row)
            if "position" in row:
                groups[row["case"], checksum, str(row["position"])].append(row)
    comparisons = [dict(case=case, sha256=checksum, position=seat, **summarize(rows))
                   for (case, checksum, seat), rows in sorted(groups.items())]
    result = json.dumps({"runs": runs, "summary": comparisons}, indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
