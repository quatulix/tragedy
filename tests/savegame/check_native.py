"""Verify an unchanged TRAGEDY player resumes a real factory job from a native 4.7.0 save."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from package_ai import build


def read(path):
    return json.loads(path.read_bytes())


def rows(path, prefix):
    if not path.exists():
        return []
    return [json.loads(line[len(prefix):]) for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith(prefix)]


def run_until(command, profile, name, condition, timeout):
    with (profile / (name + ".txt")).open("wb") as stream:
        with subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
            end = time.monotonic() + timeout
            try:
                while not condition():
                    if proc.poll() is not None or time.monotonic() > end:
                        raise RuntimeError(f"{name} stopped before expected checkpoint in {profile}")
                    time.sleep(0.2)
                time.sleep(0.4)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=10)


def find_save(autos, simtime):
    for folder in autos.iterdir() if autos.exists() else ():
        if (folder / "save-info.json").exists() and (folder / "gam.json").exists():
            if read(folder / "gam.json")["gameTime"] == simtime:
                return folder
    return None


def snapshot(folder):
    script = read(folder / "scriptstate.json")
    timers = [v for k,v in script.items() if k.startswith("triggers_") and
              v.get("scriptName") == "tragedy" and v.get("me") == 1 and v.get("timerName") == "trTick"]
    assert len(timers) == 1 and timers[0]["ms"] == 100, timers
    own = next(v for k,v in script.items() if k.startswith("globals_") and v.get("scriptName") == "tragedy")
    return own["trMotor"], timers[0]


def factory_checkpoint(folder, factory_id):
    row = next(s for s in read(folder/"struct.json").values() if s["id"] == factory_id)
    return {k:row["Factory/"+k] for k in ("template","timeStarted","buildPointsRemaining")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--package", type=Path, help="test this frozen production archive verbatim")
    args = parser.parse_args()
    parent = ROOT / "research/04-testing/runs"
    parent.mkdir(parents=True, exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix="resume-", dir=parent))
    print(profile, flush=True)
    tests = profile / "tests"
    tests.mkdir()
    shutil.copyfile(HERE / "referee.js", tests / "referee.js")
    cfg = read(ROOT / "research/04-testing/gamma-stock.json")
    cfg["scripts"]["extra"] = "referee.js"
    cfg["challenge"]["bases"] = 3
    cfg["player_1"]["ai"] = "multiplay/skirmish/tragedy.js"
    (tests / "resume.json").write_text(json.dumps(cfg), encoding="utf-8")
    artifact = profile / "mods/4.7.0/autoload/TRAGEDY.wz"
    if args.package:
        artifact.parent.mkdir(parents=True)
        shutil.copyfile(args.package,artifact)
    else:
        build(artifact)
    cmd = [str(args.engine.resolve()),f"--configdir={profile}","--skirmish=resume.json","--headless","--nosound"]
    with (profile / "init.txt").open("wb") as stream:
        subprocess.run(cmd+["--autogame","--saveandquit=savegames/skirmish/start.gam"],
                       check=True, timeout=60, stdout=stream, stderr=subprocess.STDOUT,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    autos = profile / "savegames/skirmish/auto"
    referee = profile / "logs/referee.0.log"
    ai = profile / "logs/tragedy.1.log"
    def captured(prefix):
        entries = rows(referee,prefix)
        return bool(entries and find_save(autos,entries[-1]["t"]))
    run_until(cmd+["--loadskirmish=start"],profile,"before",lambda:captured("MID "),150)
    mid = rows(referee,"MID ")[-1]
    original = find_save(autos,mid["t"])
    m1,t1 = snapshot(original)
    # Copy the actual engine-written save verbatim to a stable, loadable save name.
    shutil.copytree(original, profile/"savegames/skirmish/mid")
    before = rows(ai,"TRGEST ")
    assert any(g["kind"] == "produce" and g["result"] and g["actors"] == [mid["f"]] for g in before), mid
    # Move only the log from our unique temporary profile so branches stay separate.
    ai.rename(ai.with_name("before-tragedy.1.log"))
    run_until(cmd+["--loadskirmish=mid"],profile,"after",
              lambda:bool(captured("SECOND ") and rows(referee,"DELIVERED ")),120)
    second = rows(referee,"SECOND ")[-1]
    latest = find_save(autos,second["t"])
    m2,t2 = snapshot(latest)
    factory_before = factory_checkpoint(original,mid["f"])
    factory_after = factory_checkpoint(latest,mid["f"])
    assert factory_before["template"] == factory_after["template"]
    assert factory_before["timeStarted"] == factory_after["timeStarted"]
    assert 0 < factory_after["buildPointsRemaining"] < factory_before["buildPointsRemaining"]
    completed = rows(referee,"DELIVERED ")[0]
    after = rows(ai,"TRGEST ")
    assert rows(referee,"RESUMED ")[0]["t"] >= mid["t"]
    assert completed["design"] == mid["design"], (completed,mid)
    # A new command at the same tick as delivery could legally book the NEXT cycle.
    redelivered = [g for g in after if g["kind"]=="produce" and g["result"] and
                   g["actors"] == [mid["f"]] and g["t"] < completed["t"]]
    assert not redelivered, redelivered
    times = [g["t"] for g in before if g["t"]<=mid["t"]] + [g["t"] for g in after]
    assert all(b-a>=100 for a,b in zip(times,times[1:])), times
    assert all(i<10 or t-times[i-10]>=1000 for i,t in enumerate(times)), times
    assert all(i<300 or t-times[i-300]>=60000 for i,t in enumerate(times)), times
    assert all(t in m2["times"] for t in m1["times"] if t>second["t"]-60000)
    assert t2["timerID"] == t1["timerID"] and (t2["calls"]-t1["calls"])*100 == second["t"]-mid["t"], (t1,t2)
    report = {"engine_sha256":hashlib.sha256(args.engine.read_bytes()).hexdigest(),
              "package_sha256":hashlib.sha256(artifact.read_bytes()).hexdigest(),
              "source_save":mid,"next_native_save":second,"completed":completed,
              "factory_before":factory_before,"factory_after":factory_after,
              "trTick":{"before":t1,"after":t2},"before_gestures":len(m1["times"]),
              "after_gestures":len(after),"premature_repeat_orders":len(redelivered)}
    (profile/"verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
