# TRAGEDY v1 – Abnahme in Warzone 2100 4.7.0

Geprüft wird das installierbare [TRAGEDY.wz](../dist/TRAGEDY.wz) mit SHA-256 `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. Der [Vergleichsbot mit fester Strategie](../dist/TRAGEDY-Fixed.wz) hat SHA-256 `0c41ca61eadfef5fae7f3be5521b5fede177353a1bed8e66b7f8ac74e6176f0a`. Beide laufen in der nativen Windows-ARM64-Engine. Jede gewertete Partie verwendet ein eigenes Profil. Spielzeit ist die Uhr für KI und Eingabebudget.

[Tabellen zur Spielstärke](Spielstaerke.md) · [Maschinenlesbare Einzelpartien](partien.json) · [Dateiliste und Prüfsummen der beiden Pakete](release-manifest.json)

**Sportliches Ergebnis.** Die adaptive KI spielte 100 gewertete Partien gegen andere veröffentlichte Bots, einschließlich FFA und Teamspielen. Sie gewann zwei, erreichte 33-mal als aktiver Teilnehmer die Spielzeitgrenze und verlor 65. Die beiden Siege gelangen gegen NullBot auf Gamma und gegen Nexus auf Monocot. Eine verlässlich überdurchschnittliche Spielstärke hat diese Version damit nicht erreicht.

Im identisch angesetzten Vergleich gegen SemperFi, Cobra und NullBot auf Gamma sowie gegen Nexus auf Monocot erreichte TRAGEDY 17 von 88 möglichen Punkten. Die feste Referenz erreichte 16. Der Unterschied entstand auf Gamma. Auf der zurückgehaltenen Karte Monocot erzielten beide jeweils 15 von 40 Punkten. Dieser Vergleich liefert keinen belastbaren Nachweis für eine allgemeine Überlegenheit der adaptiven Strategie.

**Umfang der Freigabe.** Alle 68 JavaScript-Tests und die Reproduzierbarkeitsprüfung beider Installationspakete bestanden. In der Originalengine wurden 204 Wertungspartien ohne technischen Abbruch abgeschlossen: 100 mit der adaptiven KI gegen veröffentlichte Gegner, 88 mit der festen Referenz gegen SemperFi, Cobra, NullBot und Nexus und 16 direkte Duelle der beiden Varianten. Alle 16 direkten Duelle erreichten das vereinbarte Limit von 30 Spielminuten. Über die Wertungspartien hinweg wurden 1.102.315 virtuelle Eingaben beider TRAGEDY-Varianten geprüft. Die Maxima lagen bei zehn in einer rollenden Sekunde und 300 in einer rollenden Minute. Die Mehrspielerszenarien liefen lokal. Ergebnisse zur Netzwerksynchronisation zwischen mehreren Rechnern oder zur Stärke gegen menschliche Spieler liegen aus dieser Abnahme nicht vor.

## Funktionsnachweise

| Bereich | Was tatsächlich geprüft wurde |
|---|---|
| Erkennung und Strategie | Kontrollierte Beobachtungsfolgen für alle neun Profile, sich widersprechende Belege, Hybridprofile, Hysterese, zwei Fronten, Erreichbarkeit, deduplizierte Sichtungen und getrennte Luft-/Bodenabwehr. Im nativen Spielszenario wurden zwei VTOLs und ein Pad identifiziert, Flugabwehr angefordert und anschließend das Luftprofil aktiviert. [Modultests](../tests/strategy.test.js) · [Native Luftabwehrszene](../tests/field/air-profile.json) |
| Fairplay | Der Produktionsadapter wurde in getrennten Spielerkontexten gegen native Spielstände geprüft. Ein voll sichtbarer Gegner erhält ein Zielticket. Nach Zeugenverlust fällt es weg, obwohl sein Modell noch ausblendet. Radar und ECM liefern anonyme Kartenbereiche. Ein im Nebel entfernter Derrick wird erst nach sichtbarer Bestätigung des freien Öls wieder zum Bauziel. Die Spielstände enthalten den nativen Sichtwert zu den Messzeitpunkten. [Szenen, Messwerte und Grenzen](../tests/visibility/README.md) |
| Bedienung | Unit- und Engine-Prüfungen zählen tatsächliche virtuelle Eingaben einschließlich Auswahl, Kamera, Menüs und erfolgloser Versuche. Ein unabhängiger Prüfer berechnet gleitende Fenster, zeitliche Abstände und Ermüdung aus dem Journal erneut. Jeder gewertete TRAGEDY-Slot muss diesen Test bestehen. [Bedienungstests](../tests/fairplay.test.js) · [Journalprüfer](../research/04-testing/audit_inputs.py) |
| Gefechtsführung | Ein beschädigter Bodendroide und ein VTOL wurden in der Engine versorgt und wieder eingesetzt. Zwei Gruppen hielten trotz Sichtverlust ihre unterschiedlichen Starttermine ein. Die tatsächlichen ersten MG-Schüsse lagen 4,6 Spielsekunden auseinander. [Feldtests und Aufzeichnungen](../tests/field/README.md) |
| Wirtschaft und Laden | Powerzusagen, parallele Aufträge und eigene Forschung werden auf doppelte Belegung geprüft. Im nativen Wiederaufbautest ging aus der letzten Cyborgfabrik ein Engineer hervor. Er errichtete eine reguläre Fahrzeugfabrik. Eine bereits bezahlte Fabrikproduktion behielt über Save/Load dieselbe Vorlage und wurde genau einmal fertig. Der 100-ms-Timer blieb einmalig registriert. [Wirtschaft](../tests/economy.test.js) · [Wiederaufbau](../tests/field/recovery.json) · [Native Save/Load-Daten](../tests/savegame/README.md) |
| Radarerkundung | In der Engine klärte ein VTOL einen zunächst anonymen Radarkontakt auf. Auf den bezahlten Marschbefehl bei 8,902 s folgten Halt, Kamerafokus und bei 14,502 s das erste optische Zielticket. In der Gegenprobe kam der Bodenscout nicht voran. Er brach die Mission ab und erzeugte kein Ticket. [Native Messungen](../tests/recon_field/README.md) · [Entscheidungstests](../tests/recon.test.js) |
| Paket | Beide Archive lassen sich bytegleich aus den Quellen reproduzieren. Enthalten sind Bot, Deskriptor und Herkunftshinweise. Die Instrumentierung der Prüfszenen liegt außerhalb des spielbaren Mod. [Paketprüfung](../tests/test_package.py) |

## Was während der Entwicklung geändert wurde

Auf Gamma vergingen auf einer Startseite zunächst über drei Spielminuten bis zum ersten Fabrikauftrag. Der Bot reserviert jetzt den ersten nutzbaren Werkplatz, verteilt die ersten Bauaufgaben und nutzt reguläre Ressourcenmeldungen. Eine native Paarung erreichte nach fünf Minuten 13 produzierte Droiden bei sieben bzw. acht gehaltenen Derricks. Diese Verbesserung ließ den ökonomischen Rückstand gegenüber SemperFi weiter bestehen.

Frühere Halbketten wurden über vier vertauschte Startseitenpaare mit vier Kontrollpaaren verglichen. Auf Startposition 1 stiegen die mittleren Kills von 7,5 auf 26,25, auf Position 2 von 23 auf 28,5. Beide Varianten verloren alle acht Spiele. Beim zweiten übernommenen Eingriff konnte die KI die Überlebenden einer Kontrollgruppe wieder aufrufen und Ergänzungen einzeln bezahlen. Die nativen Replays gegen NullBot Turtle bestätigen erheblich mehr tatsächlich erteilte Gruppenaufträge. Die vier Spiele erreichten das Zeitlimit. [Messwerte beider Entwicklungsvergleiche](entwicklungsvergleiche.json)

In einer separaten Doppelwerk-Eröffnung standen nach 155 bzw. 161 Spielsekunden sieben Trucks bereit. Nach sechs Minuten hielt TRAGEDY trotzdem nur fünf Derricks gegenüber 21 bzw. 20 bei SemperFi. Ein vorgezogenes zweites Labor verkürzte den Forschungsweg zum Mini-Pod, doch in den ersten acht Minuten wurde keiner ausgeliefert. Ein weiterer Versuch auf Startup sparte gezielt auf die Waffe. Die erste Auslieferung erfolgte auf einer Startseite 21,8 Sekunden früher; die Zahl der insgesamt produzierten Panzerabwehreinheiten sank auf beiden Seiten. Diese kleinen Versuche ergaben keinen reproduzierbaren Siegvorteil. [Produktions-, Finanzierungs- und Ölbeobachtungen](entwicklungsvergleiche.json)

## Eine gewonnene Partie im Detail

Über alle **48 Gamma-Partien der adaptiven KI** standen nach vier Minuten im Median sieben eigene gegen 14 gegnerische Derricks. In den 15-Sekunden-Stichproben meldete der Planer in 27 Partien einen unmittelbaren Fähigkeitsbedarf von mindestens 0,35, überwiegend für die Verteidigung. In nur einer Partie wurde ein dauerhaftes Gegnerprofil aktiviert, dort für Cyborg-Masse. Der Bot kann also vor einer festen Profileinstufung reagieren. Die strenge Sichtprüfung und die erforderlichen Bestätigungen begrenzen, wie häufig ganze Gegenstrategien im normalen Duell tatsächlich greifen.

Im elften Gamma-Duell gegen NullBot gewann TRAGEDY nach **15:33 Spielminuten**. Nach vier Minuten hielt sie sieben Derricks, NullBot neun. Nach sechs Minuten lag sie beim Öl mit 7:15 zurück, hatte aber 17 Droiden auf der Karte gegenüber zehn. Bei Minute zwölf besaß sie 28 Droiden und der Gegner vorübergehend keinen mehr. Der Endbericht meldet TRAGEDY als Sieger bei 46 produzierten Droiden und 28 Kills. NullBot hatte 26 Droiden produziert und sechs Kills erzielt. Für diese einzelne Partie wurde kein dauerhaft aktiviertes Gegnerprofil protokolliert. Sie belegt einen Sieg in der Originalengine. Welchen Nutzen ein Strategiewechsel hat, muss der Vergleich über die ganze Serie zeigen. [32 native Zwischenstände und Endbericht](gamma-nullbot-15m33s.json)

## Unterschiedliche Spielbedingungen

Auf **Rush im FFA** und auf **HighGround im Zweiplatzduell** erreichte TRAGEDY jeweils einmal als aktiver Teilnehmer die Spielzeitgrenze und verlor das andere Spiel. Auf **Bloat im 2v2** verlor ihr Team beide Spiele. Auf **Startup mit T2 gegen FishBot** und **NTWFor2 mit ausgebauter Basis gegen PeacemakerAI** meldete die Engine in beiden Startpositionen die Niederlage von TRAGEDY. Auf **MizaMaze** wurden zusätzlich zwei 2v2-Partien auf einer Achtspielerkarte mit Scavengern und geschlossenen übrigen Plätzen geprüft. Eine ging verloren, die andere erreichte für TRAGEDY das Zeitlimit. Alle zwölf Läufe lieferten auswertbare native Ergebnisse. [Vergleichspartien](partien.json) · [MizaMaze mit aktiven Slots und Eingabeaudits](mizamaze-2v2.json)

## Wiederholen

Vom Repo-Stamm aus bauen und prüfen:

```powershell
python tools/package_ai.py
python tools/package_ai.py --baseline
python tests/test_package.py
node --test tests/*.test.js
python tools/run_release_suite.py --phase calibration --jobs 4
python tools/run_release_suite.py --phase heldout --jobs 4
python tools/run_release_suite.py --phase coverage --jobs 2
```

Jede Serie friert ihre Eingabepakete im ausgegebenen Laufordner ein. `calibration` spielt je acht Startseitenpaare pro Variante gegen SemperFi, Cobra und NullBot auf Gamma. `heldout` spielt je zwanzig Paare gegen Nexus auf Monocot. Diese Kombination blieb bis zum Einfrieren des Builds von der Abstimmung ausgenommen. `coverage` prüft FFA, 2v2, zwei reguläre Spielerplätze, die externe KI FishBot mit T2 sowie PeacemakerAI auf einer High-Oil-Karte mit ausgebauter Basis. Alle KI-Slots dieser Serien verwenden Medium. Für andere Geräte kann der Engine-Pfad mit `--engine` gesetzt werden. [Serienprogramm](../tools/run_release_suite.py) · [Szenarien](../tests/scenarios/)

Medium gleicht die Wirtschaftsbedingungen an. Die Gegner spielen mit ihrem veröffentlichten Skript. Cobra nutzt beispielsweise Abfragen der gegnerischen Einheitenlisten, und SemperFi prüft bei der Außenverteidigung auch Objekte außerhalb seiner Sicht. TRAGEDY muss für Feinddetails ihre Sichtprüfung bestehen und teilt das Eingabebudget unter allen Aufgaben. Der direkte Vergleich mit TRAGEDY-Fixed verwendet auf beiden Seiten dasselbe Sicht- und Bedienmodell. [Cobra](../research/upstream/4.7.0/data/mp/multiplay/skirmish/cobra_includes/adaption.js) · [SemperFi](../research/upstream/4.7.0/data/mp/multiplay/skirmish/semperfi_includes/build.js)
