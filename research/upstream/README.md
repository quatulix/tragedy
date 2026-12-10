# Originalmaterial aus Warzone 2100

Der Ordner `4.7.0/` enthält 195 unveränderte Dateien aus dem stabilen Release vom 7. April 2026. Am 10. Dezember 2026 zeigte GitHub diesen Release als „Latest“. Der annotierte Tag `4.7.0` verweist auf Commit `7d3d8e51a61ceee89e6bf672a41337e1a9cd7392`. Die relativen Pfade unter `4.7.0/` entsprechen dem Projektbaum. [Release](https://github.com/Warzone2100/warzone2100/releases/tag/4.7.0) · [Unveränderlicher Quellstand](https://github.com/Warzone2100/warzone2100/tree/7d3d8e51a61ceee89e6bf672a41337e1a9cd7392) · [Änderungen in 4.7](https://wz2100.net/news/version-4-7-0/)

| Gesuchte Information | Lokaler Einstieg |
|---|---|
| Skirmish-Laufzeit, Ereignisse und Objektfelder | [Scripting](4.7.0/doc/Scripting.md), [Funktionen](4.7.0/doc/js-functions.md), [Ereignisse](4.7.0/doc/js-events.md), [Objekte](4.7.0/doc/js-objects.md), [globale Werte](4.7.0/doc/js-globals.md), [Engine-Bindings](4.7.0/src/wzapi.cpp) |
| Eröffnungen, Produktionspläne und Entscheidungen der mitgelieferten Gegner | [Alle Stock-Skripte, Deskriptoren und Includes](4.7.0/data/mp/multiplay/skirmish/) |
| Zahlen und Freischaltungen des MP-Regelsatzes | [Mehrspieler-Stats](4.7.0/data/mp/stats/), [MP-Ladeliste](4.7.0/data/mp/wrf/stats.wrf), [gemeinsame Gelände- und Feature-Daten](4.7.0/data/base/stats/) |
| Startbedingungen, Schwierigkeitsboni, Sieg | [Regelskripte](4.7.0/data/mp/multiplay/script/rules/), [Original- und Ultimate-Scavenger](4.7.0/data/mp/multiplay/script/scavengers/) |
| Wo schlägt eine bestimmte Entscheidung im Spiel durch? | [Power](4.7.0/src/power.cpp), [Forschung](4.7.0/src/research.cpp), [Kampf](4.7.0/src/combat.cpp), [Projektilschaden](4.7.0/src/projectile.cpp), [Einlesen der Stats](4.7.0/src/stats.cpp) |
| Referenzkarten und Startpositionen | [Levelnamen und Varianten](4.7.0/data/mp/addon.lev), [Objektdateien und Generatorskripte von zehn Karten](4.7.0/data/mp/multiplay/maps/) |
| Spieltests und Ergebnisformate | [Drei Original-Testkonfigurationen](4.7.0/data/mp/tests/), [Autohost-Format](4.7.0/doc/hosting/AutohostConfig.md), [Command Interface](4.7.0/doc/CmdInterface.md), [Ergebnislogger](4.7.0/src/gamehistorylogger.cpp), [Kommandozeilenparser](4.7.0/src/clparse.cpp) |
| Funktionsweise aus Spielersicht | [Quick Start Guide, Textfassung](4.7.0/doc/quickstartguide.asciidoc) |

## Herkunft und Integrität prüfen

Beim Abruf wurde jede Datei gegen die Git-Blob-ID im Baum des oben genannten Commits geprüft. Für die spätere Offline-Kontrolle enthält `SHA256SUMS` den SHA-256-Wert jeder Originaldatei. Git behält die Bytes dieser Dateien auch bei einem Windows-Checkout bei. In Git Bash oder unter Linux kann man die ganze Auswahl so prüfen. [Prüfsummen](SHA256SUMS)

```sh
cd research/upstream
sha256sum --check SHA256SUMS
```

In PowerShell vom Repo-Stamm aus funktioniert derselbe Abgleich mit Bordmitteln.

```powershell
Get-Content research/upstream/SHA256SUMS | ForEach-Object {
    $hash, $datei = $_ -split '  ', 2
    $lokal = Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path 'research/upstream' $datei) -ErrorAction Stop
    if ($lokal.Hash -ne $hash) { throw "Abweichung in $datei" }
}
```

Für einen späteren Versionswechsel die neue Auswahl in einem eigenen Versionsordner ablegen. Zuerst Änderungen an Daten, Setupregeln, JS-Bindings und Spielbericht prüfen. Danach die abgeleiteten Tabellen neu berechnen und den dokumentierten Testaufbau erneut ausführen. [MP-Balanceprozess des Projekts](4.7.0/doc/MPBalanceChangeProcess.md)

## Urheber und Weiterverwendung

Die Quellen stammen vom Warzone 2100 Project und den in den Dateien genannten Beitragenden. Lizenztexte und Autorenliste liegen neben den Originalen. Einzelne Bots können eigene Hinweise enthalten. Die Auswahl dient der Recherche und liefert weder einen vollständigen Engine-Quellbaum noch ein installierbares Spielpaket. [COPYING](4.7.0/COPYING) · [Erläuterung zur Freigabe](4.7.0/COPYING.README) · [Ausnahmen](4.7.0/COPYING.NONGPL) · [Autoren](4.7.0/AUTHORS)
