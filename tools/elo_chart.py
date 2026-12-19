"""Export an offline, self-contained bar chart for a scored league."""

import math
from xml.sax.saxutils import escape


def chart(data):
    rows = sorted(data["ratings"].items(), key=lambda item: -item[1]["elo"])
    settings = data["settings"]
    subject = "UNLEASHED" if "UNLEASHED" in data["ratings"] else "TRAGEDY"
    maps = " + ".join(m["map"] for m in settings["maps"])
    games = len(data["games"])
    shared = data.get("reference_games")
    step = 500
    maximum = step * math.ceil(rows[0][1]["elo"] / step)
    left, span, top, pitch = 198, 468, 150, 49
    bottom = top + pitch * len(rows) - 25
    if shared:
        sample = f'{games} TRAGEDY games   ·   {shared:,} stock games'
    else:
        per_bot, = {r["games"] for _, r in rows}
        sample = f'{games} games   ·   {per_bot} per AI'
    caption = f'{data["date"]}   ·   {settings["difficulty"]}   ·   {maps}   ·   {sample}'
    description = ", ".join(f"{name} {result['elo']:.0f}" for name, result in rows)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 {bottom+80}" '
        'role="img" aria-labelledby="title summary">',
        f'<title id="title">Warzone 2100 {escape(settings["version"])} · Local Elo</title>',
        f'<desc id="summary">{escape(caption)}. {escape(description)}.</desc>',
        '<style>text{font-family:Arial,sans-serif;font-variant-numeric:tabular-nums}</style>',
        '<rect width="100%" height="100%" fill="#101d2b"/>',
    ]

    def label(x, y, value, size=16, color="#eaf1fa", anchor="start", bold=False):
        weight = 700 if bold else 400
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    muted = "#afc3d6"
    label(26, 39, "Warzone 2100   /   Local Elo", 25, bold=True)
    label(894, 38, settings["version"], 17, muted, "end")
    label(26, 69, caption, 16, muted)
    label(26, 108, "AI", 14, muted)
    label(744, 108, "ELO", 14, muted, "end")
    label(894, 108, "W  /  D  /  L", 14, muted, "end")
    for tick in range(0, maximum+1, step):
        x = left + span * tick / maximum
        label(x, 108, tick, 14, muted, "middle")
        out.append(f'<path d="M{x} 121V{bottom}" stroke="#324960"/>')
    for i, (name, row) in enumerate(rows):
        y = top + pitch * i
        focus = name == subject
        fill = "#ffc45e" if focus else "#77b9e8"
        text = fill if focus else "#eaf1fa"
        width = span * row["elo"] / maximum
        label(26, y+6, i+1, 15, muted)
        label(56, y+6, name, 18, text, bold=focus)
        out.append(f'<rect x="{left}" y="{y-11}" width="{width:.2f}" height="22" rx="3" fill="{fill}"/>')
        label(744, y+6, f'{row["elo"]:.1f}' if shared else round(row["elo"]), 19, text, "end", True)
        record = f'{row["wins"]}  /  {row["draws"]}  /  {row["losses"]}'
        label(894, y+6, record, 16, text, "end")
    label(26, bottom+32, "Field mean 1500   ·   Both starts per map   ·   Active at the time limit counts as a draw", 15, muted)
    suffix = f'     ·     Reference   {data["reference_sha256"][:12]}' if shared else ""
    label(26, bottom+57, f'{subject}   /   SHA-256   {data["tragedy_sha256"][:12]}' + suffix, 14, muted)
    out.append("</svg>")
    return "\n".join(out) + "\n"
