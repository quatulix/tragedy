"""Derived, offline views of the shared-reference Elo history."""
import csv
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from elo_chart import chart
from elo_history import replace
from elo_reference import subject_digest
from elo_timeline import COLORS


def preview(svg):
    if not shutil.which("magick"):
        print(f"ImageMagick unavailable. Regenerate the PNG for {svg.name}.")
        return
    with tempfile.TemporaryDirectory(dir=svg.parent) as tmp:
        target = Path(tmp) / "preview.png"
        subprocess.run(["magick", "-density", "192", "RSVG:" + str(svg), "-strip",
                        "PNG24:" + str(target)], check=True)
        target.replace(svg.with_suffix(".png"))


def csv_rows(points):
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["benchmark", "timestamp", "platform", "kind", "games", "points",
                     *COLORS, "original_TRAGEDY", "sha256", "id"])
    for i, p in enumerate(points, 1):
        writer.writerow([i, p["timestamp"], p["platform"], p["kind"], p["games"], p["points"],
                         *(p["ratings"][k] for k in COLORS), p.get("original_elo", ""),
                         p["sha256"], p["id"]])
    return output.getvalue()


def interactive(points, svg):
    fields = ("timestamp", "platform", "kind", "games", "points", "sha256", "ratings", "original_elo")
    rows = [{k: p.get(k) for k in fields} for p in points]
    template = Path(__file__).with_name("elo_history.html").read_text(encoding="utf-8")
    return (template.replace("<!--chart-->", svg)
            .replace("/*data*/", json.dumps(rows).replace("<", "\\u003c"))
            .replace("/*colors*/", json.dumps(COLORS)))


def export(history, path, svg, league):
    points = history["benchmarks"]
    full = [p for p in points if p["kind"] == "league"]
    if league and full and subject_digest(league["games"]) == full[-1]["subject_digest"]:
        target = path.with_name("elo-current.json")
        replace(target, json.dumps(league, indent=2, ensure_ascii=False) + "\n")
        replace(target.with_suffix(".svg"), chart(league))
        preview(target.with_suffix(".svg"))
    replace(path.with_suffix(".csv"), csv_rows(points))
    replace(path.with_suffix(".html"), interactive(points, svg))
    replace(path.with_name("elo-full-leagues.txt"),
            " → ".join(f'{p["ratings"]["TRAGEDY"]:.1f}' for p in full) + "\n")
    preview(path.with_suffix(".svg"))
