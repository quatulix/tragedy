"""Forschungsabhängigkeiten im lokalen Mehrspieler-Datensatz nachschlagen."""

import argparse
import json
from graphlib import TopologicalSorter
from pathlib import Path


DATEN = (
    Path(__file__).resolve().parents[1]
    / "upstream/4.7.0/data/mp/stats/research.json"
)


def forschungsplan(themen, ziele, erledigt):
    """Liefert offene Themen in einer gültigen Reihenfolge."""
    graph = {}
    offen = list(ziele)
    while offen:
        thema = offen.pop()
        if thema in erledigt or thema in graph:
            continue
        eltern = [p for p in themen[thema].get("requiredResearch", []) if p not in erledigt]
        graph[thema] = eltern
        offen.extend(eltern)
    return list(TopologicalSorter(graph).static_order())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ziel", nargs="+", help="Eine oder mehrere Forschungs-IDs")
    parser.add_argument(
        "--bekannt", nargs="+", default=[], metavar="ID",
        help="Regulär abgeschlossene Themen einschließlich aller ihrer Voraussetzungen",
    )
    args = parser.parse_args()
    themen = json.loads(DATEN.read_text(encoding="utf-8"))
    unbekannt = (set(args.ziel) | set(args.bekannt)) - themen.keys()
    if unbekannt:
        parser.error("Unbekannte Forschungs-ID: " + ", ".join(sorted(unbekannt)))

    erledigt = set(forschungsplan(themen, args.bekannt, set()))
    plan = forschungsplan(themen, args.ziel, erledigt)
    print(f"{'Forschung':38} {'Power':>6} {'Punkte':>7}  Weiterer Bedarf")
    for thema in plan:
        daten = themen[thema]
        bedarf = list(daten.get("requiredStructures", []))
        if "disabledWhen" in daten:
            bedarf.append(f"disabledWhen={daten['disabledWhen']}")
        print(f"{thema:38} {daten.get('researchPower', 0):6} "
              f"{daten['researchPoints']:7}  {', '.join(bedarf)}")
    power = sum(themen[t].get("researchPower", 0) for t in plan)
    punkte = sum(themen[t]["researchPoints"] for t in plan)
    print(f"{len(plan)} Themen, {power} Forschungspower, {punkte} Forschungspunkte")


if __name__ == "__main__":
    main()
