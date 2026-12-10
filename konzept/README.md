# TRAGEDY v1 – Entwurf einer adaptiven Skirmish-KI

**Ziel für die erste spielbare Version:** TRAGEDY soll im unveränderten Multiplayer-Regelsatz von Warzone 2100 4.7.0 gewinnen können, wenn sie den Gegner erst aufklären muss, ihre Wirtschaft selbst finanziert und für jede Bedienhandlung Zeit braucht. Ein früher Erfolg wäre ein Bot, der einen Angriff auf sein Außenöl kommen sieht, einen gefährdeten Truck rechtzeitig zurückzieht, die nächste Fabrik sinnvoll belegt und die Quelle später zurückholt. Alle vier Entscheidungen müssen sich aus dem damaligen Wissen erklären lassen.

| Wenn du diesen Teil entwickelst … | … beginne hier |
|---|---|
| Informationsrechte, Nebel, zulässige Aktionen, Klickäquivalente und Prioritäten | [Fairplay und Bedienung](Fairplay-und-Bedienung.md) |
| Feindbilder, Gegenstrategien, Strategiewechsel und mehrere Gegner | [Gegnermodelle und Strategiewechsel](Gegnermodelle-und-Strategiewechsel.md) |
| Bauaufträge, Öl, Eröffnungen, Forschungswege und Fahrzeugentwürfe | [Wirtschaft und Forschung](Wirtschaft-und-Forschung.md) |
| Bewegung, Gruppen, Gefechtsbewertung, Rückzug, Reparatur und Timing | [Truppenführung](Truppenfuehrung.md) |
| JS-Paket, erste Arbeitspakete, Testgegner und Abnahme der v1 | [Implementierung und Abnahme](Implementierung-und-Abnahme.md) |

Die Zahlen in den Entscheidungsregeln sind Startparameter für die ersten Versuche. Bindend sind Informationsrechte, Motorikgrenzen und die Voraussetzungen, unter denen ein Testergebnis zählt. Die Spieldaten sind auf den Release-Commit `7d3d8e51a61ceee89e6bf672a41337e1a9cd7392` festgelegt. [Quellen und Prüfsummen](../research/upstream/README.md)

**Spielregeln für TRAGEDY.** Ein Radarblip liefert einen Ort. Eine identifizierte Sichtung kann einen Gegnerplan begründen. Alle Fronten, Menüs und Einheiten teilen sich maximal **300 Klickäquivalente in beliebigen 60 Spielsekunden**, höchstens **10 in einer Spielsekunde** und mindestens **100 ms Abstand** zwischen zwei Eingaben. Untätige Phasen bleiben untätig. Für eine Partie mit denselben Start- und Einkommensbedingungen wie ein Mensch erhält TRAGEDY den Slot **Medium**. Hard und Insane verändern die Ausstattung oder Förderung durch die Engine. [Fairplayvertrag](Fairplay-und-Bedienung.md)

**Neun kombinierbare Gegnerprofile.** Früher Bodendruck, bewegliche Ölüberfälle, Cyborg-Masse, schwere Fahrzeuggruppe, schnelle Ölexpansion, befestigter Durchgang, sensorgestützte Artillerie, VTOL-Schwerpunkt und Hover-Flanke. „Unbekannt“ ist der reguläre Startzustand. Ein und derselbe Gegner kann später etwa Außenöl ausbauen und zugleich Luftangriffe führen. [Belege, Gegenpläne und Wechselregeln](Gegnermodelle-und-Strategiewechsel.md)

## Ein Entscheidungsweg für die gesamte KI

```mermaid
flowchart TD
    E["Engine-Ereignisse und eigene Sicht"] --> O["Beobachtungen prüfen und zusammenfassen"]
    O --> W["Weltmodell mit Ort, Zeit und Wissensstand"]
    W --> G["Gegnerprofile und Gefahren je Front"]
    W --> T["Lokale Gefechts- und Wegebeurteilung"]
    G --> P["Gemeinsamer Wirtschafts- und Einsatzplan"]
    T --> P
    P --> I["Auftragsabsichten mit Ziel, Frist und Reservierung"]
    I --> M["Bedienung planen und Klickbudget abbuchen"]
    M --> A["Zulässigen Engine-Befehl erteilen"]
    A --> E
```

**Beobachtung.** Ein Ereignis landet zuerst beim Sichtadapter. Dieser trennt eigene Zustände, identifizierte Sichtungen, anonyme Kontakte und Erinnerungen. Erst sein reduzierter Datensatz erreicht die Planer. So kann die KI einen Truck nach einem Treffer wegschicken, selbst wenn kein gegnerisches Modell klar erkennbar ist. Für das Umschalten auf Panzerabwehr braucht sie zusätzliche Belege. Ein Cheatschalter ist für diese Trennung kein ausreichendes Kriterium. [API-Referenz und Ereignisfallen](../research/01-scripting/README.md)

