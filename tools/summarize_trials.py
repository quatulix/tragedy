"""Export anonymized, reproducible per-match evidence from frozen release suites."""

import argparse
from collections import Counter
import json
from pathlib import Path


def primary_score(match):
    status=match["status"]
    outcome=match["players"][0]["outcome"]
    if status=="draw" or (status=="game_timeout" and outcome=="contender"):
        return 0.5
    if outcome=="winner":
        return 1
    if outcome=="loser":
        return 0
    raise ValueError(f"No sporting score for {status!r}, {outcome!r}")


def sampled_economy(profile, slots):
    """Keep a single compact four-minute observation from native spectator frames."""
    for path in (profile/"logs").glob("gamelog_*.log"):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                line=line.strip()
                if not line.startswith("__REPORT__") or not line.endswith("__ENDREPORT__"):
                    continue
                frame=json.loads(line[len("__REPORT__"):-len("__ENDREPORT__")])
                if 240000 <= frame.get("gameTime",0) < 241000:
                    return {str(p["index"]):{"oil":p["oilRigs"],"built":p["droidsBuilt"],"power":p["power"]}
                            for p in frame["playerData"] if p["index"] in slots}
                if frame.get("gameTime",0)>241000:
                    break
    return None


def strategic_events(profile, players):
    observations={}
    for p in players:
        if p["script"] not in ("tragedy.js","tragedy_base.js"):
            continue
        filename="host-ai.0.log" if p["slot"]==0 else f"{p['script'][:-3]}.{p['slot']}.log"
        transitions=0
        seen=set()
        phases=Counter()
        peak_needs={}
        with (profile/"logs"/filename).open(encoding="utf-8",errors="replace") as stream:
            for line in stream:
                if line.startswith("TRPROFILE "):
                    transitions+=1
                    seen.update(s.split("/",1)[-1] for s in json.loads(line[10:])["active"])
                elif line.startswith("TRRECON "):
                    phases[json.loads(line[8:])["phase"]]+=1
                elif line.startswith("TRSTATE "):
                    for ability,value in json.loads(line[8:]).get("needs",{}).items():
                        if value>peak_needs.get(ability,0):
                            peak_needs[ability]=round(value,4)
        observations[str(p["slot"])]={"profile_transitions":transitions,"active_profiles":sorted(seen),
                                      "recon":dict(phases),"peak_sampled_need":peak_needs}
    return observations


def export(batch):
    suite = json.loads((batch / "summary.json").read_bytes())
    rows = []
    expected_cases = {"calibration": 6, "heldout": 2, "coverage": 5}
    expected = expected_cases[suite["phase"]] * suite["pairs"] * 2
    if len(suite["matches"]) != expected:
        raise ValueError(f"{batch}: {len(suite['matches'])}/{expected} matches available")
    for match in sorted(suite["matches"], key=lambda m: (m["case"], m["game"])):
        row = {k: match[k] for k in ("case", "game", "status", "wall_seconds")}
        if "error" in match:
            row["error"] = match["error"]
        else:
            row["sim_seconds"] = match["sim_seconds"]
            row["players"] = match["players"]
            profile=batch/match["case"]/match["profile"]
            row["strategy"]=strategic_events(profile,match["players"])
            snapshot=sampled_economy(profile,{p["slot"] for p in match["players"]})
            if snapshot is not None:
                row["at_4_minutes"] = snapshot
            # Keep match facts and the input audit, never the transient player public keys.
            row["score"] = primary_score(match)
        rows.append(row)
    if len({(m["case"],m["game"]) for m in rows}) != expected:
        raise ValueError(f"{batch}: duplicate case/game pair")
    return {"phase":suite["phase"], "pairs":suite["pairs"], "jobs":suite["jobs"],
            "engine_sha256":suite["engine_sha256"],"packages":suite["packages"],
            "wall_seconds":suite["wall_seconds"],"matches":rows}


