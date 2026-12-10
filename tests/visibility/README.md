# Sichtprüfung im Originalspiel

Sechs Szenen wurden am 10. Dezember 2026 mit der unveränderten Windows-ARM64-Engine von Warzone 2100 4.7.0 auf Gamma ausgeführt. Pro Szene erzeugte ein eigenes Spielprofil vier native Speicherstände. Der Prüfer entnahm den Wahrnehmungsadapter unverändert dem eingefrorenen Archiv mit SHA-256 `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. Die Adapter-Prüfsumme ist ebenfalls im Ergebnis festgehalten. [Messwerte und Prüfsummen](results-4.7.0.json)

| Szene | Native Sicht auf das Testziel bei 2,502 / 4,702 / 6,902 / 9,102 Spielsekunden | Tatsächliche Ausgabe der KI |
|---|---|---|
| Eigener T1-Truck, gegnerischer Truck auf Nachbarkachel | 255 / 255 / 180 / 70 | An den ersten beiden Messpunkten ein identifizierter Kontakt, nach Entfernung des Zeugen keiner. |
| Eigener VTOL mit Luftabwehrbewaffnung, gegnerischer Truck | 255 / 255 / 180 / 70 | Gleicher Verlauf mit einem eigenen Luftfahrzeug als einzigem nahen Zeugen. |
| Entfernter eigener Satelliten-Uplink, gegnerischer Truck im Kameraausschnitt | 255 / 255 / 185 / 75 | Identifikation mit aktivem Uplink. Nach dessen Entfernung verfällt das Ziel-Handle. |
| Eigener Radardetektor, gegnerischer aktiver Sensor, eigenes entferntes HQ | 122 / 122 / 47 / 0 | Bei positivem Wert erschien das grobe Radarfeld. Beim letzten Messpunkt verschwand es. Zu keinem Messpunkt wurde das Ziel identifiziert. |
| Eigener gewöhnlicher Sensor, gegnerischer ECM-Störer außerhalb der direkten Nahsicht, eigenes entferntes HQ | 127 / 127 / 52 / 0 | Radarfeld an den ersten drei Messpunkten. Keine Identifikation. |

**Erinnerung an einen feindlichen Förderturm.** Der eigene Truck identifizierte den Turm bei 1 402 ms. Bei 2 502 ms bestätigte der Speicherstand die Gebäudesicht mit Wert 255. Bei 4 702 ms war der Truck fort; das gespeicherte Gebäude behielt den Wert 255, der Bot hatte jedoch kein aktuelles Ziel mehr. Bei 6 902 ms war der Turm abgebaut und die freigewordene Quelle für die KI nativ unsichtbar (Wert 0). Der Bauplatz blieb in der Erinnerung gesperrt. Erst nach Rückkehr eines eigenen Trucks bestätigte die KI das freie Öl bei 8 502 ms. Im vierten Speicherstand bei 9 102 ms betrug dessen Sichtwert 255. Das Prüfprotokoll weist die Sperre an allen 71 aufeinanderfolgenden 100-ms-Ticks vor der Freigabe nach. [Messwerte und Zeitpunkte](results-4.7.0.json)

Die Test-KI lädt die produktive Datei `observe.js`. Ein unabhängiges Regelskript setzt die Akteure, entfernt den jeweiligen Zeugen nach 5,2 Sekunden und fordert Speicherungen an. Der Prüfer gleicht jede im jeweiligen Messframe ausgegebene Kontakt-ID mit dem gespeicherten Wert für Spieler 1 ab. In den ersten fünf Szenen dient ein entfernter Gegner als Negativkontrolle. Geprüft werden außerdem die bekannte Ölposition in den drei Vollsichtszenen und der anonyme Radarkontakt in den beiden Signalszenen. Die sechste Szene vergleicht den tatsächlichen Gebäude- und Featurebestand mit der Bauplatzsperre der KI. Das veröffentlichte Mod enthält die Test-KI und das Regelskript nicht. [Probe](probe.js) · [Regelskript](referee.js) · [Prüfer](check_native.py)

**Aussagegrenze.** `visible/1` in den gespeicherten Objektdaten ist der native, einschließlich Ein- und Ausblendung fortgeschriebene Sichtwert des ersten KI-Slots. Ohne gespeicherten Eintrag ist er null. Im gewöhnlichen Spielerbild verwendet die Engine diesen Wert für die Darstellung. `seenThisTick[1]` bezeichnet den während eines einzelnen Logikschritts ermittelten Sichtwert vor dieser Fortschreibung. Die Datei enthält dafür keine unabhängige Messung. Die 24 Stichproben belegen die aufgeführten Fälle. Gelände, Blickwinkel und alle Zwischenframes wurden damit nicht erschöpfend geprüft. [Speichern des Sichtwertes](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/game.cpp#L5558-L5572) · [Berechnung und Fortschreibung](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/visibility.cpp#L758-L789) · [Sichtwert im Spielerbild](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/baseobject.cpp#L134-L145)

Mit PowerShell aus dem Repo-Stamm und dem Pfad zur gewünschten 4.7.0-Binärdatei:

```powershell
foreach ($scene in 'ground','vtol','satellite','blip','ecm','derrick') {
    python -B tests/visibility/check_native.py --engine 'C:/Pfad/zu/warzone2100.exe' --case $scene --package dist/TRAGEDY.wz
    if ($LASTEXITCODE -ne 0) { throw "Sichtprüfung fehlgeschlagen: $scene" }
}
```

Jeder Aufruf legt ein eigenes Verzeichnis unter `research/04-testing/runs` an. Es enthält die kompletten Saves, das Testpaket, die Protokolle und bei erfolgreicher Prüfung `verification.json`.