**Planung.** Jeder Gegner erhält ein eigenes Modell. Die Strategie beschreibt den Bedarf, etwa „am westlichen Öl fehlt kurzfristig Schutz gegen Luftziele“. Der zentrale Planer übersetzt ihn in tatsächlich verfügbare Einheiten und mittel- oder langfristige Produktionsziele. Eine Fabrik, ein Truck, ein Labor, eine Gruppe und ein Powerbetrag können im selben Zeitraum jeweils nur einmal zugesagt werden. Die lokale Gefechtsbeurteilung darf ein unmittelbar schlechtes Gefecht abbrechen. Sie kann weder eine zweite Werkstattbelegung noch zusätzliche Klicks erzeugen.

**Ausführung.** Sämtliche spielwirksamen Absichten laufen durch `motor.submit(intent)`. Der Dispatcher besitzt die gemeinsame Warteschlange für Bau, Forschung, Produktion und Truppen. Er prüft Sichtrecht, eigene Verfügung über die Akteure, freie Reservierungen, verbleibende Zeit und Bedienkosten nochmals beim Ausführen. Spielzeit ist die Uhr für jedes dieser Kriterien, auch wenn vier Headless-Partien parallel laufen. [Testsetup auf diesem Gerät](../research/04-testing/README.md)

## Datenverträge

Diese Begriffe bezeichnen die Schnittstellen der geplanten JS-Module. In gespeicherten Zuständen stehen einfache Zahlen, Strings, Arrays und Objekte. Flüchtige Engine-Objekte leben höchstens für den aktuellen Callback.

| Datensatz | Mindestinhalt | Zuständigkeit |
|---|---|---|
| Beobachtung | Spielzeit in ms, Herkunft, erlaubte Sichtstufe, Kachel oder Region, soweit erkennbar Besitzer und Typ. Identifizierbare Objekte erhalten einen internen Kontaktschlüssel. | Nur der Sichtadapter erzeugt neue Tatsachen über Gegner. Eine nicht mehr bestätigte Position wird Erinnerung. |
| Frontbedarf | Front, benötigte Fähigkeit, Priorität 0–1, spätester sinnvoller Einsatzzeitpunkt, Planungshorizont, Gefahr und Kennungen der Belege. | Das Gegnermodell meldet Bedarf. Eine Einheit wird erst im zentralen Plan gebunden. |
| Vorschlag | Zweck, benötigte Akteure/Ressourcen, frühester und spätester Zeitpunkt, erwarteter Gewinn, Risiken, verfügbare Alternative. | Wirtschaft und Truppenführung konkurrieren um die gleichen knappen Mittel. |
| Auftrag | Stabile Kennung, Zielregion oder zulässiger Kontakt, zugeteilte eigene IDs, erwartetes Ergebnis, reservierte Power, Gültigkeit, Abbruchgrund. | Der Planer hält den Lebenszyklus und ordnet Bestätigungen zu. |
| Bedienabsicht | Auftrag, konkrete Auswahl oder UI-Gruppe, Bedienhandlung, Ziel, frühester Termin, Frist, Dringlichkeit, erneute Prüfung unmittelbar vor Ausgabe. | Der Motorikadapter bestimmt die Kosten anhand der virtuellen Auswahl und der Menüs. Aufrufer können ihre Kosten nicht selbst herabsetzen. |

Ein Auftrag durchläuft **vorgeschlagen → reserviert → in Bedienung → an die Engine gesendet → bestätigt**. Abbruch, Ablauf oder ein verlorener Akteur lösen die Reservierung. Bereits bezahlte Eingaben bleiben gezählt. Ein ausbleibendes Ereignis führt zunächst zu einer Prüfung des eigenen Bestands und der Baustelle. Erst ein nachweislich fehlgeschlagener oder abgelaufener Auftrag darf mit neuer Kennung erneut antreten.

## Wenn zwei richtige Entscheidungen dieselbe Einheit brauchen

