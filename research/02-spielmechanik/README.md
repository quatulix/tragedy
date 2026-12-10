# Wirtschaft, Forschung und Einheitenentwurf

Für Skirmish unter 4.7.0 sind die Mehrspieler-Stats und das Startskript maßgeblich. Die 15 MP-Statdateien enthalten unter anderem 390 Forschungsdatensätze, 120 Waffen, 43 Rümpfe, 11 Antriebe und 165 Gebäude. Darin stehen auch Hilfskomponenten und Scavenger-Ausrüstung. Ob TRAGEDY einen Eintrag in einer Partie nutzen kann, hängt von Freischaltung, Fabrik und Spieloptionen ab. [MP-Stats](../upstream/4.7.0/data/mp/stats/) · [Ladeliste](../upstream/4.7.0/data/mp/wrf/stats.wrf) · [Initialisierung](../upstream/4.7.0/data/mp/multiplay/script/rules/events/gameinit.js)

## Wirtschaft und Eröffnung

| Entscheidung | Was die Spieldaten sagen | Was im Spiel messen |
|---|---|---|
| Turm oder Generator bauen | Ein Generator verarbeitet bis zu vier Derricks. Der Derrick kostet 0 Power und 100 Baupunkte, der Generator 50 Power und 500 Baupunkte. Bauzeit und Fahrzeit des Trucks bleiben beim Derrick relevant. | Zeit von der Abfahrt bis zum ersten Ertrag. Bereits angeschlossene Quellen und freie Generatorkapazität erfassen. |
| Zweites Labor oder zweite Fabrik | Beide Grundgebäude kosten je 100 Power und 500 Baupunkte. Das Labor hat 14 Forschungspunkte als Basiswert, die Fahrzeugfabrik 10 Produktionspunkte. Sie bedienen verschiedene Aufträge aus derselben Wirtschaft. | Zeitpunkt des ersten einsatzfähigen Verbands und Wartezeit wichtiger Aufträge auf Power. |
| Modul oder Außenposten | Das Thema `R-Struc-PowerModuleMk1` enthält bereits einen Bonus auf `PowerPoints` und schaltet das Modul frei. Forschung und tatsächlicher Modulausbau sind zwei getrennte Ereignisse. | Förderrate vor Forschung, nach Forschung und nach Montage bei gleicher Derrick-Belegung. |
| Expansion unter Druck | Der Kontostand allein zeigt die gebundene Power nicht. Die Engine verwaltet offene Anforderungen pro Struktur in einer Warteschlange. | `playerPower(me)` und `queuedPower(me)` gemeinsam loggen. Truck-Ausfälle und noch nicht ertragreiche Baustellen separat zählen. |

Die Strukturwerte sind Grundwerte der Objekte. Für Produktionsraten und Zahlungsreihenfolge stehen Engine und Forschungsdaten daneben. [Gebäude](../upstream/4.7.0/data/mp/stats/structure.json) · [Forschung](../upstream/4.7.0/data/mp/stats/research.json) · [Power-Berechnung](../upstream/4.7.0/src/power.cpp) · [Spielhandbuch, Abschnitt Power](../upstream/4.7.0/doc/quickstartguide.asciidoc) · [Skriptfunktionen](../upstream/4.7.0/doc/js-functions.md)

**Startbedingungen beeinflussen den Gegnervergleich.** Bei mittlerer Power-Einstellung beträgt der Ertragsmodifikator für eine normale KI 100 %, für Hard 160 % und für Insane 215 %. Bei „No bases“ erhält jeder Spieler zunächst 1300 Power. Insane darf bei der Bereinigung unter anderem vorhandene Derricks und Verteidigungsbauten behalten. Die Tech-Stufe wird danach angewendet. Für einen Strategievergleich beide Slots auf dieselbe Schwierigkeit setzen. Einen absichtlich benachteiligten Lauf als eigenen Härtetest auswerten. [Ertragsregeln](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/powermodifier.js) · [Basisregeln](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/base.js) · [Tech-Stufen](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/techlevel.js)

