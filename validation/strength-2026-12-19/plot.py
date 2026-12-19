"""Write a paired score chart using only the CSV, the fixed field and the project scorer."""
import argparse
from html import escape
from pathlib import Path
from statistics import mean

from paired_scores import add_pair_arguments, batch_names, grouped_scores, paired
from verify import calculate, require, table

NAVY = "#152C41"
MUTED = "#50647A"
SLATE = "#637A94"
GREEN = "#00745E"
RUST = "#A93B20"
GRID = "#D6DFE6"


def difference(d):
    return f"{d:+.1f}" if abs(d) > 1e-8 else "0.0"


def draw(label, path, arms=("old", "new")):
    names = batch_names(label, arms)
    ratings = calculate()
    require(all(b in ratings for b in names), "A complete paired league is required")
    old, new = (grouped_scores(name) for name in names)
    data = paired(old, new)
    groups = data["splits"]
    builds = {r["batch"]: r["build"] for r in table("matches.csv")}
    left, right = [builds[b] for b in names]
    elo = [mean(e[2] for e in ratings[b]) for b in names]
    games = len(old)
    rounds = len(ratings[names[0]])
    require(len(new) == games == 28*rounds, "Incomplete league")
    opponents = sorted({key[2] for key in old}, key=str.casefold)
    cases = opponents + ["Gamma", "Monocot"]
    require(len(cases) == 9, "Unexpected opposition")
    title = f"TRAGEDY · {left} vs {right}"
    caption = (f"{games} games per build in {rounds} paired league round(s). "
               f"Mean Elo {elo[0]:.1f} vs {elo[1]:.1f}. "
               f"Points {groups['all'][0]:g} vs {groups['all'][1]:g}.")
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="760" '
             'viewBox="0 0 1040 760" role="img" aria-labelledby="title description">',
             f'<title id="title">{escape(title)}</title><desc id="description">{escape(caption)}</desc>',
             '<rect width="1040" height="760" fill="white"/>',
             '<g font-family="DejaVu Sans, sans-serif" font-variant-numeric="tabular-nums">']

    def text(x, y, value, size=17, color=NAVY, weight=400, anchor="start"):
        lines.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" '
                     f'font-size="{size}" fill="{color}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, color=GRID):
        lines.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" fill="none"/>')

    def right_text(x, y, value, *args):
        text(x, y, value, *args, anchor="end")

    def tint(value):
        return GREEN if value > 0 else RUST if value < 0 else MUTED

    text(32, 34, "TRAGEDY   /   LINUX   /   WARZONE 2100  4.7.0   /   MEDIUM", 14, MUTED, 700)
    right_text(1008, 34, label, 15, MUTED)
    text(32, 81, "League comparison", 32, NAVY, 700)
    right_text(1008, 81, f"{games} games per build  ·  {data['shared']} pairs with matching seeds", 17)
    line(32, 103, 1008, 103)
    text(32, 130, "Build", 15, MUTED)
    for x, name in [(396, "Wins / draws / losses"), (588, "Points"), (808, "Mean Elo"), (1008, "Elo change")]:
        right_text(x, 130, name, 15, MUTED)
    for i, (name, color) in enumerate([(left, SLATE), (right, GREEN)]):
        y = 163+34*i
        text(32, y, name, 20, color, 700)
        right_text(396, y, " / ".join(map(str, data["wdl"][i])), 19)
        right_text(588, y, f"{groups['all'][i]:g} / {games}", 19)
        right_text(808, y, f"{elo[i]:.1f}", 20, color, 700)
        if i:
            change = elo[1]-elo[0]
            right_text(1008, y, difference(change), 20, tint(change), 700)
    line(32, 217, 1008, 217)
    text(32, 246, "Opponent", 15, MUTED, 700)
    for x, word, color in [(260, left, SLATE), (397, right, GREEN),
                           (510, "Δ points", MUTED), (592, "Games", MUTED)]:
        right_text(x, 246, word, 15, color, 700)
    for ratio in [0, .25, .50, .75, 1]:
        x = 649+ratio*335
        text(x, 246, f"{ratio:.0%}", 14, MUTED, 400, "middle")
        line(x, 256, x, 540)
        line(x, 575, x, 651)
    for i, key in enumerate(cases):
        a, b, count = groups[key]
        y = 282 + i*41
        if i >= 7:
            y += 31
        if i == 7:
            line(32, 542, 1008, 542)
            text(32, 566, "Map", 15, MUTED, 700)
        text(32, y, key)
        right_text(260, y, f"{a:g}", 17, SLATE, 700)
        right_text(397, y, f"{b:g}", 17, GREEN, 700)
        right_text(510, y, difference(b-a), 17, tint(b-a))
        right_text(592, y, count, 17)
        for v, color, dy in [(a, SLATE, -15), (b, GREEN, -3)]:
            if v > 0:
                lines.append(f'<rect x="649" y="{y+dy}" width="{335*v/count:.3f}" height="8" fill="{color}"/>')
    line(32, 660, 1008, 660)
    lo, hi = data["position_interval"]
    text(32, 688, f"Score share changed by {difference(data['delta'])} percentage points. "
         f"95% resampling range [{difference(lo)}, {difference(hi)}].", 16, NAVY, 700)
    text(32, 715, "Each resampling block keeps all repeats on one map against one opponent from one starting position.", 15, MUTED)
    text(32, 740, "Each Elo fit uses 28 games against seven opponents and the same 84 games between those opponents.", 15, MUTED)
    lines += ["</g>", "</svg>"]
    path.write_text("\n".join(lines)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_pair_arguments(parser)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.label, args.output, args.arms)
