"""Render chronological local Elo observations as a self-contained SVG."""

from datetime import datetime
from itertools import groupby
import math
from xml.sax.saxutils import escape, quoteattr


COLORS = {
    "SemperFi": "#68d6fa", "Cobra": "#bb9afa", "BoneCrusher!": "#6ce2b3",
    "NullBot": "#f8a4c0", "Nexus": "#84aafa", "Hover AI": "#48c4bf",
    "Turtle AI": "#c0cedd", "TRAGEDY": "#ffc45e",
}
BG, WHITE, MUTED = "#101d2b", "#eaf1fa", "#afc3d6"
TREND = "#fff89d"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def trend(values):
    """Least-squares cubic over all benchmark indices, sampled only inside the data."""
    n = len(values)
    if n < 3:
        return []
    # Symmetric, equally spaced coordinates keep the basis well conditioned.
    # Subtract the constant and linear projections to get orthogonal terms.
    xs = [(2*i - (n-1)) / (n-1) for i in range(n)]
    mean = math.fsum(values) / n
    squares = math.fsum(x*x for x in xs)
    q = squares / n
    c = math.fsum(x**4 for x in xs) / squares

    def coefficient(basis):
        return (math.fsum((y - mean)*z for y, z in zip(values, basis))
                / math.fsum(z*z for z in basis))

    linear = coefficient(xs)
    quadratic = coefficient([x*x - q for x in xs])
    cubic = coefficient([x*(x*x - c) for x in xs]) if n >= 4 else 0

    def fitted(x):
        return mean + linear*x + quadratic*(x*x - q) + cubic*x*(x*x - c)

    # Extra samples draw the curve; they never become benchmark records.
    steps = max(256, n-1)
    return [(i*(n-1)/steps, fitted(2*i/steps - 1)) for i in range(steps+1)]


def _label_positions(positions, top, bottom):
    """Keep ordered endpoint labels apart even when several ratings coincide."""
    cursor = top
    centers = []
    for y in positions:
        centers.append(max(cursor, y))
        cursor = centers[-1] + 36
    cursor = bottom
    for i in reversed(range(len(centers))):
        centers[i] = min(cursor, centers[i])
        cursor = centers[i] - 36
    return centers


