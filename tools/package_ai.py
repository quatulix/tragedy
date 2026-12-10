"""Package TRAGEDY for Warzone 2100. Uses reproducible timestamps and entry ordering."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "multiplay" / "skirmish"


def build(output, baseline=False, audit=False):
    module = "tragedy_base" if baseline else "tragedy"
    files = {}
    descriptor = json.loads((SOURCE / "tragedy.json").read_bytes())
    if baseline:
        descriptor["AI"].update(name="TRAGEDY Fixed", js=module + ".js")
    files[module + ".json"] = json.dumps(descriptor, indent=2) + "\n"
    entry = (SOURCE / "tragedy.js").read_text(encoding="utf-8")
    if baseline:
        entry = entry.replace("const TR_FIXED = false;", "const TR_FIXED = true;")
        entry = entry.replace("/skirmish/tragedy/", "/skirmish/tragedy_base/")
    if audit:
        entry += "\n" + (ROOT / "tests" / "sight_log.js").read_text(encoding="utf-8")
    files[module + ".js"] = entry
    for path in sorted((SOURCE / "tragedy").glob("*.js")):
        files[module + "/" + path.name] = path.read_text(encoding="utf-8")
    for line in entry.splitlines():
        if line.startswith("include("):
            dependency = line.split('"')[1].removeprefix("/multiplay/skirmish/")
            if dependency not in files:
                raise ValueError(f"Missing packaged module: {dependency}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name, content in sorted(files.items()):
            info = ZipInfo("multiplay/skirmish/" + name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, content.encode("utf-8"))
        notices = {
            "upstream-source.txt": (
                "Rules and weapon estimates refer to the Warzone 2100 Project's multiplayer data,\n"
                "release 4.7.0, commit 7d3d8e51a61ceee89e6bf672a41337e1a9cd7392.\n"
                "https://github.com/Warzone2100/warzone2100/tree/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/stats\n"
                "See COPYING and COPYING.README for the upstream materials.\n").encode(),
            "COPYING": (ROOT / "research/upstream/4.7.0/COPYING").read_bytes(),
            "COPYING.README": (ROOT / "research/upstream/4.7.0/COPYING.README").read_bytes(),
        }
        for name, data in notices.items():
            info = ZipInfo("tragedy-notices/" + name,(2026,1,1,0,0,0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info,data)
    print(output, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--audit", action="store_true", help="include the test-only observation log")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    filename = "TRAGEDY-Fixed.wz" if args.baseline else "TRAGEDY.wz"
    if args.audit:
        filename = "Audit-" + filename
    build(args.output or ROOT / "dist" / filename, args.baseline, args.audit)
