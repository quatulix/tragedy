# Eine Skirmish-KI an Warzone 2100 anbinden

Arbeitsreferenz für den Multiplayer-Regelsatz von **4.7.0**, geprüft am 10. Dezember 2026 anhand des Release-Quelltexts. Die Spiel-API steuert die KI über Ereignisse. Ihre Objekte zeigen den Zustand zum Zeitpunkt der Abfrage. Viele Befehle gelangen zunächst in die Warteschlange der Engine. TRAGEDY kann deshalb beim Erteilen eines Auftrags die Absicht vormerken und das Ergebnis beim nächsten passenden Ereignis überprüfen. [API-Übersicht im Repo](../upstream/4.7.0/doc/Scripting.md) · [Release-Commit](https://github.com/Warzone2100/warzone2100/commit/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392)

## Wie die KI im Spiel erscheint

Ein mögliches Layout innerhalb des späteren Mod-Archivs `TRAGEDY.wz` sieht so aus. Der virtuelle Pfad beginnt an der Archivwurzel.

```text
multiplay/skirmish/tragedy.json
multiplay/skirmish/tragedy.js
multiplay/skirmish/tragedy/economy.js
```

In der JSON-Datei reicht für die Registrierung ein Block mit Anzeigename, Skriptdatei und Beschreibung.

```json
{
  "AI": {
    "name": "TRAGEDY",
    "js": "tragedy.js",
    "tip": "Skirmish-KI für Warzone 2100"
  }
}
```

Der Loader durchsucht `multiplay/skirmish/` nach JSON-Dateien und liest den Block `AI`. Deshalb gehören Hilfsdaten in einen Unterordner. Der Haupteinstieg kann etwa `include("/multiplay/skirmish/tragedy/economy.js")` aufrufen. Unter Windows lässt sich der richtige Datenordner im Spiel über **Options → Open Configuration Directory** öffnen. Bei einem getaggten Release 4.7.0 kann das Paket zum lokalen Ausprobieren unter `mods/4.7.0/autoload/` liegen. Für einen Spieltest in einem sauberen Profil prüfen, ob der Name in der KI-Auswahl erscheint und der Skriptkontext beim Start geladen wird. [Loader und JSON-Felder](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/multiint.cpp#L922-L960) · [Einstieg von SemperFi](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi.js) · [Versionsordner](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/version.cpp#L139-L155) · [Autoload im Multiplayer](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/init.cpp#L694-L715) · [Konfigurationsordner](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/doc/ConfigDir.md)

## Wann der Planer arbeiten kann

| Zeitpunkt | Beobachtung aus der API | Folgerung für TRAGEDY |
|---|---|---|
| `eventGameInit()` | Initialisierung läuft noch. | Skriptzustand anlegen. |
| `eventStartLevel()` | Die Karte ist bereit. Die API-Doku empfiehlt, den ersten Forschungsauftrag auf einen späteren Frame zu verschieben. | Vorhandene Gebäude und Einheiten erfassen, Rollen zuteilen, erste Laborentscheidung mit `queue("planResearch")` anstoßen. |
| `eventDroidBuilt`, `eventStructureBuilt` | Einheit oder Gebäude ist fertig. Bei Skripterzeugung kann das übergebene Fabrik- bzw. Bauobjekt fehlen. | Produktionsauftrag abhaken und die neue Einheit zuweisen. Bei einem eigenen Gebäude die zuvor reservierte Baustelle freigeben. |
| `eventObjectTransfer(object, from)` | Übergabe und Übernahme lösen eigene Ereignisse aus. `object.player` ist der neue Besitzer. | Übernommene Einheiten zuordnen und abgegebene aus dem Auftragsbestand austragen. |
| `eventResearched(research, structure, player)` | Bei Forschung eines Verbündeten kann `structure` leer sein. | Verfügbarkeit neu berechnen. Ein Labor erst nach Prüfung erneut verplanen. |
| `eventAttacked(victim, attacker)` | Die Engine drosselt Meldungen wiederholter Treffer und prüft hier den Besitzer des Opfers. | Ein Warnsignal für die Verteidigung setzen. Verluste und Schadensrate über eine eigene Zeitreihe beobachten. |
| `eventDroidIdle(droid)` | Eine Einheit benötigt Befehle. | Unerledigten Auftrag dieser Einheit prüfen. Einen blockierten Bau oder Marsch zusätzlich per Zeitlimit erkennen. |

[Ereignisse im Repo](../upstream/4.7.0/doc/js-events.md) · [Verarbeitung von Angriffsmeldungen](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/qtscript.cpp#L1353-L1376) · [Einstieg mit vorhandenen Einheiten und mehreren Timern](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi_includes/events.js#L122-L154)

Ein lang laufender Callback hält das Spiel auf. Lokale Gefahrenabfragen passen in die unmittelbare Reaktion. Größere Aufgaben wie die nächste Expansion lassen sich über mehrere Frames verteilen. `queue("name")` plant einen einzelnen späteren Aufruf, `setTimer("name", ms)` wiederholt ihn. Der Name muss als globale Funktion auflösbar sein. Bei einem Aufruf mit gebundenem Spielobjekt beendet dessen Tod den Timer. Mit `profile("name", ...)` lässt sich der Aufwand einer Funktion im Performance-Monitor erfassen. [Funktionsreferenz im Repo](../upstream/4.7.0/doc/js-functions.md) · [Timer-Auflösung in QuickJS](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/quickjs_backend.cpp#L2532-L2565)

## Was der Bot über seine Gegner erfahren kann

Besitzerfilter, Sichtfilter und Spielerkontext haben unterschiedliche Bedeutungen. `me` ist der KI-Spieler. `selectedPlayer` bezeichnet den vom ausführenden Client gesteuerten Spieler. Für ein Profil mit aufklärungsabhängigen Entscheidungen eignen sich folgende Abfragen und Grenzen.

| Frage | Zugriff in 4.7.0 | Bedeutung |
|---|---|---|
| Welche Gegner meldet die Engine nahe der Baustelle? | `enumRange(x, y, radius, ENEMIES, true)` | Lokale Raumsuche mit Sichtfilter der eigenen KI. Bei `enumArea` und `enumRange` ist der Standard für `seen` bereits `true`. |
| Welche Fahrzeuge eines bestimmten Spielers meldet sie? | `enumDroid(enemy, DROID_ANY, me)` | Das erste Argument bestimmt den Besitzer, das dritte die Sichtperspektive. Ohne drittes Argument entfällt die Sichtprüfung. Dasselbe Prinzip gilt bei `enumStruct(enemy, FACTORY, me)`. |
| Wo wurde Öl entdeckt? | `enumFeature(me, "OilResource")` | Liefert dem Spieler bekannte Ölquellen als Features. Bereits bebaute Quellen separat über Fördertürme beobachten. `derrickPositions` enthält Startkoordinaten der Karte und erlaubt anderes Vorwissen. |
| Was meldet das Radar? | `enumBlips(me)` | Liefert Positionsmeldungen bestimmter Radarkontakte. Ein Kontakt allein begründet noch keine identifizierte Waffe. |
| Ist ein länger bekanntes Ziel noch da? | Eigene letzte Sichtung mit Ort und Spielzeit | Erneute Sichtprüfung vor einem Objektbefehl. Bis dahin mit dem letzten Ort und abnehmender Gewissheit planen. `getObject(type, player, id)` bietet keinen Sichtparameter. |

Die Engine prüft bei mehreren Aufzählungen, ob der Sichtwert **größer als null** ist. Auch teilweise sichtbare Kontakte können diese Bedingung erfüllen. Für einen Vergleich mit menschlichem Kartenwissen deshalb im Test prüfen, welche Detaildaten bei einem reinen Radarkontakt in den Planer gelangen. Auch Ereignisse verdienen diese Prüfung. `eventDestroyed` und `eventPickup` werden an alle Skriptinstanzen geschickt. Der Angreifer in `eventAttacked` wird ohne eigene Sichtprüfung übergeben. Aus einer entfernten Zerstörung sollte ein Aufklärungsprofil erst dann Wissen gewinnen, wenn eine zulässige Beobachtung vorliegt. `eventObjectSeen` setzt passende Objektlabels und deren Aktivierung voraus. Es erfasst allein keine vollständige Sichtungshistorie. [Sichtfilter und Radarpositionen](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1026-L1176) · [Radiusabfrage](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1259-L1291) · [Zerstörung, Pickup und Sichtung](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/qtscript.cpp#L1416-L1479) · [Globale Karteninformationen im Repo](../upstream/4.7.0/doc/js-globals.md)

## Vom Entschluss zum Spielbefehl

| Entscheidung | Geeignete Schnittstellen | Was den Erfolg belegt |
|---|---|---|
| Neues Gebäude platzieren | `isStructureAvailable` prüft Freischaltung und Limit. `pickStructLocation` sucht einen Standort. `structureCanFit` prüft einen konkreten Standort. `orderDroidBuild(truck, DORDER_BUILD, stat, x, y)` beauftragt den Bau. | `true` beim Auftrag kann bereits einen eingereihten oder identischen Befehl bedeuten. Fortschritt über eine Baustelle an der Position und später über `eventStructureBuilt` prüfen. |
| Passenden Truck schicken | `droidCanReach` und `propulsionCanReach` prüfen die grundsätzliche Erreichbarkeit. `MapTiles[y][x]` enthält Geländetyp und Kontinentdaten für unterschiedliche Antriebe. | Spielerbauten können eine grundsätzlich befahrbare Passage versperren. Bei ausbleibendem Fortschritt nach neuer Route, neuem Truck oder anderer Expansion suchen. |
| Fahrzeug produzieren | Freie, fertiggestellte Fabrik prüfen. `buildDroid` akzeptiert geordnete Komponentenlisten und prüft unter anderem die Körpergröße gegen die Fabrikkapazität. Für Cyborgs zusammengehörige Komponenten als konkrete Kombination wählen. | Rückgabe prüfen, dann Auslieferung in `eventDroidBuilt` zählen. `getDroidProduction` liefert eine virtuelle Vorschau. |
| Forschung priorisieren | `enumResearch()` nennt aktuell verfügbare Themen. `findResearch(id)` durchläuft die Voraussetzungen. Die Ergebnisliste ist auch bei einem bereits begonnenen oder vorgemerkten Ziel leer. Den Abschluss über `getResearch(id).done` prüfen. `pursueResearch(lab, id)` kann eine verfügbare Voraussetzung anfangen. | Pro Labor einen angenommenen Auftrag vormerken. Beim Schätzen der Gesamtkosten die Ergebnisse von `findResearch` nach ID zusammenführen, da mehrere Zweige dieselbe Voraussetzung enthalten können. |
| Ressourcen verteilen | `playerPower(me)` und `queuedPower(me)` liefern Bestand und angeforderte Energie. SemperFi verwendet deren Differenz. | Bereits geplante zusätzliche Aufträge im selben Callback mitrechnen. Im Spiel prüfen, ob neue Produktion eine dringende Verteidigung oder einen Generator verzögert. |
| Gruppe bewegen oder unterstützen | `orderDroidLoc(unit, DORDER_SCOUT, x, y)` greift Kontakte unterwegs auf. `orderDroidObj(unit, DORDER_ATTACK, target)` richtet sich an ein konkretes Objekt. `DORDER_FIRESUPPORT` weist geeignete Einheiten einem Sensor zu. | Zielerreichung, Gefechtskontakt oder Verlust getrennt erfassen. Bei VTOLs helfen `armed`, `DORDER_REARM` und der Zustand der Pads bei der Entscheidung über einen weiteren Einsatz. |

[Funktionssignaturen im Repo](../upstream/4.7.0/doc/js-functions.md) · [Objektfelder und Befehle im Repo](../upstream/4.7.0/doc/js-objects.md) · [Baubefehl](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L366-L394) · [Forschung und Voraussetzungen](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1302-L1440) · [Fabrikprüfung](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L1881-L1915) · [Energiereserve in SemperFi](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi_includes/miscFunctions.js#L26-L30)

## Reproduzierbarkeit und Speichern

**Zufall im Mehrspielerbetrieb.** Eine gewöhnliche Skirmish-KI läuft auf dem zuständigen Client. `syncRandom()` verbraucht eine Zufallszahl der gemeinsamen Simulation. Ein Aufruf, der nur auf dem KI-Client erfolgt, kann die Partie desynchronisieren. Für reproduzierbare Entscheidungen bietet sich eine feste Priorisierung mit eindeutigem Tie-Breaker an, etwa Kosten, Entfernung, dann Objekt-ID. Soll TRAGEDY mehrere Eröffnungen auslosen, lassen sich ein eigener Startwert und der Zustand eines privaten Zufallsgenerators protokollieren und speichern. Die Zufallsentscheidungen der anderen Bots bleiben eine gesonderte Streuquelle. SemperFi verwendet unter anderem `Math.random()`. [Zuständiger Client](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/multiint.cpp#L573-L606) · [Semantik von syncRandom](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/wzapi.cpp#L290-L299) · [Zufallsfunktion in SemperFi](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/data/mp/multiplay/skirmish/semperfi_includes/miscFunctions.js#L20-L24)

**Zustand nach dem Laden.** Für dauerhafte Pläne eignen sich einfache globale `var`-Werte und Arrays, etwa Objektkennung, Besitzer, Typ, Zielkoordinaten und Zeit des letzten Befehls. Die Engine liefert Spielobjekte als Momentaufnahme. Eigene Objekte anhand ihrer Kennung erneut auflösen und Tod oder Besitzerwechsel berücksichtigen. QuickJS serialisiert Eigenschaften des globalen Objekts, die Engine speichert außerdem Gruppen und Timer. In `eventGameLoaded` einen abgeleiteten Cache bei Bedarf neu aufbauen. Ein zweites Anlegen aller Timer würde die Entscheidungsfrequenz verändern. [Skriptzustand und Fallstricke im Repo](../upstream/4.7.0/doc/Scripting.md) · [Speichern des globalen Objekts](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/quickjs_backend.cpp#L2839-L2882) · [Gruppen und Timer](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/qtscript.cpp#L698-L741)

## Kleine Versuche vor dem ersten Turnier

1. **Doppelauftrag.** Zwei Trucks gleichzeitig an dieselbe freie Ölquelle schicken lassen. Das Entscheidungsprotokoll sollte genau einen Erstauftrag für diesen Ort zeigen. Ein bewusst geplanter Helfer darf anschließend dazukommen.
2. **Verdeckter Gegner.** Einen Gegner außerhalb der Sicht bewegen und zerstören lassen. Im Aufklärungsprofil bleibt das Wissen über seine aktuelle Position und seinen Verlust bis zu einer zulässigen Beobachtung offen. Einen nur per Radar erfassten Kontakt gesondert prüfen.
3. **Blockierter Pass.** Eine später errichtete Mauer trennt Truck und Baustelle. Prüfen, wann TRAGEDY den Stillstand bemerkt und ob es die reservierte Baustelle wieder freigibt.
4. **Speichern während der Produktion.** Direkt nach einem angenommenen Fabrikauftrag speichern. Nach dem Laden die Zahl der Fertigstellungen, aktiven Timer und Reservierungen mit einem durchgängigen Kontrolllauf vergleichen.
5. **Gemeinsame Forschung.** Zwei verbündete KIs verfolgen dasselbe Ziel. In Partien mit und ohne geteilte Forschung Laborbelegung, Ereignisse und Forschungsabschluss protokollieren.

Für die Diagnose zeigen **Contexts** und **Selected** im Debug-Menü Skriptzustand und ausgewähltes Spielobjekt. `debug()` schreibt in die Kommandoausgabe, `dump()` in eine Debug-Datei. Ein Entscheidungsprotokoll mit Spielzeit, Spieler, Objekt-ID, Auftrag, Rückgabewert und beobachtetem Abschluss hilft bei einem stillstehenden Truck zu unterscheiden, ob bereits die Befehlsausgabe scheiterte oder erst der Weg zur Baustelle. Die Versuche oben sind Entwürfe für die spätere Implementierung. [Debugging-Anleitung](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/doc/Debugging.md)