def export_direct(batch):
    suite=json.loads((batch/"summary.json").read_bytes())
    if len(suite["matches"])!=suite["games_requested"]:
        raise ValueError(f"{batch}: incomplete direct comparison")
    rows=[]
    for m in suite["matches"]:
        row={key:m[key] for key in ("game","status","wall_seconds")}
        row["case"]="Gamma-adaptive-vs-fixed"
        if "error" in m:
            row["error"]=m["error"]
        else:
            players=m["players"]
            if [p["script"] for p in players]!=["tragedy.js","tragedy_base.js"]:
                raise ValueError("Unexpected direct match scripts")
            row.update(players=players,sim_seconds=m["sim_seconds"])
            row["strategy"]=strategic_events(batch/m["profile"],players)
            row["score"]=primary_score(m)
        rows.append(row)
    return {"phase":"direct","jobs":suite["jobs"],"engine_sha256":suite["engine_sha256"],
            "packages":suite["packages"],"wall_seconds":suite["wall_seconds"],"matches":rows}


def results_markdown(suites, data_file):
    sections={"calibration":"Gamma gegen drei mitgelieferte Bots","heldout":"Monocot gegen Nexus",
              "coverage":"Weitere Gegner, Karten und Teams","direct":"Direktvergleich auf Gamma"}
    lines=["# Spielstärke des freigegebenen Pakets","",
           "Ein Sieg zählt einen Punkt, eine Niederlage null. Ein reguläres Remis oder das Erreichen der "
           "Spielzeitgrenze als noch aktiver Teilnehmer zählt einen halben Punkt. Bereits eliminierte Teams "
           "behalten ihre Niederlage. Technische Abbrüche werden separat ausgewiesen.",
           "",f"[Einzelpartien, Startpositionen, Endzustände und Eingabeaudits]({data_file})"]
    total=errors=gestures=peak1=peak60=0
    for suite in suites:
        lines.extend(["","## "+sections[suite["phase"]],"",
                      "| Versuch | Spiele | Siege | Remis/Zeitlimit | Niederlagen | Technische Fehler | Punkte pro gewertetem Spiel |",
                      "|---|---:|---:|---:|---:|---:|---:|"])
        cases={}
        for m in suite["matches"]:
            cases.setdefault(m["case"],[]).append(m)
            total+=1
            errors+=int("error" in m)
            for p in m.get("players",[]):
                if "audit" in p:
                    a=p["audit"]
                    gestures+=a["gestures"]
                    peak1=max(peak1,a["peak_second"])
                    peak60=max(peak60,a["peak_minute"])
        for name,rows in cases.items():
            scores=[m["score"] for m in rows if "score" in m]
            avg=f"{sum(scores)/len(scores):.3f}".replace(".",",") if scores else "–"
            lines.append(f"| {name} | {len(rows)} | {scores.count(1)} | {scores.count(0.5)} | "
                         f"{scores.count(0)} | {len(rows)-len(scores)} | {avg} |")
    lines.extend(["","## Gültigkeit","",
                  f"Die Tabellen enthalten {total} Partien und {errors} technische Fehler. Der unabhängige "
                  f"Journalprüfer kontrollierte {gestures:,} virtuelle Eingaben der TRAGEDY-Varianten. "
                  f"Die beobachteten Höchstwerte waren {peak1} Eingaben in einer rollenden Spielsekunde "
                  f"und {peak60} in 60 Spielsekunden.".replace(","," "),
                  "", "Die Eingangsdateien und Startseiten sind nachvollziehbar. Dieselbe Paarung garantiert "
                  "bei den Stock-Gegnern keinen identischen Zufallsverlauf. Die Punkte beschreiben diese "
                  "Stichprobe, eine universelle Rangliste lässt sich daraus nicht ableiten.",""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batches", nargs="+",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--direct",type=Path,help="additional same-rules TRAGEDY vs TRAGEDY-Fixed batch")
    parser.add_argument("--table",type=Path,help="write a readable results table next to the exported JSON")
    args = parser.parse_args()
    result = [export(batch) for batch in args.batches]
    if args.direct:
        result.append(export_direct(args.direct))
    for name in ("TRAGEDY.wz","TRAGEDY-Fixed.wz"):
        hashes={s["packages"][name] for s in result if name in s["packages"]}
        if len(hashes)>1:
            raise ValueError(f"Different builds under the same name: {name}")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if args.table:
        if args.table.resolve().parent!=args.out.resolve().parent:
            parser.error("--table and --out must be in the same directory")
        args.table.write_text(results_markdown(result,args.out.name),encoding="utf-8")
    for suite in result:
        totals = Counter()
        for match in suite["matches"]:
            totals[match["case"],match.get("score","error")] += 1
        print(suite["phase"], sorted(totals.items(),key=str))


if __name__ == "__main__":
    main()
