"""Verify paid field reconnaissance with release 4.7.0 in a private local profile."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import runpy
import subprocess
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def records(path, tag):
    return [json.loads(row[len(tag) + 1:]) for row in path.read_text(encoding="utf-8").splitlines()
            if row.startswith(tag + " ")]


def run(engine, release, profile, scene):
    tests = profile / "tests"
    tests.mkdir()
    mods = profile / "mods/4.7.0/autoload"
    mods.mkdir(parents=True)
    with ZipFile(release) as src, ZipFile(mods / "recon-field.wz", "w") as archive:
        for name in src.namelist():
            archive.writestr(name, src.read(name))
        for bot in ("reconprobe", "silent"):
            archive.writestr(f"multiplay/skirmish/{bot}.json",
                             json.dumps({"AI": {"name": bot, "js": bot + ".js", "tip": bot}}))
        archive.write(HERE / "telemetry.js", "multiplay/skirmish/reconprobe.js")
        archive.write(ROOT / "tests/sight_log.js", "multiplay/skirmish/recon-audit.js")
        archive.writestr("multiplay/skirmish/silent.js", "function eventStartLevel() {}")
    cfg = json.loads((ROOT / "research/04-testing/gamma-stock.json").read_bytes())
    cfg["scripts"]["extra"] = "referee.js"
    for slot, bot in [(1, "reconprobe"), (2, "silent")]:
        cfg[f"player_{slot}"].update(ai="multiplay/skirmish/" + bot + ".js", difficulty="Medium")
    (tests / "duel.json").write_text(json.dumps(cfg), encoding="utf-8")
    referee = (HERE / "referee.js").read_text(encoding="utf-8-sig")
    (tests / "referee.js").write_text(f"const RECON_SCENE = {json.dumps(scene)};\n" + referee, encoding="utf-8")
    with (profile / "console.txt").open("wb") as out:
        subprocess.run([str(engine), f"--configdir={profile}", "--skirmish=duel.json", "--autogame", "--headless",
                        "--nosound", "--gamelog-output=log", "--gametimelimit=30"], check=True, timeout=100,
                       stdout=out, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    logs = profile / "logs"
    own = logs / "reconprobe.1.log"
    ref = logs / "referee.0.log"
    engine_log = next(logs.glob("WZlog-*.txt")).read_text(encoding="utf-8")
    assert "Attempting to initialize backend: (headless)" in engine_log
    assert "Uncaught exception" not in engine_log and "Synch error" not in engine_log
    report = next(logs.glob("gamelog_*.log")).read_text(encoding="utf-8").splitlines()
    end, = [json.loads(s.removeprefix("__REPORTextended__").removesuffix("__ENDREPORTextended__"))
            for s in report if s.startswith("__REPORTextended__")]
    assert end["game"]["version"] == "4.7.0" and end["game"]["mapName"] == "Gamma"
    deploy, = records(ref, "RF_DEPLOY")
    world, views = records(ref, "RF_WORLD"), records(own, "RF_VIEW")
    scout, reserve, emitter = [deploy["ids"][key][1] for key in ("scout", "reserve", "emitter")]
    tile = world[0]["emitter"]
    cell = {"x": tile[0] // 4 * 4 + 2, "y": tile[1] // 4 * 4 + 2}
    phases = records(own, "TRRECON")
    assigned = next(r for r in phases if r["phase"] == "assigned" and r["source"] == "radar"
                    and [r["x"], r["y"]] == [cell["x"], cell["y"]])
    assert assigned["actor"] == scout and scout != reserve and deploy["scout"][2] >= 80
    assert deploy["reserve"][2] >= 60 and math.dist(deploy["reserve"][:2], deploy["home"]) < 14
    phases = [r for r in phases if r["mission"] == assigned["mission"]]
    blip = next(w for w in world if w["partial"] and w["seen"] and w["t"] < assigned["t"])
    at_assignment = next(w for w in world if w["t"] == assigned["t"])
    assert at_assignment["seen"] and at_assignment["partial"], "Target must still be a native blip at assignment"
    assert at_assignment["reserve"] and math.dist(at_assignment["reserve"][:2], deploy["home"]) < 14
    radar = next(v for v in views if cell in v["radar"] and v["t"] < assigned["t"])
    assert assigned["t"] - radar["t"] >= 5000
    assert not any(c["x"] == tile[0] and c["y"] == tile[1] for v in views if v["t"] <= assigned["t"]
                   for c in v["contacts"])
    gestures = [r for r in records(own, "TRGEST") if r["key"].startswith("recon/")
                and f"/{assigned['mission']}/" in r["key"]]
    moved = next(g for g in gestures if g["kind"] == "move" and g["result"] is True)
    assert all(g["actors"] == [scout] for g in gestures)
    assert any(g["t"] <= moved["t"] and g["step"] in {"select", "recall", "camera"}
               for g in gestures)
    audit = runpy.run_path(str(ROOT / "research/04-testing/audit_inputs.py"))["audit_inputs"](own)
    evidence = {"scene": scene, "emitterTile": tile, "initialBlipCell": cell, "nativePartialMs": blip["t"],
                "nativePartialAtAssignment": at_assignment["partial"], "firstRadarMs": radar["t"],
                "assignedMs": assigned["t"], "initialScout": deploy["scout"], "distinctReserve": deploy["reserve"],
                "moveAcceptedMs": moved["t"], "peakInputsPerSecond": audit["peak_second"],
                "peakInputsPerMinute": audit["peak_minute"],
                "paidSteps": [{"ms": g["t"], "action": g["step"], "kind": g["kind"]} for g in gestures]}
    if scene == "blocked":
        terminal = next(r for r in phases if r["phase"] == "blocked")
        during = [w for w in world if assigned["t"] <= w["t"] <= terminal["t"]]
        assert all(w["emitter"] == tile and w["partial"] and w["seen"] for w in during)
        assert all(w["scout"] and w["scout"][:2] == deploy["scout"][:2] for w in during)
        assert not any(r["id"] == emitter for r in records(own, "TRSIGHT") if r["t"] <= terminal["t"])
        assert phases[-1]["phase"] == "blocked" and terminal["t"] - moved["t"] >= 9500
        evidence.update(outcome="blocked", endedMs=terminal["t"], displacementTiles=0, opticalTickets=0)
        return evidence
    travel = next(w for w in world if w["t"] >= moved["t"] and w["scout"]
                  and w["scout"][2] == 2 and math.dist(w["scout"][:2], deploy["scout"][:2]) > 2)
    photo = next(r for r in records(own, "TRSIGHT") if r["id"] == emitter and r["witness"] == scout)
    optical = next(v for v in views if v["t"] == photo["t"] and any(c["id"] == photo["ticket"]
                   and [c["x"], c["y"]] == tile for c in v["contacts"]))
    true_world = next(w for w in world if abs(w["t"] - photo["t"]) <= 100 and w["seen"] and not w["partial"])
    confirmed = next(r for r in phases if r["phase"] == "optical-contact")
    hold = next(g for g in gestures if g["kind"] == "hold" and g["result"] is True)
    look = next(g for g in gestures if g["kind"] == "look" and g["step"] == "camera" and g["result"] is True)
    assert travel["t"] <= hold["t"] <= look["t"] <= photo["t"] <= confirmed["t"]
    assert confirmed["t"] >= look["t"] + 1200
    assert all(w["emitter"] == tile for w in world if w["t"] <= confirmed["t"])
    evidence.update(outcome="optical-contact", actualTravelMs=travel["t"], holdAcceptedMs=hold["t"],
                    lookAcceptedMs=look["t"], nativeFullMsNearTicket=true_world["t"],
                    firstOpticalTicketMs=optical["t"], confirmedMs=confirmed["t"])
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--package", type=Path, default=ROOT / "dist/TRAGEDY.wz")
    parser.add_argument("--work", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.work:
        args.work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="recon-field-") as tmp:
        engine, release = args.engine.resolve(), args.package.resolve()
        evidence = {"engine": "4.7.0", "engineSHA256": hashlib.sha256(engine.read_bytes()).hexdigest(),
                    "releaseSHA256": hashlib.sha256(release.read_bytes()).hexdigest(), "map": "Gamma", "scenes": []}
        for scene in ("air", "blocked"):
            profile = Path(tempfile.mkdtemp(prefix=scene+"-", dir=args.work.resolve() if args.work else tmp))
            print(profile, flush=True)
            evidence["scenes"].append(run(engine, release, profile, scene))
        text = json.dumps(evidence, indent=2) + "\n"
        print(text)
        if args.output:
            args.output.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
