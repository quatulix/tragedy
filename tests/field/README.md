# Funktionstests im Spiel

Diese vier Szenarien laufen in Warzone 2100 **4.7.0** auf der Karte Gamma. Ein Testprofil bekommt eine eigene lokale Kopie der Produktionsquellen. Slot 1 lädt den unveränderten TRAGEDY-Einstieg. Ein zusätzlicher Timer protokolliert ausschließlich bereits vorhandenen Zustand der KI. In Slot 0 richtet ein unabhängiges Skript die Ausgangslage ein und liest während der Partie den tatsächlichen Engine-Zustand. Es gibt keine Nachrichten oder Funktionsaufrufe vom Prüfer an die KI. Slot 2 verwendet ein leeres KI-Skript. Bei den archivierten Läufen stammen die Skriptbytes direkt aus dem freigegebenen [Spielpaket](../../dist/TRAGEDY.wz). Der Test fügt die Instrumentierung ausschließlich im temporären Profil hinzu. [Teststarter](check_native.py) · [Szenarien und unabhängige Messung](referee.js) · [Beobachtung des Planers](telemetry.js)

| Szenario | Geprüfte Verhaltenskette |
|---|---|
| [Reparatur und VTOL-Pad](service.json) | Einmalig auf 30 % bzw. 40 % verwundete Fahrzeuge erhalten einen bezahlten Reparatur- bzw. Padbefehl. Der Prüfer erkennt die nativen Aufträge RTR und REARM, Positionsänderungen und den selbsttätigen Anstieg der Hülle auf mindestens 85 % an der Anlage. Anschließend erhalten beide einen neuen Feldauftrag und verlassen den Anlagenbereich. Beim Bodendroiden prüft der Test mindestens drei Sekunden stabile Erholung. Das VTOL startet mit voller Munition. Geprüft werden das gezielte Anfliegen des Pads und die Reparatur des verletzten Flugzeugs. |
| [Zeitlich koordinierte Gruppenbewegung](coordination.json) | Drei Rad- und drei Schwebedroiden mit MG sollen zur selben gegnerischen Fabrik. Ein fertiger eigener Uplink ermöglicht den regulären Sichtnachweis im Kamerabereich. Jede Gruppe muss ihren bezahlten Anmarsch innerhalb von zwei Spielsekunden **nach ihrer eigenen** geplanten Startzeit beginnen. Der Test erzeugt gezielt eine vorübergehende Unterbrechung der Sicht. Beide Gruppen müssen danach dasselbe aktuelle Objekt angreifen. Die unabhängige Beobachtung prüft den nativen Angriffsauftrag aller sechs Droiden, tatsächlich abgegebene Schüsse beider Gruppen und Schaden an der Zielfabrik. |
| [Sichtbare Änderung des Gegnerprofils](air-profile.json) | Nach zwölf Spielsekunden setzt der Prüfer zwei gegnerische VTOLs und ein Pad in den Sichtbereich. Die KI meldet die drei erkannten Klassen, ihr protokollierter Bedarf an Flugabwehr steigt von 0 auf einen positiven Wert und das Luftprofil wird erst anschließend aktiv. Der Fall unterscheidet den unmittelbaren Bedarf vom verzögerten Profilwechsel. |
| [Notwirtschaft mit einer Cyborgfabrik](recovery.json) | Auf T3 bleibt genau eine fertige Cyborgfabrik mit der verfügbaren Standardvorlage `Cyb-ComEng`. Die zwei entfernten Starttrucks müssen in den nachfolgenden nativen Stichproben verschwunden sein. Der Test verknüpft den bezahlten Fabrikauftrag, das native Geburtsereignis, den Bauauftrag und das fertiggestellte Gebäude über genau diesen Engineer und die gewählte Kachel. |

