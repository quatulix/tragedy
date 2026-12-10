# Radaraufklärung in der Originalengine

Zwei lokale Gamma-Partien prüfen denselben stationären gegnerischen Sensordroiden auf Feld (22, 18). Slot 1 besitzt ein weit entferntes HQ für die Minikarte und einen Radardetektor. Sobald die anonyme 4×4-Radarzelle über fünf Spielsekunden bekannt ist, stehen ein gesunder mobiler Scout und ein anderer gesunder Verteidiger bei der Heimatbasis zur Verfügung. Beim Zuteilen der Mission weist die Engine den Sender in beiden Szenen noch als teilweise sichtbar aus. Die virtuelle Kamera der KI hat bis dahin kein optisches Ticket für ihn geliefert. [Geprüfte Ergebnisse und Prüfsummen](results-4.7.0.json)

| Szene | Tatsächlich ausgeführte Eingaben und beobachtete Folge |
|---|---|
| Flugfähiger Scout | Die KI teilt den VTOL bei 8,602 s zu und bezahlt den Marschbefehl bei 8,902 s. Der unabhängige Beobachter misst Bewegung unter dem nativen MOVE-Auftrag. Halt und Kamera werden bei 13,302 s und 13,602 s bezahlt. Bei 14,502 s liefert genau dieser Scout das erste Ticket für das richtige Objekt. Bei 15,102 s schließt die KI ihre Mission mit `optical-contact` ab. |
| Festgefahrener Bodenscout | Derselbe Radarpunkt führt bei 8,802 s zu einem angenommenen Marschbefehl für einen gesunden Sensorwagen. Der Wagen verlässt sein Startfeld bis zum Abbruch nicht. Der ursprüngliche Sender bleibt auf dem Feld und der native Radarkontakt besteht durchgehend. Bei 18,602 s schließt die KI mit `blocked` ab. Es gab bis dahin kein optisches Ticket. |

Die genauen Zeiten stammen aus dem archivierten Lauf. Eine Wiederholung beider Szenen in frischen Profilen ergab einen bytegleichen kompakten Bericht. Der Test wertet Ereignisreihenfolge, Sichtstatus, tatsächliche Bewegung, Zeugenzuordnung und die Mindestdauer der Kamerabeobachtung aus. Die Ursache des ausbleibenden Fahrfortschritts ist offen. Der Test prüft hier die Reaktion auf einen angenommenen Auftrag ohne beobachtbare Bewegung.

## Ausführen

Vom Repo-Stamm mit Python und der lokalen Warzone-2100-Engine 4.7.0 starten. Die beiden kurz laufenden Instanzen werden nacheinander ausgeführt.

```powershell
python tests/recon_field/check_native.py --engine 'C:\dev\MostlyHarmless_WarzoneAI\.wz\game\4.7.0-arm64\bin\warzone2100.exe' --package dist/TRAGEDY.wz
```

Ohne Zusatzoptionen werden die Profile nach der Prüfung freigegeben. `--work tests/recon_field/runs` behält die privaten Rohprofile, `--output DATEI` schreibt den erfolgreich geprüften kompakten JSON-Bericht. [Teststarter und Auswertung](check_native.py)

## Nachweise

- Slot 0 richtet ausschließlich die Spielsituation ein, liest den echten Zustand und beendet die Szene. Für den lebenden, ortsfesten Sensordroiden liefert `enumBlips(1)` eine Position genau bei positivem Sichtwert unter 255. `enumDroid(2, DROID_ANY, 1)` weist zugleich einen positiven Sichtwert nach. Für denselben weiterhin vorhandenen Sensor bedeutet ein Ende des nativen Blips bei weiter positivem Sichtwert volle Sicht. Die Aufzeichnung vergleicht diesen Befund an der optischen Identifikation mit dem Ticket. Die Radardarstellung wird über ihre nativen Eingangsdaten geprüft. [Referenzbeobachter](referee.js) · [4.7.0-Implementierung von enumBlips und enumDroid](../../research/upstream/4.7.0/src/wzapi.cpp)
- Slot 1 lädt die veröffentlichten Produktionsdateien aus dem angegebenen Archiv bytegleich. Die ergänzende Testdatei protokolliert ausschließlich die bereits vorhandenen Ansichten aus dem KI-Kontext. Der Sicht-Audit-Hook schreibt den Zeitpunkt der Freigabe und den eigenen Zeugen ins Journal. Die Auswertung verbindet diese Daten erst nach dem Prozessende mit den Referenzdaten. [Testeinstieg](telemetry.js) · [Sicht-Audit](../sight_log.js)
- Der Vergleich hält die Kennung des Scouts, die abweichende Kennung der Heimreserve, deren tatsächliche Position und den Gesundheitszustand fest. Alle für die Mission bezahlten Gesten müssen dem Scout gehören. Das gewöhnliche Eingabeaudit überprüft den vollständigen KI-Lauf beider Szenen. [Gestenaudit](../../research/04-testing/audit_inputs.py)
