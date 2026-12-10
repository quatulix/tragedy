# Spielstärke messen

Ein späterer TRAGEDY-Build lässt sich zuerst gegen einen bekannten Bot in einem lokalen Duell prüfen. Dazu liegen hier eine ausführbare Konfiguration, das Beobachterskript und Messwerte von zwei echten Partien mit Warzone 2100 **4.7.0**. Beide Konfigurationen verwenden die unveränderten Multiplayer-Spielregeln, Technikstufe 1, einen Start ohne Basis, mittlere Energie, feste gegnerische Teams und keine Scavenger.

## Automatische Testserien auf diesem Gerät

Für den entwickelten Bot `--bot-a tragedy.js --mod dist/TRAGEDY.wz --difficulty Medium` angeben. Der Runner prüft je Slot die konfigurierte Schwierigkeit und wertet für TRAGEDY den Bedienverlauf aus. `--scenario` lädt ein anderes lokales Szenario, `--bases` und `--tech` ändern die Startausstattung. Für eine zusätzliche Karte übernimmt `--map-file` das angegebene Kartenpaket in das isolierte Profil. [Szenarien](../../tests/scenarios/) · [Unabhängige Prüfung der Klickfenster](audit_inputs.py)

Im Drei- oder Mehrplatzszenario sitzt der neutrale Beobachter in Slot 0. Die neuen Zweiplatzszenarien verwenden eine andere, ausdrücklich markierte Versuchsanordnung. Dort läuft der identische Bot-Einstieg als lokales Skript im regulären Menschenplatz 0. Die Engine-Ausgabe muss genau diese Skriptinstanz und einen aktiven Bot im anderen Platz zeigen. Wenn der lokale Host ausscheidet, kann die Engine schon vor Aktualisierung des letzten Gegnereintrags den Endbericht schreiben. `host_eliminated` protokolliert die ausdrücklich gemeldete Niederlage des Hosts und bewahrt das native `contender` des Gegners. Es wird kein Sieg aus einem höheren Score abgeleitet.

Vom Repo-Stamm startet ein Befehl eine vollständige Serie. Der Runner findet die auf diesem Gerät vorhandene portable ARM64-Engine 4.7.0. Er öffnet für jede Partie einen eigenen Engine-Prozess mit eigenem Spielprofil. Ungerade Partien spielen die Hinrunde, gerade die Rückrunde mit vertauschten Startpositionen. Die Parallelität betrifft unabhängige Partien. [Runner](run_matches.py) · [Szenario](gamma-stock.json)

```powershell
python research/04-testing/run_matches.py --games 4 --jobs 4
```

Auf diesem Gerät liegt die Engine unter `C:\dev\MostlyHarmless_WarzoneAI\.wz\game\4.7.0-arm64\bin\warzone2100.exe`. Bei einem Umzug kann man `--engine "…\bin\warzone2100.exe"` oder die Umgebungsvariable `WZ2100_BIN` verwenden. Der Runner benötigt Python ab 3.9 und verwendet die Standardbibliothek.

Für einen eigenen Gegner erwartet `--bot-a` oder `--bot-b` das Feld `AI.js` des Bot-Deskriptors. Mit `--mod` übernimmt der Runner das zugehörige `.wz`- oder `.zip`-Paket in die isolierten Profile. Für einen späteren TRAGEDY-Build lässt sich derselbe Aufruf mit dessen Paket und Skriptnamen verwenden. Beispiel mit dem archivierten PeacemakerAI:

```powershell
python research/04-testing/run_matches.py --games 2 --jobs 2 --bot-a PeacemakerAI.js --mod research/03-gegner/pakete/peacemaker-v0.14/PeacemakerAI.wz
```

Jede Serie legt ihr Ergebnis in einem neuen Ordner unter `research/04-testing/runs/` ab und gibt den Pfad aus. `summary.json` enthält Engine- und Pakethashes, Resultate je Partie, Spielzeit, Echtzeit und Gesamtdurchsatz. Unter `game-001/` usw. bleiben Szenario, Logs, Replay und Einzelresultat liegen. Die Rohprofile sind von Git ausgenommen. Mit `--output` lässt sich ein anderes Ziel wählen.

