# Karten für Expansion, Wegfindung und Gegenproben

Auf **HighGround** liegen 14 verschiedene Ölpositionen in den Objektdateien, auf **Roughness** 32. Beide Karten haben zwei Spielerplätze. Damit lässt sich auf derselben Engine prüfen, ob eine Eröffnung nur bei einer bestimmten Dichte an Quellen funktioniert. Wer lediglich die `OilResource`-Einträge und vorhandenen Derricks addiert, würde für HighGround fälschlich 24 Positionen zählen. [Kartendaten beider Karten](../upstream/4.7.0/data/mp/multiplay/maps/) · [Kartennamen und Spielerzahlen](../upstream/4.7.0/data/mp/addon.lev)

## Statische Karten

Ausgewertet sind alle im Snapshot enthaltenen festen Karten. „Orte“ zählt unterschiedliche Weltkoordinaten `(x,y)` aus `OilResource` in `feature.json` und `A0ResourceExtractor` in `struct.json`. Derricks werden als Objekte der Kartendatei gezählt, vor den Regeln für Basis und Scavenger. `OilDrum` ist ein aufnehmbares Fass, `OilTower` ein anderer Objekttyp. Beide sind aus dieser Zählung ausgeschlossen. Die Zahlen beschreiben das Kartenlayout. Wie viele Quellen ein Spieler tatsächlich halten kann, ergibt sich erst aus Gelände, Gegner und Startoptionen. [Objektdaten](../upstream/4.7.0/data/mp/multiplay/maps/) · [Startregeln](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/base.js)

| Karte | Plätze | OilResource | Derricks | Orte | Davon Derricks mit Besitzer Scavenger | Experiment |
|---|---:|---:|---:|---:|---:|---|
| [HighGround](../upstream/4.7.0/data/mp/multiplay/maps/2c-highground/) | 2 | 14 | 10 | 14 | 2 | Kosten eines verlorenen Außenderricks und Wiederaufbau messen. |
| [Roughness](../upstream/4.7.0/data/mp/multiplay/maps/2c-Roughness/) | 2 | 32 | 12 | 32 | 4 | Bauwegfehler und Eskortenverluste getrennt vom nominellen Ölangebot erfassen. |
| [Startup](../upstream/4.7.0/data/mp/multiplay/maps/2c-startup/) | 2 | 11 | 9 | 19 | 1 | Eine Suchroutine gegenprüfen, die nur einen der beiden Öl-Objekttypen kennt. |
| [UrbanChasm](../upstream/4.7.0/data/mp/multiplay/maps/2c-urbanchasm/) | 2 | 15 | 13 | 15 | 5 | Gleiche Eröffnung mit und ohne Scavenger über beide Starts vergleichen. |
| [Vision](../upstream/4.7.0/data/mp/multiplay/maps/2c-Vision/) | 2 | 10 | 10 | 20 | 4 | Prüfen, ob die Zielwahl Fässer, Quellen und bereits bebaute Quellen unterscheidet. |
| [Gamma](../upstream/4.7.0/data/mp/multiplay/maps/3c-Gamma/) | 3 | 15 | 15 | 27 | 3 | Referenz für das erprobte Bot-Duell. Zwei aktive Startpositionen tauschen und Position 0 dem Beobachter zuweisen. |
| [Rush](../upstream/4.7.0/data/mp/multiplay/maps/4c-rush/) | 4 | 29 | 21 | 29 | 5 | Verbündete Trucks auf dasselbe Ziel prüfen. Teamzusammensetzung und Positionen festhalten. |
| [MizaMaze](../upstream/4.7.0/data/mp/multiplay/maps/8c-mizamaze/) | 8 | 49 | 33 | 49 | 1 | Viele Spieler als Lasttest für Sichtabfragen, Gruppensteuerung und Ereignisverarbeitung. |

Die Zahlen gehören zur Offline-Analyse. Bei einer KI mit eingeschränkter Sicht gelangen nur die während der Partie zulässigen Beobachtungen in die Zielwahl. So bleibt ein Kartenwechsel ein aussagekräftiger Test für die Erkundung. [Sicht und Skriptereignisse](../01-scripting/README.md)

## Generierte Karten

- **DustyMaze** erzeugt ein Labyrinth und platziert Öl unter anderem in Sackgassen. Als Gegenprobe zu festen Wegen eignen sich mehrere erzeugte Layouts. Pro Partie Sackgassenfahrten, festgefahrene Trucks und Zeit bis zur ersten umkämpften Quelle auswerten. [Generator](../upstream/4.7.0/data/mp/multiplay/maps/2c-DustyMaze/game.js)
- **WaterLoop** erzeugt unter anderem Wasser-, Land- und Klippenbereiche und platziert Spielerobjekte. Prüfen, ob die KI erkennt, welche Ziele mit ihrem aktuellen Antrieb erreichbar sind. Einen Hover-Ausbau gegen die Kosten eines verzögerten Bodenangriffs abwägen. Für das Ergebnis das tatsächlich gespielte Layout über den Testlauf bzw. das Replay identifizieren. [Generator](../upstream/4.7.0/data/mp/multiplay/maps/10c-WaterLoop/game.js)

## Zwei zusätzliche High-Oil-Karten

**NTWFor2** und **Water_Drama** bieten jeweils 80 Quellen für zwei Spieler. Auf der ersten Karte sind sämtliche Quellen in der Kartendatei bereits bebaut, auf der zweiten liegen sie frei. Beide vollständigen CC0-Karten sind lokal archiviert. Für ein echtes Duell auf einer Zweiplatzkarte braucht der Host einen eigenen Zuschauerplatz außerhalb der beiden aktiven Slots. Das erprobte Offline-Beispiel nutzt dafür die Dreiplatzkarte Gamma. [Community-Karten und Originalpakete](community-karten/README.md) · [Testaufbau und Grenzen](../04-testing/README.md)

Für zusätzliche Gegenproben bietet die Kartendatenbank Filter für Spielerzahl, Öl pro Spieler, Scavenger, Größe und Kartentyp. Zum Vergleich die konkrete Kartenversion und deren Prüfsumme festhalten. Die lokalen Objektdateien und Generatorskripte sind Lesematerial. Spielbare Stock-Karten liefert Warzone selbst. [Offizielle Kartendatenbank](https://maps.wz2100.net/) · [Originale Kartenverzeichnisse](https://github.com/Warzone2100/warzone2100/tree/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/maps)
