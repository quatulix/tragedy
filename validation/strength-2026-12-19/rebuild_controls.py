"""Reproduce the two strict104 packages in a full Git checkout without changing the working tree."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOTOR = "multiplay/skirmish/tragedy/motor.js"
SOURCES = {
    "entry": ("4a5b5014eb4ad21767a79415782497baf443785a",
              "4fd552ec59a7f6c3b3aeae65f781e6c097d173df352633f7be9b20273b4119d1"),
    "berth": ("5222b7cd48319ba548dab6749ad59769c4b1228b",
              "69307a5a5a381789ee6cb2dc687a46859088727d75b78c7d5dccf2e9dc575fa1"),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replace(original, motor):
    target = io.BytesIO()
    with ZipFile(io.BytesIO(original)) as archive, ZipFile(target, "w") as new:
        if archive.namelist().count(MOTOR) != 1:
            raise ValueError("Expected one dispatcher")
        for entry in archive.infolist():
            content = motor if entry.filename == MOTOR else archive.read(entry)
            # The historical source has DOS-format ZIP creator bytes.
            # Both registered controls were packaged on Linux.
            entry.create_system = 3
            new.writestr(entry, content)
    return target.getvalue()


def reproduce():
    plan = json.loads((HERE / "strict104-plan.json").read_bytes())
    motor = (ROOT / MOTOR).read_text(encoding="utf-8").encode()
    if digest(motor) != plan["motor_sha256"]:
        raise ValueError("Run this at the revision with the strict104 dispatcher")
    results = {}
    for key, (rev, expected) in SOURCES.items():
        raw = subprocess.check_output(["git", "show", rev + ":dist/TRAGEDY.wz"], cwd=ROOT)
        if digest(raw) != expected:
            raise ValueError(f"{key} source archive differs")
        value = replace(raw, motor)
        if digest(value) != plan["archives"][key]:
            raise ValueError(f"{key} rebuilt archive differs")
        results[key] = value
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optionally write the archives in a new directory")
    args = parser.parse_args()
    packages = reproduce()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
    for name, content in packages.items():
        print(name, digest(content))
        if args.output:
            (args.output / (name+".wz")).write_bytes(content)


if __name__ == "__main__":
    main()
