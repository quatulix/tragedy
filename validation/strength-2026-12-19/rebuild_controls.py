"""Reproduce earlier and page-aware packages in a full Git checkout without changing the working tree."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOTOR = "multiplay/skirmish/tragedy/motor.js"
ORDERS = "multiplay/skirmish/tragedy/orders.js"
PREVIOUS = "71fc29133540735a47906bd7c4a0e574d2bce0b3"
MODIFIERS = "752d160893fbb25e0579fbdfe4adf85e97eb663d"
SOURCES = {
    "entry": ("4a5b5014eb4ad21767a79415782497baf443785a",
              "4fd552ec59a7f6c3b3aeae65f781e6c097d173df352633f7be9b20273b4119d1"),
    "berth": ("5222b7cd48319ba548dab6749ad59769c4b1228b",
              "69307a5a5a381789ee6cb2dc687a46859088727d75b78c7d5dccf2e9dc575fa1"),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replace(original, changes):
    target = io.BytesIO()
    with ZipFile(io.BytesIO(original)) as archive, ZipFile(target, "w") as new:
        if any(archive.namelist().count(key) != 1 for key in changes):
            raise ValueError("Missing or repeated module")
        for entry in archive.infolist():
            content = changes.get(entry.filename, archive.read(entry))
            # The historical source has DOS-format ZIP creator bytes.
            # All registered controls were packaged on Linux.
            entry.create_system = 3
            new.writestr(entry, content)
    return target.getvalue()


def patch_modules(archive, patch="levy.patch", modules=("economy.js", "observe.js")):
    """Apply the experimental source changes in a temporary directory, outside the user's tree."""
    files = ["multiplay/skirmish/tragedy/"+name for name in modules]
    with TemporaryDirectory() as work, ZipFile(io.BytesIO(archive)) as base:
        folder = Path(work)
        for file in files:
            (folder/file).parent.mkdir(parents=True, exist_ok=True)
            (folder/file).write_bytes(base.read(file))
        subprocess.run(["git", "apply", "--whitespace=error", "-"], cwd=folder, check=True,
                       input=(HERE / patch).read_bytes())
        return {file: (folder/file).read_bytes() for file in files}


def reproduce(historical=False, *, pages=False):
    if historical and pages:
        raise ValueError("Select exactly one generation")
    schedule = "strict104" if historical else "tabs146" if pages else "full116"
    plan = json.loads((HERE / (schedule+"-plan.json")).read_bytes())
    version = PREVIOUS if historical else MODIFIERS

    def module(path):
        if pages:
            return (ROOT / path).read_text(encoding="utf-8").encode()
        return subprocess.check_output(["git", "show", version+":"+path], cwd=ROOT)

    motor = module(MOTOR)
    if digest(motor) != plan["motor_sha256"]:
        raise ValueError("Wrong dispatcher for this plan")
    changes = {MOTOR: motor}
    if not historical:
        changes[ORDERS] = module(ORDERS)
        if digest(changes[ORDERS]) != plan["orders_sha256"]:
            raise ValueError("Wrong order adapter for this plan")
    results = {}
    for key, (rev, expected) in SOURCES.items():
        raw = subprocess.check_output(["git", "show", rev + ":dist/TRAGEDY.wz"], cwd=ROOT)
        if digest(raw) != expected:
            raise ValueError(f"{key} source archive differs")
        label = key
        if not historical:
            names = ("origin3", "harbor3") if pages else ("ground", "harbor")
            label = names[0] if key == "entry" else names[1]
        results[label] = replace(raw, changes)
        if label in ("harbor", "harbor3"):
            results["levy3" if pages else "levy"] = replace(raw, {**changes, **patch_modules(raw)})
    if {key: digest(value) for key, value in results.items()} != plan["archives"]:
        raise ValueError("Rebuilt archives differ from the registered series")
    if pages:
        for comparison, name, file in (("field146", "bastion3", "economy.js"),
                                       ("optics147", "glint3", "tactics.js"),
                                       ("accord190", "pincer", "tactics.js"),
                                       ("rescue197", "lifebuoy", "tactics.js")):
            extra = json.loads((HERE / (comparison+"-plan.json")).read_bytes())
            base = results["harbor3"]
            results[name] = replace(base, patch_modules(base, name+".patch", (file,)))
            if extra["archives"] != {name: digest(results[name]), "harbor3": digest(base)}:
                raise ValueError(f"{name} reconstruction failed")
        base = results["harbor3"]
        for comparison, pair in (("refit165", ("rotation", "prospect")),
                                 ("paths167", ("crisscross", "sextant")),
                                 ("starts173", ("windmill", "livewire")),
                                 ("ranks183", ("phalanx", "company"))):
            plan = json.loads((HERE / (comparison+"-plan.json")).read_bytes())
            for name in pair:
                if comparison == "ranks183":
                    files = ("tactics.js",)
                elif name == "prospect":
                    files = ("economy.js", "tactics.js")
                else:
                    files = ("economy.js",)
                results[name] = replace(base, patch_modules(base, name+".patch", files))
            if {k: digest(results[k]) for k in ("harbor3", *pair)} != plan["archives"]:
                raise ValueError(f"{comparison} reconstruction failed")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optionally write the archives in a new directory")
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--pages", action="store_true", help="Rebuild the tab and filter comparison")
    variants.add_argument("--historical", action="store_true", help="Rebuild the menu-only comparison")
    args = parser.parse_args()
    packages = reproduce(args.historical, pages=args.pages)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
    for name, content in packages.items():
        print(name, digest(content))
        if args.output:
            (args.output / (name+".wz")).write_bytes(content)


if __name__ == "__main__":
    main()
