"""Compare the release adapter with the real renderer visibility stored in native saves.

The referee and the read-only probe run in separate script contexts. The first
process creates a start save. The second runs offline at normal speed because
Warzone intentionally disables autoSave in autogame mode.
"""

import argparse
import json
from pathlib import Path
import hashlib
import subprocess
import tempfile
import time
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def verify_blocked_interval(frames, actors):
    p=actors["tile"]
    start=min(t for t,f in frames.items() if any(c["id"]==actors["near"] for c in f["contacts"]))
    end=min(t for t,f in frames.items() if t>=actors["returnAt"] and p in f["free"])
    relevant=sorted((t,f) for t,f in frames.items() if start<=t<end)
    assert all(b[0]-a[0]==100 for a,b in zip(relevant,relevant[1:]))
    assert relevant[-1][0]+100 == end
    assert all(p in f["blocked"] and p not in f["free"] for _,f in relevant)
    return {"first_identification_ms":start,"last_blocked_ms":relevant[-1][0],
            "first_optically_free_ms":end,"continuous_blocked_ticks":len(relevant)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--package", type=Path, help="take the observer directly from this frozen archive")
    parser.add_argument("--case", choices=["ground","vtol","satellite","blip","ecm","derrick"], default="ground")
    parser.add_argument("--snapshot-timeout", type=int, default=45,
                        help="wall-clock seconds to obtain four native saves on a busy host (default 45)")
    args = parser.parse_args()
    if args.snapshot_timeout <= 0:
        parser.error("--snapshot-timeout must be a positive number of seconds")
    parent = ROOT / "research/04-testing/runs"
    parent.mkdir(exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix=f"visibility-{args.case}-", dir=parent))
    print(profile, flush=True)
    tests = profile / "tests"
    tests.mkdir()
    referee_source = (HERE / "referee.js").read_text(encoding="utf-8")
    (tests / "referee.js").write_text("const VIS_CASE="+json.dumps(args.case)+";\n"+referee_source,encoding="utf-8")
    config = json.loads((ROOT / "research/04-testing/gamma-stock.json").read_bytes())
    config["scripts"]["extra"] = "referee.js"
    for slot, bot in [(1,"probe"),(2,"stationary")]:
        config[f"player_{slot}"].update(ai=f"multiplay/skirmish/{bot}.js", difficulty="Medium")
    (tests / "probe.json").write_text(json.dumps(config), encoding="utf-8")
    mods = profile / "mods/4.7.0/autoload"
    mods.mkdir(parents=True)
    with ZipFile(mods / "visibility-fixture.wz", "w") as archive:
        for bot in ("probe","stationary"):
            archive.writestr(f"multiplay/skirmish/{bot}.json",json.dumps({"AI":{"name":bot,"js":bot+".js","tip":bot}}))
        archive.write(HERE / "probe.js", "multiplay/skirmish/probe.js")
        archive.writestr("multiplay/skirmish/stationary.js","function eventStartLevel() {}")
        mod_path="multiplay/skirmish/tragedy/observe.js"
        if args.package:
            with ZipFile(args.package) as production:
                archive.writestr(mod_path,production.read(mod_path))
        else:
            archive.write(ROOT/mod_path,mod_path)
    command = [str(args.engine.resolve()), f"--configdir={profile}", "--skirmish=probe.json","--headless","--nosound"]
    autosaves = profile / "savegames/skirmish/auto"
    with (profile / "console.txt").open("wb") as stream:
        kwargs = dict(stdout=stream, stderr=subprocess.STDOUT, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        subprocess.run(command+["--autogame","--saveandquit=savegames/skirmish/checkpoint.gam"],check=True,timeout=60,**kwargs)
        with subprocess.Popen(command+["--loadskirmish=checkpoint"],**kwargs) as proc:
            try:
                deadline = time.monotonic()+args.snapshot_timeout
                while len(list(autosaves.glob("*/save-info.json"))) < 4:
                    if proc.poll() is not None:
                        raise RuntimeError(f"Offline fixture exited before four snapshots (status {proc.returncode})")
                    if time.monotonic() > deadline:
                        count = len(list(autosaves.glob("*/save-info.json")))
                        if count >= 4:
                            break
                        raise TimeoutError(f"Received {count} of 4 native snapshots in {args.snapshot_timeout}s")
                    time.sleep(0.2)
                time.sleep(0.4)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=10)
    log = (profile/"logs/probe.1.log").read_text(encoding="utf-8").splitlines()
    frames = {row["t"]:row for line in log if line.startswith("FRAME ") for row in [json.loads(line[6:])]}
    referee = (profile/"logs/referee.0.log").read_text(encoding="utf-8").splitlines()
    actors = json.loads(next(line[8:] for line in referee if line.startswith("OBJECTS ")))
    samples = []
    for folder in sorted(autosaves.iterdir()):
        t = json.loads((folder/"gam.json").read_bytes())["gameTime"]
        rows = {}
        for filename in ("droid.json","struct.json","feature.json"):
            for entry in json.loads((folder/filename).read_bytes()).values():
                rows[entry["id"]] = entry
        frame = frames[t]
        identified = [c["id"] for c in frame["contacts"]]
        if any(rows[i].get("visible/1",0)!=255 for i in identified) or actors.get("far") in identified:
            raise AssertionError(f"Unjustified identification at {t}")
        if args.case == "derrick":
            p=actors["tile"]
            well=next((row for row in rows.values() if row.get("name")=="OilResource" and
                       [n//128 for n in row["position"][:2]]==[p["x"],p["y"]]),None)
            derrick=rows.get(actors["near"])
            samples.append({"time":t,"native_derrick_exists":derrick is not None,
                            "native_derrick_visibility":derrick.get("visible/1",0) if derrick else None,
                            "native_free_oil_exists":well is not None,
                            "native_free_oil_visibility":well.get("visible/1",0) if well else None,
                            "identified_derrick":any(c["id"]==actors["near"] and c["role"]=="derrick" for c in frame["contacts"]),
                            "remembered_site":p in frame["oil"],"contested":any(c["x"]==p["x"] and c["y"]==p["y"] for c in frame["contested"]),
                            "blocked":p in frame["blocked"],"optically_free":p in frame["free"]})
            continue
        well = rows[actors["well"]]
        well_xy = {"x":well["position"][0]//128,"y":well["position"][1]//128}
        near = rows[actors["near"]]
        nx,ny = (p//128 for p in near["position"][:2])
        samples.append({"time":t,"visible_enemy":actors["near"] in identified,
                        "native_visibility":rows[actors["near"]].get("visible/1",0),
                        "radar_cell":{"x":nx//4*4+2,"y":ny//4*4+2} in frame["blips"],
                        "remembered_oil":well_xy in frame["oil"]})
    if args.case == "derrick":
        first,away,removed,returned=samples
        assert first["native_derrick_visibility"]==255 and first["identified_derrick"],samples
        assert away["native_derrick_exists"] and not away["identified_derrick"],samples
        assert not removed["native_derrick_exists"] and removed["native_free_oil_exists"],samples
        assert removed["native_free_oil_visibility"]==0 and not removed["identified_derrick"],samples
        assert all(r["contested"] and r["blocked"] and not r["optically_free"] for r in samples[:3]),samples
        assert returned["native_free_oil_visibility"]==255 and returned["optically_free"],samples
        assert not returned["contested"] and not returned["blocked"] and all(r["remembered_site"] for r in samples),samples
        # Audit every emitted state between direct identification and renewed
        # direct oil observation, including the native object's hidden removal.
        lifecycle=verify_blocked_interval(frames,actors)
    elif args.case in ("blip","ecm"):
        assert any(s["time"]<actors["withdrawAt"] and 0<s["native_visibility"]<255 and s["radar_cell"] for s in samples),samples
        assert not any(s["visible_enemy"] for s in samples),samples
    else:
        assert any(s["time"]<actors["withdrawAt"] and s["visible_enemy"] and s["remembered_oil"] for s in samples),samples
    if args.case != "derrick":
        assert all(not s["visible_enemy"] for s in samples if s["time"]>actors["withdrawAt"]),samples
    with ZipFile(mods/"visibility-fixture.wz") as archive:
        observer = archive.read("multiplay/skirmish/tragedy/observe.js")
    report = {"case":args.case,"samples":samples,
              "engine_sha256":hashlib.sha256(args.engine.read_bytes()).hexdigest(),
              "observe_sha256":hashlib.sha256(observer).hexdigest()}
    if args.package:
        report["package_sha256"]=hashlib.sha256(args.package.read_bytes()).hexdigest()
    if args.case=="derrick":
        report["lifecycle"]=lifecycle
    (profile/"verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(samples, indent=2))


if __name__ == "__main__":
    main()