1. **Machbarkeit zuerst.** Für jeden Kandidaten die noch nötigen UI-Schritte, freie Bau-/Fabrik-/Laborzeit und Reisezeit schätzen. Ein vorgesehener Objektangriff benötigt ein gültiges Zielrecht. Reicht die Zeit selbst im günstigen Fall nicht, bleibt der Kandidat allenfalls eine spätere Option. Für den aktuellen Bedarf wird die nächstbeste sofort wirksame Handlung betrachtet.
2. **Existenzielle Gefahr vor Ausbau.** Ein erreichbarer Rückzug des letzten Trucks oder die Rettung der letzten produktiven Fabrik darf einen noch nicht ausgeführten Ausbau verdrängen. Er erhält den nächsten rechtmäßigen Bedienungsschritt, sofern er voraussichtlich noch etwas rettet. Bei unbestätigter Gefahr sind Aufklärung und kostengünstige Vorsorge zulässig. Eine bloße Vermutung verdrängt nicht pauschal die Wirtschaft.
3. **Reguläre Aufträge sortieren.** Zuerst gilt die priorisierte Bedarfslücke der Front oder der wirtschaftliche Engpass. Für v1 erhalten Wiederherstellung der einzigen Produktions- oder Einkommensmöglichkeit Priorität 0,9, ein fehlender Baustein der Eröffnung 0,7, zusätzliche Auslastung vorhandener Kapazität 0,5 und Ausbau ohne Engpass 0,25. Die Profilsteuerung liefert ihre Prioritäten im selben Bereich. Bei Gleichstand zuerst den kleineren zeitlichen Spielraum wählen: Frist minus früheste erwartete Wirkung. Anschließend den Kandidaten mit niedrigerem zusätzlichem Powerbedarf, dann die ältere Anforderung und schließlich die stabile Kennung wählen. Offene normale Aufträge gewinnen nach 20 s Wartezeit je 0,05 Priorität pro weiteren 20 s bis maximal 0,85, solange Zweck und Ziel gültig bleiben.
4. **Inkrementell zusagen.** Nach jeder Bindung die Restlücke und die Verfügbarkeit aktualisieren. Hilft eine Gruppe bereits als Eskorte, zählen ihre Waffen auch für die von ihr tatsächlich gedeckte Region. Ein zweiter Gegnertyp am selben Ort erzeugt keinen zweiten Anspruch auf dieselbe Gruppe. Die flexible Reserve der Frontverteilung bezieht sich nur auf nach Kernbedarf und Zusagen freie Ressourcen.
5. **Ausfall behandeln.** Ist aus allen Kandidaten nur Halten möglich, bleibt der aktuelle sinnvolle Auftrag bestehen. Der Planer protokolliert den Engpass und setzt eine Neubewertung für die nächste relevante Sichtung, Freischaltung, Zahlung oder Fertigstellung. Ein wiederholter gleichartiger Vorschlag ersetzt seine frühere Kopie.

## Entscheidungsrhythmus

| Auslöser | Arbeit im Spiel |
|---|---|
| Start oder Laden | Eigene Einheiten und fertige Gebäude erfassen, eigene Freischaltungen lesen, bestehende Aufträge abgleichen. Nach dem Laden die Zeitstempel des Motorikfensters und die Zielhistorie erhalten. |
| Ein 100-ms-Takt | Dringende zulässige Ereignisse zusammenfassen, fällige Auswahl/Befehle prüfen und höchstens einen virtuellen Bedienungsschritt ausführen. Ereignishandler senden nie selbst einen Befehl. |
| Neuer bestätigter Kontakt, eigene Beschädigung, Aufgabe erledigt | Nur betroffene Front, Gruppe oder Ressource zur Neubewertung vormerken. Eine akute Bedrohung darf vor der nächsten regulären Strategieauswertung berücksichtigt werden. |
| Jede Spielsekunde | Freie Akteure, Powerzusagen und kurzfristige Aufträge abgleichen. Für ausgelastete oder festgefahrene Einheiten den Fortschritt prüfen. Räumliche Abfragen und Gruppenbewertungen zeitversetzt bearbeiten. |
| Alle zehn Spielsekunden | Feindbilder, Frontgewichtung, Forschung und Produktionsmix gemeinsam bewerten. Eine beobachtete Änderung kann einen früheren Lauf auslösen. Zwischenstände verwenden, bis eine vollständige neue Bewertung vorliegt. |

Die KI bewertet eine neue Bewegungsabsicht vor Ausgabe und eine laufende Bewegung bei relevanten Veränderungen. Berechnungen wie die Ankunftszeit eines Trupps können viele Einheiten gemeinsam nutzen. Internes Nachdenken kostet Rechenzeit. Auswahl, Zielwechsel und Aufträge verbrauchen das humanähnliche Bedienbudget. Der Scheduler gibt auch bei einem langsamen Frame keine verpassten Klicks gesammelt aus.

## Wie TRAGEDY eine Partie zu Ende spielt

