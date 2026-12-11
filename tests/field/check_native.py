"""Run field scenarios against unchanged production bot sources in a local Warzone 4.7.0 process."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def records(path, prefix):
    return [json.loads(line[len(prefix):]) for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith(prefix)]


def package(profile, release=None):
    mods = profile / "mods/4.7.0/autoload"
    mods.mkdir(parents=True)
    sources = {}
    with ZipFile(mods / "field.wz", "w") as archive:
        if release:
            with ZipFile(release) as published:
                production = {name: published.read(name) for name in published.namelist()
                              if name.startswith("multiplay/skirmish/") and not name.endswith("/")}
        else:
            production = {src.relative_to(ROOT).as_posix(): src.read_bytes()
                          for src in (ROOT / "multiplay/skirmish").rglob("*") if src.is_file()}
        for name, data in production.items():
            archive.writestr(name, data)
            sources[name] = hashlib.sha256(data).hexdigest()
        for bot in ("field", "stationary"):
            archive.writestr(f"multiplay/skirmish/{bot}.json",
                             json.dumps({"AI": {"name": bot, "js": bot + ".js", "tip": bot}}))
        archive.write(HERE / "telemetry.js", "multiplay/skirmish/field.js")
        archive.writestr("multiplay/skirmish/stationary.js", "function eventStartLevel() {}")
    return hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()


def run(engine, profile, case, release=None):
    tests = profile / "tests"
    tests.mkdir(parents=True)
    source_digest = package(profile, release)
    config = json.loads((ROOT / "research/04-testing/gamma-stock.json").read_bytes())
    config["scripts"]["extra"] = "referee.js"
    if case == "recovery":
        config["challenge"]["techLevel"] = 3
    for slot, bot in [(1, "field"), (2, "stationary")]:
        config[f"player_{slot}"].update(ai="multiplay/skirmish/" + bot + ".js", difficulty="Medium")
    (tests / "field.json").write_text(json.dumps(config), encoding="utf-8")
    referee = (HERE / "referee.js").read_text(encoding="utf-8")
    (tests / "referee.js").write_text("const FIELD_CASE = " + json.dumps(case) + ";\n" + referee, encoding="utf-8")
    with (profile / "console.txt").open("wb") as stream:
        subprocess.run([str(engine), f"--configdir={profile}", "--skirmish=field.json", "--autogame", "--headless",
                        "--nosound", "--gamelog-output=log", "--gametimelimit=30"],
                       check=True, timeout=100, stdout=stream, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return read_evidence(profile, case, source_digest, release)


def read_evidence(profile, case, source_digest, release):
    logs = profile / "logs"
    report_file = next(logs.glob("gamelog_*.log"))
    end = next(json.loads(line.removeprefix("__REPORTextended__").removesuffix("__ENDREPORTextended__"))
               for line in report_file.read_text(encoding="utf-8").splitlines() if line.startswith("__REPORTextended__"))
    if end["game"]["version"] != "4.7.0":
        raise ValueError(f"Expected 4.7.0, got {end['game']['version']}")
    own = logs / "field.1.log"
    referee = logs / "referee.0.log"
    ids, = records(referee, "FIELD_FIXTURE ")
    for update in records(referee, "FIELD_DEPLOY "):
        ids.update(update)
    anchors, = records(referee, "FIELD_ANCHORS ")
    world = records(referee, "FIELD_WORLD ")
    plans = records(own, "FIELD_PLAN ")
    states = records(own, "TRSTATE ")
    errors = [line for log in logs.glob("WZlog-*.txt") for line in log.read_text(encoding="utf-8").splitlines()
              if "Uncaught exception" in line or "Synch error" in line]
    if errors or records(own, "TRORDERERROR "):
        raise AssertionError(f"Native script, order or sync error: {errors}")
    gestures = [g for g in records(own, "TRGEST ") if g["result"] is True]
    if case == "recovery":
        details = recovery(ids, records(referee, "FIELD_RECOVERY_SETUP "), world, gestures,
                           records(own, "FIELD_ENGINEER "), records(own, "FIELD_COMPLETION "))
    else:
        details = {"service": service, "coordination": coordination, "air-profile": air_profile,
                   "ground-pressure": ground_pressure}[case](
            ids, anchors, world, plans, gestures, states)
    result = {"scenario": case, "engine": end["game"]["version"], "map": end["game"]["mapName"],
              "productionTreeSHA256": source_digest, "evidence": details}
    if release:
        result["releasePackageSHA256"] = hashlib.sha256(release.read_bytes()).hexdigest()
    return result


def first(rows, predicate, description):
    row = next((row for row in rows if predicate(row)), None)
    if row is None:
        raise AssertionError(description)
    return row


def recovery(ids, setups, world, gestures, built, completions):
    setup, = setups
    assert (setup["structures"], setup["trackedFactories"], setup["readyCyborgFactories"], setup["tech"]) == (1, 0, 1, 3)
    design = first(setup["templates"], lambda t: t["body"] == "CyborgLightBody" and
                   t["propulsion"] == "CyborgLegs" and t["construct"] == "CyborgSpade", "Missing stock engineer design")
    factory = ids["cyborgFactory"][2]
    # removeObject is queued. A count in the same setup tick can still contain
    # both original trucks. Verify the empty constructor roster in the following
    # simulation snapshots before attributing a factory action to recovery.
    empty = first(world, lambda w: w["t"] > setup["t"] and not w["constructors"], "Original trucks still present")
    engineer = first(built, lambda u: u["factory"] == factory and u["t"] > empty["t"] and u["propulsion"] == "CyborgLegs"
                     and u["body"] == "CyborgLightBody", "No native engineer completion from the surviving factory")
    produced = first(reversed(gestures), lambda g: empty["t"] <= g["t"] < engineer["t"] and g["kind"] == "produce"
                     and g["actors"] == [factory], "No successful production gesture at the surviving cyborg factory")
    assert all(not w["constructors"] for w in world if empty["t"] <= w["t"] < engineer["t"])
    assert not any(g["kind"] == "build" and setup["t"] < g["t"] < engineer["t"] for g in gestures)
    order = first(gestures, lambda g: g["kind"] == "build" and g["t"] >= engineer["t"] and
                  g["actors"] == [engineer["id"]], "New engineer never received a successful build gesture")
    native = first(world, lambda w: w["t"] >= order["t"] and any(d["id"] == engineer["id"] and
                   d["building"] for d in w["constructors"]), "No corresponding native construction order")
    _, _, building_stat, x, y = order["key"].split("/")
    completed = first(completions, lambda s: s["t"] >= native["t"] and s["builder"] == engineer["id"]
                      and (s["x"], s["y"]) == (int(x), int(y)),
                      "Engineer did not complete its construction")
    return {"openingPower": setup["power"], "tech": setup["tech"], "initialBuildings": setup["structures"],
            "initialVehicleFactories": setup["trackedFactories"], "zeroConstructorsVerifiedFromMs": empty["t"],
            "design": design["id"], "productionGestureMs": produced["t"], "constructed": building_stat, "buildKey": order["key"],
            "engineerCompletedMs": engineer["t"], "buildGestureMs": order["t"], "nativeBuildObservedMs": native["t"],
            "firstCompletionByEngineer": completed}


def service(ids, anchors, world, plans, gestures, states):
    ground, air = ids["patient"][2], ids["aircraft"][2]
    repair = first(gestures, lambda g: g["actors"] == [ground] and g["kind"] == "repair", "Missing RTR gesture")
    rearm = first(gestures, lambda g: g["actors"] == [air] and g["kind"] == "rearm", "Missing pad gesture")
    pad = ids["pad"][2]
    first(plans, lambda p: p["parked"].get(str(air)) == pad, "Missing reservation for own pad")
    stable = first(plans, lambda p: p["hurt"].get(str(ground), {}).get("stable") is not None,
                   "Missing repair stability interval")["hurt"][str(ground)]["stable"]
    result = {}
    # Native 4.7.0 orderdef.h values are read independently from the referee:
    # RTR = 14, REARM = 32. The ordinary engine handles arrival and healing.
    for key, obj_id, order, action, facility in [
            ("patient", ground, 14, repair, "shop"), ("aircraft", air, 32, rearm, "pad")]:
        building = anchors[facility]
        initial = anchors[key]
        assert initial["health"] < 48 and math.dist((initial["x"], initial["y"]),
                                                    (building["x"], building["y"])) > 2
        travel = first(world, lambda w: w["t"] >= action["t"] and w["units"][key][3] == order,
                       f"Missing native service order for {key}")
        healed = first(world, lambda w: w["t"] >= travel["t"] and w["units"][key][2] >= 85
                       and math.dist(w["units"][key][:2], (building["x"], building["y"])) <= 3,
                       f"No native recovery at the facility for {key}")
        rejoin = first(gestures, lambda g: obj_id in g["actors"] and g["kind"] in {"move", "scout", "attack"}
                       and g["t"] > action["t"], f"No return to a field order for {key}")
        assert rejoin["t"] >= healed["t"] - 500  # independent oracle samples every 500 ms
        if key == "patient":
            assert rejoin["t"] - stable >= 3000, (stable, rejoin["t"])
        first(world, lambda w: w["t"] > rejoin["t"] and
              math.dist(w["units"][key][:2], (building["x"], building["y"])) > 3, f"{key} did not leave the facility")
        result[key] = {"initialHPPercent": round(initial["health"], 2), "gestureMs": action["t"],
                       "nativeOrder": order, "nativeOrderSeenMs": travel["t"], "atLeast85PercentAtFacilityMs": healed["t"],
                       "firstNewFieldOrderMs": rejoin["t"], "newOrder": rejoin["kind"]}
    result["groundStableFromMs"] = stable
    return result


def coordination(ids, anchors, world, plans, gestures, states):
    near = {ids[f"near{i}"][2] for i in range(3)}
    far = {ids[f"far{i}"][2] for i in range(3)}
    scheduled = first(plans, lambda p: any(max(o["starts"].values()) - min(o["starts"].values()) > 1000
                                           for o in p["operations"].values()), "Missing staggered rendezvous")
    key, op = next((k, o) for k, o in scheduled["operations"].items()
                   if max(o["starts"].values()) - min(o["starts"].values()) > 1000)
    early, late = sorted(op["starts"], key=op["starts"].get)
    assert set(scheduled["squads"][early]) == far and set(scheduled["squads"][late]) == near
    target = anchors["target"]
    coordinate = f"{target['x']},{target['y']}"
    def destination(g):
        # A paid final gesture has its actual target stored in the production
        # order journal. Read it on the next telemetry sample of the same key.
        following = (p for p in plans if g["t"] <= p["t"] <= g["t"] + 400)
        for p in following:
            order = p["orders"].get(g["key"])
            if order and order["signature"].startswith(g["kind"] + "|"):
                return order["signature"].rsplit("|", 1)[-1]
        return None

    def towards(g, members):
        return (set(g["actors"]) == members and g["t"] >= min(op["starts"].values())
                and g["kind"] in {"scout", "move", "attack"}
                and destination(g) in {coordinate, "id=" + key.split("/", 1)[0]})
    far_start = first(gestures, lambda g: towards(g, far), "Far group never paid for the approach")
    near_start = first(gestures, lambda g: towards(g, near), "Near group never paid for the approach")
    for action, release in [(far_start, op["starts"][early]), (near_start, op["starts"][late])]:
        assert 0 <= action["t"] - release <= 2000, ("Approach outside its release window", action["t"], release)
    assert far_start["t"] < op["starts"][late], (far_start["t"], op["starts"][late])
    assert any(p["t"] > scheduled["t"] and p["t"] < op["starts"][late] and not p["contacts"] for p in plans), (
        "Fixture did not exercise temporary loss of the target")
    # Distinct UI selections have distinct issue times. Verify that both groups
    # subsequently engage the same reacquired contact, and report actual skew.
    first_together = None
    for g in gestures:
        if g["kind"] != "attack" or set(g["actors"]) != far or g["t"] < near_start["t"]:
            continue
        ticket = destination(g)
        companion = next((other for other in gestures if other["kind"] == "attack" and set(other["actors"]) == near
                          and abs(other["t"] - g["t"]) < 10000 and destination(other) == ticket), None)
        if ticket and ticket.startswith("id=") and companion:
            first_together = (g, companion)
            break
    assert first_together, "No shared live-object command after approach"
    a, b = first_together
    verified = first(world, lambda w: w["t"] >= max(a["t"], b["t"]) and
                     all(w["units"][name + str(i)][3] == 3 for name in ("far", "near") for i in range(3)),
                     "Both native groups did not enter DORDER_ATTACK")
    in_range = {}
    fired = {}
    for group in ("far", "near"):
        in_range[group] = first(world, lambda w: w["t"] > far_start["t"] and sum(
            name in w["units"] and math.dist(w["units"][name][:2], (target["x"], target["y"])) <= 7.5
            for name in (group + str(i) for i in range(3))) >= 2, f"{group} did not reach firing range")["t"]
        shots = [unit[5] for w in world for name, unit in w["units"].items()
                 if name.startswith(group) and unit[5] and unit[5] > min(op["starts"].values())]
        fired[group] = min(shots) if shots else None
    hit = next((w["t"] for w in world if w["targetHealth"] is not None
                and w["targetHealth"] < anchors["target"]["health"]), None)
    assert hit is not None and all(fired.values()), "Missing native shots or target damage"
    return {"plannedDeparturesMs": [op["starts"][early], round(op["starts"][late], 3)],
            "paidApproachMs": [far_start["t"], near_start["t"]], "sameTargetAttackMs": [a["t"], b["t"]],
            "allSixInNativeAttackMs": verified["t"], "firstMajorityWithin7_5TilesMs": in_range,
            "firstNativeShotMs": fired, "firstTargetDamageSampleMs": hit, "targetTile": [target["x"], target["y"]]}


def air_profile(ids, anchors, world, plans, gestures, states):
    observed = first(plans, lambda p: p["contacts"].count("vtol") >= 2 and "pad" in p["contacts"],
                     "No visible air evidence")
    assert all(not p["air"] or not p["air"]["active"] for p in plans if p["t"] <= observed["t"])
    active = first(plans, lambda p: p["air"] and p["air"]["active"], "Air profile never activated")
    assert active["t"] > observed["t"] > 12000
    before = first(states, lambda s: s["t"] < 12000 and s["needs"]["antiAir"] == 0, "No zero-demand baseline")
    after = first(states, lambda s: s["t"] >= observed["t"] and s["needs"]["antiAir"] > 0, "No demand change")
    return {"initialMeasuredMs": before["t"], "initialAntiAirNeed": 0, "opticalEvidenceMs": observed["t"],
            "seen": sorted(observed["contacts"]), "firstPositiveNeedSampleMs": after["t"],
            "antiAirNeed": after["needs"]["antiAir"], "airProfileActiveMs": active["t"]}


def ground_pressure(ids, anchors, world, plans, gestures, states):
    target = ids["target"][2]
    shots = {}
    for key in ("enemyGround1", "enemyGround2"):
        fired = first(world, lambda w: key in w["units"] and (w["units"][key][5] or 0) > 12000,
                      f"Missing native shot from {key}")
        shots[key] = fired["units"][key][5]
    damaged = first(world, lambda w: w["targetHealth"] is not None and w["targetHealth"] < anchors["target"]["health"],
                    "Missing native damage to the friendly generator")
    assert min(shots.values()) <= damaged["t"]

    visible = [p for p in plans if p["groundOwners"] == [2, 2]]
    witness = first(visible, lambda p: any(a["id"] == target and 0 <= p["t"] - a["time"] <= 2000
                                         for a in p["alarms"]), "No simultaneous ground sightings and damage alarm")
    duration = visible[-1]["t"] - visible[0]["t"]
    assert 0 < duration < 6000, ("Expected only brief visual evidence", duration)
    response = first(plans, lambda p: witness["t"] <= p["t"] <= visible[-1]["t"] and p["defense"] > 0,
                     "No protection need during the encounter")
    active = next((p for p in plans if p["rush"] and p["rush"]["active"]), None)
    high = next((p for p in plans if p["rush"] and p["rush"]["high"] == 1), None)
    if active:
        assert high and not high["rush"]["active"] and active["rush"]["high"] >= 2
        assert 9500 <= active["t"] - high["t"] <= 10500 and active["t"] > visible[-1]["t"]
    at_31 = first(plans, lambda p: p["t"] >= 31000, "Missing sample after two strategic profile checks")
    return {"firstNativeShotMs": shots, "firstNativeDamageSampleMs": damaged["t"],
            "damagedGeneratorHealth": damaged["targetHealth"], "ownerIdentified": 2,
            "firstPairAndAlarmMs": witness["t"], "lastPairInViewMs": visible[-1]["t"],
            "pairVisibilitySpanMs": duration, "immediateDefenseSampleMs": response["t"],
            "immediateDefenseNeed": response["defense"], "firstHighCheckMs": high["t"] if high else None,
            "rushActiveMs": active["t"] if active else None,
            "defenseSampleMs": at_31["t"], "defenseNeed": at_31["defense"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--case", choices=["service", "coordination", "air-profile", "ground-pressure", "recovery"], required=True)
    parser.add_argument("--package", type=Path, help="Load exact production script bytes from a release .wz file.")
    parser.add_argument("--control-package", type=Path, help="Ground-pressure control archive, run before the candidate.")
    parser.add_argument("--work", type=Path, help="Keep a new run directory under this parent for inspection.")
    parser.add_argument("--output", type=Path, help="Write the compact verified evidence as JSON.")
    args = parser.parse_args()
    if bool(args.control_package) != (args.case == "ground-pressure"):
        parser.error("--control-package is required for ground-pressure and applies only to that case")
    with tempfile.TemporaryDirectory(prefix="wz-field-") as tmp:
        if args.work:
            args.work.mkdir(exist_ok=True, parents=True)
            directory = Path(tempfile.mkdtemp(prefix=args.case + "-", dir=args.work.resolve()))
        else:
            directory = Path(tmp)
        print(directory, flush=True)
        engine = args.engine.resolve()
        if args.control_package:
            control = run(engine, directory / "control", args.case, args.control_package)
            candidate = run(engine, directory / "candidate", args.case, args.package)
            prior, current = control["evidence"], candidate["evidence"]
            assert prior["rushActiveMs"] is None and current["rushActiveMs"] is not None, (prior, current)
            assert current["defenseNeed"] > prior["defenseNeed"], (prior, current)
            evidence = {"scenario": args.case, "control": control, "candidate": candidate}
        else:
            evidence = run(engine, directory, args.case, args.package)
        result = json.dumps(evidence, indent=2)
        print(result)
        if args.output:
            args.output.write_text(result + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
