# TRAGEDY

TRAGEDY is an AI player for Warzone 2100, developed entirely with AI. The experiment asks how well today's AI tools can design and build a strategy game opponent from scratch.

## TRAGEDY im Spiel verwenden

Das spielbare Paket ist [TRAGEDY.wz](dist/TRAGEDY.wz). In Warzone 2100 **4.7.0** unter **Options → Open Configuration Directory** das Spielprofil öffnen, das Paket nach `mods/4.7.0/autoload/` kopieren und das Spiel neu starten. Im Skirmish einen KI-Platz mit **TRAGEDY** besetzen. **Medium** gibt der KI die normale menschliche Einkommensrate. Die Mod verwendet keine externe KI-Verbindung.

Der Code liegt unter [multiplay/skirmish](multiplay/skirmish/). `python tools/package_ai.py` baut das Paket neu. Der optionale [feste Vergleichsgegner](dist/TRAGEDY-Fixed.wz) verwendet dieselben Sicht- und Bedienregeln. Seine strategischen Anforderungen bleiben fest. Er lässt sich mit `python tools/package_ai.py --baseline` bauen.

## Konzept für Version 1

Das [Entwicklungskonzept für TRAGEDY](konzept/README.md) legt Gegnerprofile, Gegenstrategien, faire Sicht und Bedienung, Wirtschaftsplanung und Truppenführung fest. Die [Implementierungsfolge mit Abnahmetests](konzept/Implementierung-und-Abnahme.md) beginnt beim Laden des Bots und endet mit vergleichbaren Duellen, FFA- und Teamspielen.

## Recherche

Die [Materialsammlung für Warzone 2100 4.7.0](research/README.md) bündelt die Skript-API, Multiplayer-Spieldaten, Gegnerprofile, Karten und einen erprobten Testaufbau für KI-Duelle.

## KI-Duelle starten

Mit `python research/04-testing/run_matches.py` spielt die lokale Originalengine vier Duelle gleichzeitig ohne Grafik. Beim Standardpaar Cobra gegen NullBot wechseln die Startseiten. [Testserien, eigene Bot-Pakete und Ergebnisformat](research/04-testing/README.md)

Ein Vergleich von TRAGEDY mit SemperFi auf gleichem Einkommen:

```powershell
python research/04-testing/run_matches.py --bot-a tragedy.js --bot-b semperfi.js --mod dist/TRAGEDY.wz --difficulty Medium --games 4 --jobs 4
node --test tests/*.test.js
```

Zu den Engine-Prüfungen gehören [Sicht und Radar](tests/visibility/README.md), [Rückzug, Gruppenbefehle und Luftabwehr](tests/field/README.md) und die [Fortsetzung einer Produktion nach dem Laden](tests/savegame/README.md).

Der [Abnahmebericht](validation/README.md) ordnet die Funktionsprüfungen, die Ergebnisse gegen andere KIs und die Grenzen der gemessenen Spielstärke ein.