Nach der Zuteilung des notwendigen Schutzes plant der zentrale Planer aktiv die Verwendung der freien Kampfgruppen. Alle zehn Spielsekunden vergleicht er das Halten des aktuellen Auftrags, das Sichern einer zusätzlichen Quelle, den Besuch eines veralteten Kontaktorts und einen Vorstoß zu einem **beobachteten** wirtschaftlichen oder militärischen Ziel. Ein früher Gegner ohne bestätigtes Profil verhindert damit weder Erkundung noch die Initiative auf der Karte.

Für einen Vorstoß werden auf einem Horizont von 60 Spielsekunden vier Größen in Power-Äquivalenten geschätzt: voraussichtlicher Verlust beobachteter gegnerischer Objekte, plausibel unterbrochener Ertrag, eigene erwartete Verluste und entgangener eigener Ertrag durch den Truppenabzug. Unsichere Einnahmen werden als Intervall geführt. Der untere Rand des Nettoertrags pro gebundener Gruppensekunde ergibt die Rangfolge. Je schwächer die Sicht, desto eher gewinnt die billigere Erkundung. Die tatsächliche Bewegung benötigt zusätzlich das lokale Kräfteverhältnis, eine erreichbare Route, freie Bedienzeit und einen Abbruchpunkt. Die Front kann einen früher positiven Vorstoß bis zur nächsten rechtmäßigen Geste widerrufen.

**Zahlenbeispiel.** Ein Vorstoß zu einem sichtbaren Außenposten verspricht in der konservativen Schätzung 90 Power an zerstörbaren Gebäuden und 30 an verlorenem Ertrag. Die eigene Gruppe riskiert 35 Power und ihr Abzug kostet voraussichtlich 15. Bei 20 s Bindung bleiben `(90 + 30 − 35 − 15) / 20 = 3,5` Power pro Gruppensekunde. Ein Angriff auf eine sichtbare Fabrik mit 140 erwarteter Wirkung, 110 eigener Verlustgefahr und 20 Kosten zu Hause liefert bei 25 s nur 0,4. Der Außenposten gewinnt, solange die taktische Prüfung trägt. Ist sein Besitzer in einem FFA gerade im Kampf mit einem Dritten und würde TRAGEDY diesem durch den Angriff eine ungeschützte eigene Flanke öffnen, steigen die Kosten zu Hause.

Fallen alle lohnenden bestätigten Ziele weg, verteilen sich Scouts nach Informationsgewinn auf erreichbare, seit Längerem unbeobachtete Regionen. Das verhindert, dass die Armee vor einer leeren Erinnerung stehen bleibt. Der Bot kann die Wiederaufbaufähigkeit eines Gegners aus sichtbaren Werken und Trucks schätzen. Das Spielende übernimmt die Engine mit ihren Teamregeln. [Offizielle Endbedingungen](../research/upstream/4.7.0/data/mp/multiplay/script/rules/endconditions.js)

## Beispiel einer vollständigen Entscheidung

Auf Gamma hat TRAGEDY einen Truck an einer Außenquelle, eine kleine MG-Gruppe in der Nähe und eine freie Fabrik. Zuerst meldet der Truck Schaden. Das allein genügt, um seinen exponierten Bauauftrag neu zu bewerten. Die gegnerische Technik und die Position des Angreifers bleiben offen. Kann der Truck über bekannte Kacheln eine eigene Deckungsposition erreichen, wird der Rückzugsauftrag mit knapper Frist vorgemerkt. Ein noch ausstehender Menüschritt für den nächsten Fabrikauftrag kann warten.

Ein eigener Beobachter identifiziert anschließend mehrere Kettenfahrzeuge. Das betroffene Gegnermodell erhält neue Belege. Der Planer prüft eine vorhandene mobile Panzerabwehr, die nächste legal produzierbare Zwischenlösung und die Restzeit bis zum Lancer. Ein noch nicht fertiges Forschungsziel trägt heute keine Feuerkraft zur Verteidigung bei. Ein zweiter Gegner mit einzelnen entfernten Radarkontakten rechtfertigt weitere Aufklärung. Er bekommt die für den ersten Gegner gebundene Gruppe nicht zusätzlich zugeteilt.

Erst wenn sich der Gegner verlagert, die Quelle erneut aufgeklärt ist und die neue Kräftebewertung den Weg trägt, plant TRAGEDY den Wiederaufbau. Im Protokoll müssen sich die erste Schadensmeldung, die spätere Identifizierung, der ausgeführte Rückzug und der erneute Bauauftrag zeitlich auseinanderhalten lassen. Das ist zugleich eine Ende-zu-Ende-Prüfung aller vier Nutzeranforderungen.