Beim Koordinationstest stammen die Starttermine aus dem Planer. Die tatsächlichen Bewegungs- und Angriffsbefehle stammen aus erfolgreichen `TRGEST`-Einträgen und dem Auftragsjournal für dieselbe Auswahl. Der unabhängige Prüfer erfasst alle 500 Spielmillisekunden Position, Hülle und nativen Auftrag sowie den von der Engine gemeldeten letzten Schusszeitpunkt. Geplante Startzeit, bezahlte Ausgabe, Eintreffen in MG-Reichweite und erster Schuss sind getrennte Messgrößen. Eine frühere Fassung ließ nach Kameraverlust die nahe Gruppe über den Scout-Fallback vor ihrem Termin losfahren. Der Test beanstandet eine solche Ausgabe auch dann, wenn der neue Ortsbefehl keine Objekt-ID mehr trägt.

Die vier JSON-Dateien enthalten Messungen echter Partien und eine SHA-256-Kennung für den jeweils geladenen Produktionsquellbaum. Bei der Koordination ist in Zahlenpaaren die entfernte Gruppe zuerst aufgeführt. Die Testabnahme verlangt zeitgerechte Anmärsche. Wie eng beide Gruppen tatsächlich feuern, ist als beobachtete Differenz ausgewiesen. Diese Szenarien messen einzelne Fähigkeiten und ergeben keine Turnierwertung.

## Messung am freigegebenen Paket

Alle vier Szenarien bestanden mit der Paket-Prüfsumme `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. Die Zeiten sind Spielsekunden ab Start der jeweiligen Partie.

| Beobachtung | Messergebnis |
|---|---|
| Bodendroid / VTOL | Reparatur- bzw. Padbefehl nach 0,202 / 0,502 s. Der Prüfer maß mindestens 85 % Hülle nach 5,102 / 14,102 s. Der nächste Feldauftrag folgte nach 9,402 / 14,402 s. |
| Entfernte / nahe Gruppe | Abmarsch vorgesehen bei 4,102 / 8,862 s, tatsächlich befohlen bei 4,902 / 9,302 s. Der erste MG-Schuss fiel bei 16,003 / 11,403 s. Die reale Schussdifferenz betrug 4,600 s. |
| Luftprofil | Zwei VTOLs und ihr Pad waren bei 13,402 s erkannt. Der nächste Bedarfsbericht um 15,102 s meldete Flugabwehrbedarf 1 gegenüber 0 zu Beginn. Das Luftprofil wurde bei 30,202 s aktiv. |
| Notwirtschaft | Ab 0,602 s ohne Konstrukteure und mit 1.300 Startenergie. Produktionsauftrag für den Engineer bei 14,502 s, Fertigstellung bei 24,202 s. Bei 24,602 s erhielt er den Auftrag für die Fahrzeugfabrik auf (10,16), bei 25,102 s war der native Bauauftrag sichtbar. Bei 76,702 s meldete die Engine die Fertigstellung durch denselben Engineer. |

## Ausführen

Mit Python 3.9 oder neuer und dem vollständigen Pfad zur Warzone-2100-Programmdatei vom Repo-Stamm starten. Unter Windows steht alternativ `py -3` zur Verfügung.

```sh
python tests/field/check_native.py --engine /pfad/zu/warzone2100 --package dist/TRAGEDY.wz --case service
python tests/field/check_native.py --engine /pfad/zu/warzone2100 --package dist/TRAGEDY.wz --case coordination
python tests/field/check_native.py --engine /pfad/zu/warzone2100 --package dist/TRAGEDY.wz --case air-profile
python tests/field/check_native.py --engine /pfad/zu/warzone2100 --package dist/TRAGEDY.wz --case recovery
```

Ohne `--package` lädt der Test die aktuellen Quelldateien unter `multiplay/skirmish/`. Jeder Aufruf erzeugt ein eigenes temporäres Offline-Profil. Der Standardlauf gibt die geprüften Zahlen als JSON aus. Mit `--output datei.json` lassen sie sich speichern. `--work ordner` behält ein frisches Unterverzeichnis mit den vollständigen Engine-, Bot- und Prüferprotokollen zur Diagnose. Ein fehlerhafter Test beendet den Prozess mit einem Fehlercode.