Der Runner gleicht die Spielparameter, Bot-Slots, Startpositionen und geladenen Skriptinstanzen mit dem Auftrag ab. Er prüft das Headless-Backend, den nativen Endbericht und bekannte JavaScript-Fehlermeldungen. Die Bauzahlen beider Bots stehen im Ergebnis. Die Spielzeitgrenze liegt bei 30 simulierten Minuten. `game_timeout` kennzeichnet deren Erreichen. Ein Engine-Absturz, ein Validierungsfehler oder das Echtzeitlimit von standardmäßig 180 Sekunden pro Prozess führen zu einem Fehlerstatus und Exitcode 1 für die Serie. Das Echtzeitlimit lässt sich mit `--wall-timeout` setzen.

**Was die Beschleunigung verändert.** Im Live-Autogame setzt 4.7.0 den nominellen Zeitfaktor auf 500. Die Engine verarbeitet weiterhin zehn Logikschritte pro Spielsekunde und bedient Skripttimer nach Spielzeit. Wie schnell sie eine Partie auf diesem Gerät abschließt, hängt von Spielverlauf, Systemlast und Parallelität ab. Identische Eingaben garantieren keine identischen Gewinner. NullBot verwendet unter bestimmten Teameinstellungen sogar die aktuelle Uhrzeit bei der Persönlichkeitswahl. [Autogame im Release-Quelltext](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/src/levels.cpp#L1322-L1335) · [Logiktakt](https://github.com/Warzone2100/warzone2100/blob/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392/lib/gamelib/gtime.h#L33-L38) · [NullBots Initialisierung](../upstream/4.7.0/data/mp/multiplay/skirmish/nb_includes/_events.js)

### Gemessener Durchsatz auf diesem Gerät

Am 10. Dezember 2026 liefen drei Serien nacheinander, jeweils vier vollständige Gamma-Duelle mit Cobra und NullBot auf Hard. Alle zwölf Endberichte zeigten beide erwarteten Skriptinstanzen und auf jeder Seite gebaute Droiden. Die protokollierten Prozesslaufzeiten bestätigen, dass tatsächlich ein, zwei bzw. vier Spiele gleichzeitig liefen. Die Echtzeit umfasst Start, Simulation, Ergebnisprüfung und Prozessende der Serie.

| Parallel laufende Spiele | Spielzeit der vier Duelle zusammen | Echtzeit der Serie | Spielsekunden pro Echtzeitsekunde |
|---:|---:|---:|---:|
| 1 | 50 min 12 s | 37,89 s | 79,5 |
| 2 | 53 min 39 s | 22,29 s | 144,4 |
| 4 | 44 min 18 s | 10,81 s | 245,9 |

Die Partielängen schwanken. Für den Vergleich zählt daher die Summe der simulierten Spielsekunden geteilt durch die verstrichene Echtzeit. Vier Prozesse lieferten in dieser Stichprobe rund 3,1-mal so viel Spielzeit pro Minute wie ein Prozess. Vier gleichzeitig laufende Duelle sind die Voreinstellung. Für weniger Last lässt sich `--jobs 1` oder `--jobs 2` wählen. Die Messung gilt für diese Karte, Gegner und Gerätesituation.

## Ein Duell lokal starten

Die drei Startpositionen auf **Gamma** haben unterschiedliche Rollen. In Position 0 sitzt der lokale Host. [observer.js](observer.js) macht ihn zu Spielbeginn zum Zuschauer. Die beiden gewerteten Plätze gehören Cobra und NullBot. Beide bekommen vom Spiel eine reguläre KI-Instanz mit Schwierigkeitsgrad Hard. Das zusätzliche Skript läuft nur im Testaufbau. Es verändert die beiden Bot-Skripte nicht. [Konfiguration](gamma-stock.json) · [Laden der Spielregeln und KI-Skripte](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/multiint.cpp) · [Umwandlung zum Zuschauer](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/multiplay.cpp)

**Windows mit PowerShell.** Vom Repo-Stamm aus starten. Für eine portable Installation die erste Zeile durch die Zuweisung des vollständigen Pfads zu `bin\warzone2100.exe` ersetzen.

```powershell
$wz = (Get-Command warzone2100.exe -ErrorAction Stop).Source
$run = Join-Path ([System.IO.Path]::GetTempPath()) ("tragedy-wz-" + [guid]::NewGuid().ToString("N"))
$tests = New-Item -ItemType Directory -Path (Join-Path $run 'tests')
Copy-Item -LiteralPath 'research/04-testing/gamma-stock.json','research/04-testing/observer.js' -Destination $tests.FullName
$options = @(
    ('--configdir="{0}"' -f $run)
    '--skirmish=gamma-stock.json'
    '--headless'
    '--autogame'
    '--nosound'
    '--gametimelimit=30'
    '--gamelog-output=log'
    '--gamelog-outputkey=playerindex'
    '--gamelog-frameinterval=30'
)
$game = Start-Process -FilePath $wz -ArgumentList $options -WindowStyle Hidden -PassThru -Wait
$run
$game.ExitCode
```

**Linux.** Dieselben Spieloptionen und Dateien sind plattformunabhängig. Der Aufruf oben wurde mit Windows ARM64 getestet.

```sh
profile=$(mktemp -d)
mkdir "$profile/tests"
cp research/04-testing/gamma-stock.json research/04-testing/observer.js "$profile/tests/"
warzone2100 --configdir="$profile" --skirmish=gamma-stock.json --autogame --headless \
  --nosound --gametimelimit=30 --gamelog-output=log --gamelog-outputkey=playerindex \
  --gamelog-frameinterval=30
```

Für TRAGEDY einen der Bot-Einträge unter `player_1` oder `player_2` auf dessen installiertes KI-Skript ändern. Groß-/Kleinschreibung und `AI.js` aus seinem Deskriptor beachten, etwa `Cobra.js`. Alle übrigen Spielparameter beibehalten. Für die Rückrunde nur die beiden `position`-Werte tauschen. Der Parameter `--gametimelimit` zählt Spielminuten. In 4.7.0 ergibt ein positiver Wert unter 30 effektiv 30 Minuten, 0 bedeutet unbegrenzt. Einen separaten Prozess-Watchdog in Echtzeit vorsehen und einen dadurch beendeten Lauf als technischen Abbruch erfassen. [Optionen](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/clparse.cpp) · [Mindestwert](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/warzoneconfig.h) · [Anwendung des Mindestwerts](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/warzoneconfig.cpp)

## Was tatsächlich gemessen wurde

| Paar auf Gamma | Cobra / NullBot auf Position | Sieger | Spielzeit | Gebaute Droiden, Cobra / NullBot | Zwischenberichte |
|---|---|---|---:|---:|---:|
| [Hinspiel](gamma-ab.json) | 1 / 2 | Cobra | 14:18 | 80 / 55 | 29 |
| [Rückspiel](gamma-ba.json) | 2 / 1 | Cobra | 12:18 | 57 / 38 | 25 |

Die Messdateien sind Auszüge aus den Spielprotokollen vom 10.12.2026. Sie enthalten Startwerte und Stichproben bei fünf und zehn Spielminuten, den Endzustand, die Zahl der Forschungsereignisse und SHA-256-Werte der Eingaben und Rohdateien. `configSHA256` im Rückspiel bezieht sich auf die im temporären Profil mit vertauschten Positionen neu serialisierte JSON-Datei. Der [native Endbericht des Hinspiels](gamma-ab-endbericht.json) enthält alle gemeldeten Felder und die vollständige Liste der 52 Forschungsereignisse. Beim Export wurden nur die drei Felder `playerData[].publicKey` entfernt und die JSON-Einrückung vereinheitlicht. Das Windows-ARM64-Releasearchiv hatte den offiziellen SHA-256-Wert `d83027595e4d35ca4a494d712559c80b0698c56a921df5c06b4ad3dcb928c195`. Die zwei Spiele prüfen Start, beidseitige Aktivität und Auswertung für genau dieses Szenario. [Release 4.7.0](https://github.com/Warzone2100/warzone2100/releases/tag/4.7.0)

**Warum der Zuschauer einen eigenen Platz hat.** Bei einem Kontrolllauf auf `Sk-HighGround` mit Cobra in `player_0` und NullBot in `player_1` nannte der Endbericht beide Skripte und das Spiel endete mit Exitcode 0. Das Engine-Log zeigte jedoch nur die Instanz von NullBot. Slot 0 hatte Schwierigkeit −2 und baute keinen Droiden. Das passt zum Ladepfad für Offline-Host und Autogame in 4.7.0. Im obigen Aufbau lassen sich beide Instanzen, die Schwierigkeitswerte und die Produktion nachweisen. Der Beobachter kann im Bericht einen voreingestellten KI-Namen und einen leeren `usertype` haben. Für die Wertung zählen ausschließlich die vereinbarten aktiven Slots. [Offline-Host](https://github.com/Warzone2100/warzone2100/blob/4.7.0/lib/netplay/netplay.cpp) · [Skriptladung](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/multiint.cpp) · [Autogame-Initialisierung](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/levels.cpp)

## Protokolle lesen und Ergebnisse prüfen

Im Profil stehen die Diagnoseausgaben unter `logs/WZlog-*.txt`, die maschinenlesbaren Messungen unter `logs/gamelog_*.log`. Die Spielhistorie kapselt jeden JSON-Datensatz in Textmarken. `__REPORT__…__ENDREPORT__` enthält einen Zwischenstand. `__REPORTextended__…__ENDREPORTextended__` enthält den Endstand. Laufende Zwischenberichte werden nur bei aktiviertem Ausgabeweg und lokalem Zuschauer ausgegeben. Für Feldnamen und Reihenfolge die Standardbenennung sowie `playerindex` festlegen. [GameStoryLogger](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/gamehistorylogger.cpp)

```powershell
$log = Get-ChildItem -LiteralPath (Join-Path $run 'logs') -Filter 'gamelog_*.log' | Select-Object -First 1
$last = Get-Content -LiteralPath $log.FullName | Select-String '^__REPORTextended__(.+)__ENDREPORTextended__$' | Select-Object -Last 1
if (!$last) { throw 'Endbericht fehlt.' }
$end = $last.Matches[0].Groups[1].Value | ConvertFrom-Json
$end.game
$end.playerData | Where-Object { $_.index -in 1, 2 } | Select-Object index, position, ai, usertype, droidsBuilt, oilRigs
```

| Frage | Wert und Prüfung |
|---|---|
| Lief das geplante Spiel? | `JSONversion` war 12. `game.version`, `mapName`, `multiTechLevel`, `powerType`, `scavengers`, `baseType`, `mods` und `gameLimit` mit dem Versuchsplan vergleichen. `bases: 1` erscheint als `baseType: 0`. Bei einem fehlenden `mapHash` die Release- oder Kartendatei selbst identifizieren. |
| Haben beide Gegner gespielt? | Pro aktivem Slot `index`, `position`, `team`, `ai.scriptName` und `ai.difficulty` abgleichen. Für diesen Referenzlauf sind beide Hard-Werte 3. Bot-Aktivität über Bau, Forschung oder Kampf prüfen. Skriptladefehler, JS-Ausnahmen, unerwartete Spieler und ungeklärte Passivität zur Diagnose markieren. |
| Was ist das Ergebnis? | `game.timeout` und `game.cheated` vor der Wertung prüfen. Bei regulärem 1v1 muss es einen `winner` und einen `loser` geben. Ein fehlender Endbericht, widersprüchliche Zustände, ein Absturz oder externer Abbruch sind eigene Fehlerkategorien. Einen Timeout vor der Serie entweder als Remis definieren oder separat ausweisen. |
| Wann geriet die KI ins Hintertreffen? | `gameTime` und `researchComplete[].time` stehen in Millisekunden. In den Zwischenständen `oilRigs`, `power`, `droidsBuilt`, `droids`, `structs`, `recentPowerLost` und `recentPowerWon` verfolgen. `oilRigs` zählt vorhandene Extraktoren. Daraus allein folgt keine tatsächliche Energieproduktion. |
| Welche Forschung fehlte? | Die Ereignisse unter `researchComplete[]` enthalten `name`, `player`, `struct` und `time`. Mit der erwarteten Themen-ID und der Gegnerstrategie abgleichen. Die pro Spieler ausgegebene Zahl `playerData[].researchComplete` kann bereits gewährte Themen mitzählen. |

Die Siegbedingungen bewerten Teams. Ein Team ohne Fabrik und ohne Droiden scheidet aus. Weitere Fälle betreffen ausschließlich Bau-Droiden ohne erreichbares Öl. Ein zerstörtes HQ oder ein höherer Score reicht als Beleg für den Sieger nicht aus. [Endbedingungen](https://github.com/Warzone2100/warzone2100/blob/4.7.0/data/mp/multiplay/script/rules/endconditions.js) · [Protokollfelder](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/gamehistorylogger.cpp)

**Replay-Grenze dieses Aufbaus.** Die [Originalaufnahme des Hinspiels](gamma-ab.wzrp) ist eine 166.809 Byte große Diagnoseprobe aus `replay/skirmish/`. Ihr Format-3-Header enthält die Spielparameter, `randSeed` 31946 und ausschließlich Standardspielernamen bzw. Bot-Namen. Das frische temporäre Profil generierte eine eigene öffentliche Spielidentität. Beim erneuten Laden in einem frischen Profil meldete 4.7.0 CRC-Synchronisationsfehler. Der Offline-Aufbau lädt `observer.js` über `scripts.extra` der Testdatei. Vor einer taktischen Replay-Analyse vollständige Wiedergabe ohne Synchronisationsfehler und Übereinstimmung mit dem Endbericht prüfen. Für die zwei dokumentierten Läufe dienen die zur Laufzeit geschriebenen Spielberichte als Nachweis. Die allgemeine Wiedergabeoption lautet `--loadreplay=DATEINAME.wzrp` relativ zum Replay-Verzeichnis. [Replay-Ladepfad](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/clparse.cpp) · [Replay-Aufzeichnung](https://github.com/Warzone2100/warzone2100/blob/4.7.0/lib/netplay/netreplay.cpp)

### Verifiziertes Replay zur Taktikanalyse

Für eine visuelle Nachbesprechung eignet sich die [Stock-Aufnahme auf Gamma](gamma-stock-sync.wzrp) mit ihrem [Endbericht](gamma-stock-sync-endbericht.json). Diese zusätzliche Partie lief ohne `scripts.extra`. Der inaktive lokale Host in Slot 0 stand im Team von Cobra (Slot 1), gegenüber spielte NullBot (Slot 2). Der Host baute null Droiden. Durch den belegten Platz und die Teamzuordnung gehört die Partie in die Taktiksammlung. Für einen fairen 1v1-Leistungsvergleich gelten die beiden Läufe mit neutralem Zuschauer oben.

Die Aufnahme in das Unterverzeichnis `replay/skirmish/` eines frischen 4.7.0-Profils kopieren. Sie kann über die Replay-Auswahl oder `--loadreplay=gamma-stock-sync.wzrp` geladen werden. Die erneute Headless-Wiedergabe mit 4.7.0 ergab denselben Endzeitpunkt (693.002 ms), dieselben Teamresultate und dieselbe Produktion (0, 53 und 20 Droiden für die Slots 0, 1 und 2). Das Engine-Log meldete keine CRC-Abweichung. Unveränderte Originaldatei mit 127.686 Byte und SHA-256 `eeddec8140550b00cc101de07a86122233a183c3beb97847ebc971a3ed8ee497`. Der Endbericht enthält alle Felder bis auf die öffentlichen Spielerschlüssel.

## Testfelder für die spätere KI

| Frage | Versuchsaufbau | Aussagekräftige Messgröße |
|---|---|---|
| Überlebt die Eröffnung Druck? | Auf Gamma und einer zweiten Karte pro Startseite ein aggressives Bot-Profil spielen. | Zeit bis zur ersten mobilen Verteidigung, erste Extraktoren, verlorene Bau-Droiden aus eigener Telemetrie |
| Reagiert die Forschung rechtzeitig? | Gegen einen Gegner mit früher Luftwaffe und einen mit Bodenfokus testen. | Abstand in Spielzeit zwischen erster Sichtung und passender Technologie, Produktion und Überleben nach dem Angriff |
| Erreicht die Expansion ihre Ziele? | `Gamma`, `Monocot` und zusätzliche Karten mit unterschiedlicher Anbindung vermessen. Freie Positionen und Zahl aktiver Bots dokumentieren. | Extraktoren pro Minute, gescheiterte Bauaufträge, Wartezeit von Bau-Droiden |
| Gewinnt die neue Entscheidungspolitik? | Alten Build und Kandidaten auf gleich konfigurierten Positionen gegen dieselben Gegner testen. Eine dritte Karte und einen Gegner bis zur Auswahl zurückhalten. | Siege, Niederlagen, Timeouts und technische Fehler je Karte/Gegner. Änderungen etwa an Scout- oder Reparaturlogik einzeln prüfen. |
| Funktionieren Teams und große Karten? | `Sk-MizaMaze` hat acht Plätze. Gesonderte Team-/FFA-Serie mit expliziter Sitzordnung, Bündnissen und Forschungsfreigabe. | Sieg je Team, Lebensdauer jedes Mitglieds, Zeitpunkt der ersten wirksamen Hilfe |

**Kartenauswahl.** `Gamma` und `Monocot` haben drei Plätze. `Sk-Rush`, `Sk-Mountain` und `Sk-FishNets` haben vier. `Sk-HighGround` hat zwei und braucht für ein faires 1v1 einen Aufbau mit getrenntem Host. Die drei Plätze des Offline-Beispiels lassen sich dort nicht abbilden. Für echte Zweiplatzkarten und Sitzungen mit menschlichen Spielern beschreibt Upstream `--autohost=<datei>` unter `autohost/` mit `spectatorHost: true`, `--headless`, `--gameport` und `--startplayers`. Dieser Mehrspielerpfad ist hier anhand des Quellstands dokumentiert. Die ausgeführten Kontrollspiele nutzten den Offline-Pfad. [Kartenkennungen](https://github.com/Warzone2100/warzone2100/blob/4.7.0/data/mp/addon.lev) · [Autohost-Konfiguration](../upstream/4.7.0/doc/hosting/AutohostConfig.md) · [Dedicated Host](https://github.com/Warzone2100/warzone2100/blob/4.7.0/doc/hosting/DedicatedHost.md) · [Originaltest HighGround](../upstream/4.7.0/data/mp/tests/highground.json) · [Originaltest MizaMaze](../upstream/4.7.0/data/mp/tests/miza.json)

**Fairness.** Die Standardregeln setzen auf mittlerer Energie Easy auf 75 %, Hard auf 160 % und Insane auf 215 % Energiemodifikator. Eine Medium-Serie mit denselben Ressourcen hilft, strategische Verbesserungen zuzuordnen. Einen Vergleich gegen einen Hard-/Insane-Gegner mit Bonus als gesonderten Härtetest ausweisen. Die Kenntnis unsichtbarer Objekte hängt zusätzlich von den Bot-Abfragen ab. Welche Informationen TRAGEDY nutzen darf, separat von den Engine-Boni festlegen. Eine gute Testszene versteckt gegnerische Luftproduktion hinter Sichtgrenzen und prüft, wann die KI tatsächlich eine Beobachtung erhält. Der Wert `game.cheated` erfasst diese Informationsregel nicht verlässlich. [Energieregeln](https://github.com/Warzone2100/warzone2100/blob/4.7.0/data/mp/multiplay/script/rules/setup/powermodifier.js) · [Sichtfilter der Skriptschnittstelle](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/wzapi.cpp)

**Serienplanung.** Vor dem ersten Vergleich Gegner-Build, Engine-Version, Schwierigkeitsgrad, Mod-Hashes, Startparameter, Positionspaare und Wertung festschreiben. Ein kleines Pilotlos deckt defekte Konfigurationen auf. Danach die Zahl der Wiederholungen und die Bewertungsregel vorab wählen. Jeden geplanten Lauf mit Lauf-ID und Paar-ID erfassen, auch Abstürze. Gleiche Karte und Startpositionen garantieren keinen identischen Zufallsverlauf. Der geprüfte 4.7.0-Parser bietet keinen allgemeinen `--seed`-Parameter. [CLI-Parser](https://github.com/Warzone2100/warzone2100/blob/4.7.0/src/clparse.cpp)

Gewinnquote, Fallzahl und Unsicherheit pro Gegner und Kartentyp berichten. Für unabhängige binäre Spiele eignet sich ein Wilson-Intervall. Bei gepaarten Kandidat-/Vorgänger-Versuchen die gemeinsamen Szenarien bei der Auswertung erhalten und für ein binäres Ergebnis z. B. die diskordanten Paare per McNemar-Verfahren untersuchen. Nicht gewertete Fälle und eine vorab definierte Timeout-Wertung sichtbar machen. Ein Regressionstest darf auch bei unveränderter Gesamtquote anschlagen, wenn die KI auf einer wichtigen Karte wiederholt keine Fabrik baut. [NIST zu Proportionsintervallen](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) · [Fagerland et al. zu gepaarten binären Ergebnissen](https://pubmed.ncbi.nlm.nih.gov/24648355/)