def timeline(points, settings=None, *, reference_games=None):
    """Draw one dot per bot and benchmark. Equal spacing preserves same-day runs."""
    if not points:
        raise ValueError("At least one Elo benchmark is required")
    for p in points:
        if (p["kind"] not in ("estimate", "league") or set(p["ratings"]) != set(COLORS)
                or not all(math.isfinite(v) for v in p["ratings"].values())):
            raise ValueError("Expected eight finite Elo ratings and a valid benchmark kind")
    points = sorted(points, key=lambda p: datetime.fromisoformat(p["timestamp"]))
    dates = [datetime.fromisoformat(p["timestamp"]).date() for p in points]
    latest = points[-1]["ratings"]
    ranking = sorted(COLORS, key=lambda name: -latest[name])
    n = len(points)
    # Preserve the short-series rendering used by the archived Linux benchmark.
    dense = bool(reference_games) or n > 300
    width = 1460 if reference_games else 1200
    left, right, top, bottom = 79, width - 307, 135, 571
    pitch = (right - left - 16) / max(1, n-1)
    xs = [left + 8 + pitch * i for i in range(n)]
    curve = trend([p["ratings"]["TRAGEDY"] for p in points])
    values = [v for p in points for v in p["ratings"].values()]
    values.extend(v for _, v in curve)
    lo, hi = min(values), max(values)
    step = next((v for v in (50, 100, 150, 200, 250, 300, 400, 500) if hi - lo <= v * 6), 1000)
    low = 1500 + min(-1, math.floor((lo - 1500) / step - 0.15)) * step
    high = 1500 + max(1, math.ceil((hi - 1500) / step + 0.15)) * step

    def y(value):
        return top + (bottom - top) * (high - value) / (high - low)

    caption = (f'{n} benchmark{"s" if n != 1 else ""}   ·   '
               f'{sum(p["games"] for p in points)} TRAGEDY games   ·   '
               + (f"{dates[0]} to {dates[-1]}" if dates[0] != dates[-1] else str(dates[0])))
    description = ", ".join(f"{name} {latest[name]:.1f}" for name in ranking)
    if curve:
        description += f'. TRAGEDY fitted trend from {curve[0][1]:.1f} to {curve[-1][1]:.1f} Elo'
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 706" '
        'role="img" aria-labelledby="title summary" font-family="Arial, sans-serif">',
        '<title id="title">Warzone 2100 · Local Elo history</title>',
        f'<desc id="summary">{caption}. Latest ratings in Elo points. {escape(description)}.</desc>',
        f'<rect width="{width}" height="706" fill="{BG}"/>',
    ]

    def text(x, ypos, value, size=16, fill=MUTED, anchor="start", bold=False):
        out.append(f'<text x="{x:.2f}" y="{ypos:.2f}" font-size="{size}" fill="{fill}" '
                   f'text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, stroke, weight=0.6 if dense else 1):
        out.append(f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{stroke}" '
                   f'stroke-width="{weight}"/>')

    text(28, 41, "Warzone 2100   /   Local Elo history", 27, WHITE, bold=True)
    text(28, 73, caption)
    if curve:
        line(638, 36, 684, 36, TREND, 6)
        text(698, 42, "TRAGEDY trend", 19, TREND, bold=True)
        text(638, 73, f"Cubic fit    {curve[0][1]:.1f}  →  {curve[-1][1]:.1f} Elo", 16, TREND)
    radius, outline = (3.5, 1) if dense else (5, 2)
    for x, label, fill in [(width - 304, "Partial estimate", BG), (width - 127, "Full league", WHITE)]:
        out.append(f'<circle cx="{x}" cy="36" r="{radius}" stroke="{WHITE}" stroke-width="{outline}" fill="{fill}"/>')
        text(x + 13, 42, label, 16, WHITE)
    line(28, 93, width - 28, 93, "#324960")
    text(28, 118, "ELO", 14)
    text(right + 69, 118, "LATEST STANDINGS", 14)
    text(width - 28, 118, "ELO", 14, anchor="end")
    if reference_games:
        leagues = sum(p["kind"] == "league" for p in points)
        text(86, 118, f'{reference_games:,} shared stock games    ·    {leagues} leagues'
             f'    ·    {n-leagues} partial estimates', 15, WHITE, bold=True)
        text(width - 28, 73, "Windows + Linux", 16, WHITE, "end")

    # Mark calendar days independently of the ordinal benchmark axis. On long
    # histories only thin the date labels, never the observations themselves.
    spans = []
    offset = 0
    for day, entries in groupby(dates):
        count = len(list(entries))
        x1 = xs[offset] - pitch/2 if offset else left
        x2 = xs[offset+count] - pitch/2 if offset+count < n else right
        if offset:
            line(x1, top, x1, bottom, "#48627b")
        line(x1 + 2, 610, x2 - 2, 610, "#546f89", 1 if dense else 2)
        spans.append(((x1 + x2) / 2, day))
        offset += count
    stagger = any(b[0] - a[0] < 60 for a, b in zip(spans, spans[1:]))
    next_x = [math.inf, math.inf]
    for x, day in reversed(spans):
        for row in (0, 1):
            if next_x[row] - x >= 60:
                date_y = 626 + 18 * row if stagger else 634
                text(x, date_y, f"{MONTHS[day.month - 1]} {day.day}", 15, anchor="middle")
                next_x[row] = x
                break
    major, minor = (0.8, 0.5) if dense else (1.5, 1)
    for tick in range(low, high + 1, step):
        mean = tick == 1500
        line(left, y(tick), right, y(tick), "#57718c" if mean else "#2b4056", major if mean else minor)
        text(left - 12, y(tick) + 5, tick, 15, WHITE if mean else MUTED, "end", mean)
    # Arial at 14 px uses about eight pixels per digit. Reserve space for
    # the longest label, including the pinned endpoint on a three-digit axis.
    stride = math.ceil((8 * len(str(n)) + 6) / pitch)
    for i, x in enumerate(xs):
        if i in (0, n-1) or (i % stride == 0 and n - 1 - i >= stride):
            text(x, 596, i + 1, 14, anchor="middle")

    # Direct labels follow the final value in sorted order. The connecting
    # lines are separate from the time series and do not imply extra games.
    centers = _label_positions([y(latest[name]) for name in ranking], top + 10, bottom - 4)
    for name, cy in zip(ranking, centers):
        color, rating = COLORS[name], latest[name]
        focus = name == "TRAGEDY"
        line(xs[-1], y(rating), right + 12, y(rating), color)
        line(right + 12, y(rating), right + 48, cy, color)
        line(right + 48, cy, right + 59, cy, color, 1.5 if dense else 3)
        text(right + 69, cy + 6, name, 18, color, bold=focus)
        text(width - 28, cy + 6, f"{rating:.1f}", 18, color if focus else WHITE, "end", True)

    if reference_games:
        # Mark historical changes without discarding or re-indexing any scores.
        switches = (("platform", "Windows", "Linux", "Linux"),
                    ("controller", "historical", "current", "New controls"))
        for field, before, after, label in switches:
            i = next((i for i in range(1, n) if points[i-1].get(field) == before
                      and points[i].get(field) == after), None)
            if i is None or xs[i] < 650:
                continue
            x = xs[i] - pitch/2
            out.append(f'<path d="M{x:.2f} {top}V{bottom}" stroke="#96bddd" '
                       'stroke-dasharray="4 4" stroke-width="1.1"/>')
            text(x-4, 118, f"{label} #{i+1}", 14, MUTED, "end")
    for name, color in COLORS.items():
        focus = name == "TRAGEDY"
        # Keep individual observations legible even with hundreds of benchmarks.
        if not dense:
            line_width, radius, outline = (2.4, 4.4, 2.5) if focus else (1.8, 3.2, 1.8)
        elif reference_games and pitch < 3:
            line_width, radius, outline = (0.95, 1.45, 0.75) if focus else (0.65, 0.82, 0.48)
        else:
            line_width, radius, outline = (0.9, 1.5, 0.8) if focus else (0.65, 1.1, 0.6)
        positions = [y(p["ratings"][name]) for p in points]
        out.append(f'<g data-bot={quoteattr(name)}>')
        if n > 1:
            coords = " ".join(f"{x:.2f},{v:.2f}" for x, v in zip(xs, positions))
            out.append(f'<polyline points="{coords}" fill="none" stroke="{color}" '
                       f'stroke-width="{line_width}" stroke-linejoin="round"/>')
        if focus and curve:
            path = "M" + " L".join(f"{xs[0]+pitch*x:.2f},{y(v):.2f}" for x, v in curve)
            for stroke, weight in ((BG, 9), (TREND, 5.5)):
                tag = ' data-trend="TRAGEDY"' if stroke == TREND else ''
                out.append(f'<path{tag} d="{path}" fill="none" stroke="{stroke}" stroke-width="{weight}" '
                           'stroke-linecap="round" stroke-linejoin="round" pointer-events="none"/>')
        for i, (x, cy, p) in enumerate(zip(xs, positions, points)):
            fill = color if p["kind"] == "league" else BG
            origin = (p.get("platform", "") + " · ") if reference_games else ""
            tip = (f'{i+1} · {p["timestamp"]} · {origin}{p["label"]} · {p["games"]} TRAGEDY games · '
                   f'{name} {p["ratings"][name]:.1f} Elo')
            out.append(f'<circle cx="{x:.2f}" cy="{cy:.2f}" r="{radius}" '
                       f'fill="{fill}" stroke="{color}" stroke-width="{outline}" '
                       f'data-kind="{p["kind"]}"><title>{escape(tip)}</title></circle>')
        out.append('</g>')
    line(28, 653, width - 28, 653, "#324960")
    conditions = "All benchmarks in chronological order"
    if settings:
        maps = " + ".join(m["map"] for m in settings["maps"])
        conditions = f'{settings["version"]}   ·   {settings["difficulty"]}   ·   {maps}'
    text(28, 684, conditions + "   ·   Equal spacing   ·   Field mean 1500 Elo", 16)
    if all(p.get("sha256") for p in (points[0], points[-1])):
        text(width - 28, 684, f'First build  {points[0]["sha256"][:7]}     ·     Latest  {points[-1]["sha256"][:7]}',
             16, WHITE, "end")
    out.append("</svg>")
    return "\n".join(out) + "\n"
