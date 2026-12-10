# Recherche für die Warzone-2100-KI TRAGEDY

**Arbeitsstand vom 10. Dezember 2026.** Die Sammlung bezieht sich auf Skirmish und Multiplayer im offiziellen Release **4.7.0**. Die Skripte und Daten der mitgelieferten Gegner, die JS-Dokumentation und die Balancewerte liegen zum selben Commit im Repo. Weitere Gegner und Karten sind als separate Originalpakete mit Herkunft und Prüfsumme abgelegt. [Release 4.7.0](https://github.com/Warzone2100/warzone2100/releases/tag/4.7.0) · [Lokaler Quellenbestand](upstream/README.md)

| Entwicklungsfrage | Material |
|---|---|
| Welche Entscheidungen könnten TRAGEDY stärker machen? | [Sechs konkrete Vergleichsversuche, RTS-Forschung und menschliche Spielpraxis](05-konzeption/README.md) |
| Wie lädt die Engine eine KI, welche Informationen darf sie sehen und wie erteilt sie Befehle? | [JS-Integration, Sicht, Timer, Aufträge und Savegames](01-scripting/README.md) |
| Was kostet der Weg zu Mörsern, Hover oder VTOLs? Welche Waffen passen zur gegnerischen Armee? | [Wirtschaft, Forschungsrouten, Gegenwaffen und Sensoren](02-spielmechanik/README.md) · [Offline-Abfrage des Forschungsbaums](02-spielmechanik/forschung.py) |
| Wie verändern Ölverteilung, Engstellen und Wasser eine Eröffnung? | [Zehn mitgelieferte Karten](02-spielmechanik/karten.md) · [Zwei spielbare High-Oil-Karten mit je 80 Quellen](02-spielmechanik/community-karten/README.md) |
| Wo lohnt sich das Lesen anderer KIs, und welche könnten einen Entwurf widerlegen? | [Sieben mitgelieferte Gegnerprofile, FishBot, PeacemakerAI und historische Turnierdaten](03-gegner/README.md) |
| Wie erkenne ich, ob wirklich zwei aktive KIs gegeneinander gespielt haben? | [Lokaler Testaufbau mit Beispielpartien, Ergebnisprüfung und Benchmark-Design](04-testing/README.md) |
| Welche Partie kann ich sofort zur Taktikanalyse ansehen? | [Synchron geprüfte Gamma-Aufnahme](04-testing/gamma-stock-sync.wzrp) · [Passender Live-Endbericht](04-testing/gamma-stock-sync-endbericht.json) |
| Welcher Wert stammt direkt aus Warzone und wie überprüfe ich ihn? | [Wegweiser zu den 195 Originaldateien](upstream/README.md) · [Dateiprüfsummen](upstream/SHA256SUMS) |

## Ein möglicher erster Vergleich

Den dokumentierten Stock-Bot-Lauf als technische Kontrolle verwenden. Sobald TRAGEDY die eigene Eröffnung spielen kann, einen aktiven Bot durch TRAGEDY ersetzen. Dann nur **eine** Entscheidung variieren, etwa Außenöl allein oder mit Eskorte nehmen. Als Gegner eignet sich zunächst SemperFi, weil sein Angriffsskript gegnerische Derricks priorisiert. Neben dem Sieger die Zeit ohne Einkommen aus der umkämpften Quelle und den Ersatzbedarf an Trucks erfassen. Anschließend den Kandidaten mit getauschten Starts und einem anderen Gegner prüfen. [Versuchsaufbau](04-testing/README.md) · [SemperFis Zielwahl im Original](upstream/4.7.0/data/mp/multiplay/skirmish/semperfi_includes/tactics.js)

Zwei Ergebnisreihen beantworten unterschiedliche Fragen. Ein Vergleich bei denselben Start- und Einkommensbedingungen misst den Effekt einer Strategie. Ein Duell gegen einen Gegner mit höherem Ertragsbonus misst, wie viel Nachteil sie verkraftet. Zu jeder Reihe gehören auch Sichtregeln, Karte, Basis, Techstufe, Schwierigkeit beider Seiten und Umgang mit Zeitüberschreitungen. Die dokumentierten Stock-Partien belegen den Testaufbau. Die Spielstärke von TRAGEDY bleibt eine offene Messfrage. [Schwierigkeitsregeln](upstream/4.7.0/data/mp/multiplay/script/rules/setup/powermodifier.js) · [Sichtregeln der API](01-scripting/README.md)