**Was starke Spieler ausprobieren.** Der historische Low-Oil-Leitfaden diskutiert den Zielkonflikt zwischen einem weiteren Labor und einer Armee, die um umkämpfte Quellen spielen kann. Die High-Oil-Eröffnung nutzt mehrere Bautrupps parallel und plant Module für viele Generatoren ein. Daraus ergeben sich zwei Kandidaten: auf einer Karte mit knappen Quellen früh eskortieren, auf einer ölreichen Karte freie Produktionskapazität zügig finanzieren. Die dort genannten Minuten und Stückzahlen stammen aus älteren Spielständen. [Low Oil T1 Guide](https://forums.wz2100.net/viewtopic.php?t=12173) · [High Oil Multiplayer Base Building](https://forums.wz2100.net/viewtopic.php?p=134035)

## Wie teuer ist der Weg zu einer Technologie?

Die Tabelle summiert das Ziel und alle unterschiedlichen `requiredResearch`-Vorfahren ab einem leeren Forschungsstand. Ein gemeinsam benötigtes Thema zählt einmal. Die Summen enthalten ausschließlich Forschung. Laborbau, Gebäudefreigaben, laufende Aufträge, bereits gewährte Technologien und parallele Laborarbeit bestimmen im Spiel die tatsächliche Ankunftszeit. [Multiplayer-Forschungsbaum](../upstream/4.7.0/data/mp/stats/research.json) · [Forschung zu Spielbeginn](../upstream/4.7.0/data/mp/multiplay/script/rules/setup/research.js)

| Ziel | Forschungs-ID | Themen inkl. Ziel | Power gesamt | Forschungspunkte gesamt |
|---|---|---:|---:|---:|
| Doppel-MG | `R-Wpn-MG2Mk1` | 4 | 93 | 3.060 |
| Powermodul | `R-Struc-PowerModuleMk1` | 3 | 111 | 3.600 |
| Mörser | `R-Wpn-Mortar01Lt` | 5 | 187 | 6.060 |
| Schweres MG | `R-Wpn-MG3Mk1` | 6 | 205 | 6.660 |
| Hover-Antrieb | `R-Vehicle-Prop-Hover` | 7 | 429 | 13.800 |
| Lancer | `R-Wpn-Rocket01-LtAT` | 7 | 447 | 14.400 |
| VTOL-Fabrik | `R-Struc-VTOLFactory` | 10 | 841 | 27.000 |
| Hurricane-AA-Turmwaffe | `R-Wpn-AAGun03` | 14 | 859 | 27.660 |

Das lokale Werkzeug berechnet auch gemeinsame Ziele. Vom Repo-Stamm aus mit Python ab 3.9 aufrufen. `--bekannt` zieht einen regulär abgeschlossenen Zweig samt Vorfahren ab. Eine durch Szenarioregeln einzeln geschenkte Technologie kann davon abweichen. Die Ausgabe führt auch `requiredStructures` und `disabledWhen` auf. [Werkzeug](forschung.py)

```powershell
python research/02-spielmechanik/forschung.py R-Struc-VTOLFactory R-Struc-VTOLPad
python research/02-spielmechanik/forschung.py R-Wpn-MG3Mk1 --bekannt R-Wpn-MG2Mk1
```

Der MG-Wachturm `R-Defense-Tower01` verlangt zusätzlich ein `A0CommandCentre`. Die VTOL-Fabrik allein ergibt noch keine wirksame Luftwaffe. Antrieb, kompatible Waffe und Wiederbewaffnung in den Zeitplan aufnehmen. Zur Laufzeit geben `enumResearch()` und `findResearch()` Auskunft über den eigenen Spielstand. [Forschungsdaten](../upstream/4.7.0/data/mp/stats/research.json) · [API](../upstream/4.7.0/doc/js-functions.md)

## Welche Waffe gegen welches Ziel?

Die Zahlen sind Prozentwerte des jeweiligen `weaponEffect` aus beiden Modifikatortabellen. Für Fahrzeuge ist der Antriebstyp relevant, für Gebäude ihre im Datensatz gespeicherte Stärkeklasse. Die Modifikatoren sind nur ein Schritt in der Schadensrechnung. [Fahrzeugmodifikatoren](../upstream/4.7.0/data/mp/stats/weaponmodifier.json) · [Gebäudemodifikatoren](../upstream/4.7.0/data/mp/stats/structuremodifier.json) · [Engine-Funktion calcDamage](../upstream/4.7.0/src/projectile.cpp)

| Effekt | Räder | Kette | Beine | Hover | Bunker | Hartes Gebäude |
|---|---:|---:|---:|---:|---:|---:|
| ANTI PERSONNEL | 100 | 40 | 150 | 110 | 50 | 40 |
| ANTI TANK | 130 | 120 | 30 | 90 | 60 | 25 |
| ALL ROUNDER | 125 | 105 | 65 | 120 | 75 | 100 |
| ARTILLERY ROUND | 90 | 30 | 130 | 110 | 20 | 100 |
| BUNKER BUSTER | 30 | 50 | 30 | 20 | 400 | 300 |
| FLAMER | 110 | 90 | 130 | 130 | 300 | 10 |

Ein MG gegen Beine erhält den Faktor 150 %, gegen Ketten 40 %. Der Lancer bringt gegen dieselben Ziele 30 % bzw. 120 % mit. Für eine Produktionsentscheidung zählen außerdem Trefferchance, Reichweite, Salven, Nachladen, Rüstung, Mindestschaden, Flächenschaden, Aufrüstungen und die Kosten des kompletten Fahrzeugs. Beispielsweise besitzt der Lancer zwei Schuss pro Salve und ein eigenes `reloadTime`-Feld. Ein Quotient aus `damage / firePause` würde seine Leistung stark überschätzen. [Waffen](../upstream/4.7.0/data/mp/stats/weapons.json) · [Rümpfe](../upstream/4.7.0/data/mp/stats/body.json) · [Kampfrechnung](../upstream/4.7.0/src/combat.cpp)

**Sensoren, Artillerie und VTOLs.** Der leichte Mörser hat im Datensatz 2304 Welteinheiten Maximalreichweite, der eingebaute Fahrzeugsensor `DefaultSensor1Mk1` 1024 und der zuweisbare mobile Sensorturm `SensorTurret1Mk1` 1536. Ob Mörser diese Reichweite nutzen, lässt sich an einem gesichteten Ziel mit zugewiesenem Sensor messen. Für Gegenbatteriefeuer gibt es eigene CB-Sensoren. Bei VTOLs die Zeit zwischen zwei wirksamen Angriffen messen, inklusive Anflug, Pad-Warteschlange und Wiederbewaffnung. Bei der Luftabwehr `AirOnly` und `ShootAir` im Waffenprofil berücksichtigen. [Waffen](../upstream/4.7.0/data/mp/stats/weapons.json) · [Sensoren](../upstream/4.7.0/data/mp/stats/sensor.json) · [Spielhandbuch, Artillery and Sensors](../upstream/4.7.0/doc/quickstartguide.asciidoc)

**Bewegung und Nachschub.** Fahrwerk, Terrain und erreichbarer Rückweg bestimmen, wann eine Einheit einen Kampf erreicht oder repariert zurückkehrt. Der Terrain-Datensatz gibt Hover auf Sand den Faktor 150, auf Sandy Brush 80. `droidCanReach` und `propulsionCanReach` prüfen die grundsätzliche Erreichbarkeit, berücksichtigen aber laut API keine von Spielern errichteten Blockaden. Einen erfolgreichen Wegtest zusammen mit tatsächlichem Positionsfortschritt auswerten. [Terrain](../upstream/4.7.0/data/base/stats/terraintable.json) · [Antriebe](../upstream/4.7.0/data/mp/stats/propulsion.json) · [Wegabfragen](../upstream/4.7.0/doc/js-functions.md) · [Kartenstichprobe](karten.md)
