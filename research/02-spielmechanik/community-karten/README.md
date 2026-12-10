# Zwei High-Oil-Karten für spätere 1v1-Tests

Beide Community-Karten haben zwei Startplätze, 80 Ölquellen und keine Scavenger. **NTWFor2** prüft, wie schnell die KI einen großen vorhandenen Produktionsapparat nutzt. **Water_Drama** bietet dieselbe Ölmenge auf unbebauten Feldern. Dort muss sich der Bot die Förderleistung erst erarbeiten. Die Zahlen stammen aus dem offiziellen Katalog und wurden am 10. Dezember 2026 in beiden Kartenarchiven nachgezählt.

| Merkmal in der Kartendatei | NTWFor2 | Water_Drama |
|---|---:|---:|
| Autor | Subsentient | r3d3s |
| Lizenz laut eingebetteter `level.json` | CC0-1.0 | CC0-1.0 |
| Abmessungen in Feldern | 45 × 170 | 79 × 160 |
| Ölquellen gesamt | 80 | 80 |
| Vorplatzierte Fördertürme je Startplatz | 40 | 0 |
| Generatoren je Startplatz | 10 | 0 |
| Fahrzeugfabriken / Cyborg-Fabriken je Startplatz | 5 / 5 | 0 / 0 |
| Forschungslabore / Trucks je Startplatz | 5 / 10 | 0 / 4 |

Die 80 Ölkoordinaten auf NTWFor2 decken sich mit den Feldern der 80 Fördertürme. Auf Water_Drama enthält `struct.json` nur die beiden Hauptquartiere. Beiden Archiven liegen sieben Kartendateien zugrunde, darunter Gelände, Einheiten, Gebäude und Features. Die Archive enthalten keine Zusatzregeln oder Skripte. [Katalogeintrag zu NTWFor2](https://maps.wz2100.net/#/map/2p/NTWFor2/) · [Daten zu NTWFor2](https://maps-assets.wz2100.net/v1/maps/ec5ff19aa2b0f49cb0361b5033827c78e1caebc6276edad8bcae5ad83cda8309.json) · [Katalogeintrag zu Water_Drama](https://maps.wz2100.net/#/map/2p/Water_Drama/) · [Daten zu Water_Drama](https://maps-assets.wz2100.net/v1/maps/1aa78773bd1caa19ce019e4b6aa2257461cd5d912512259338ed39103568e77a.json)

## Dateien und Integrität

- **NTWFor2** liegt als unveränderte `.wz`-Datei im Repo. Der SHA-256 der 11.893 Byte stimmt mit dem Katalogwert `ec5ff19aa2b0f49cb0361b5033827c78e1caebc6276edad8bcae5ad83cda8309` überein. Für einen lokalen Versuch die Datei in den Unterordner `maps` des Spielprofils kopieren. [Lokale Karte](2p-NTWFor2.wz) · [Originaldownload](https://github.com/Warzone2100/maps-2p/releases/download/v2/2p-NTWFor2.wz) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Water_Drama** liegt ebenfalls unverändert im Repo. Der geprüfte Download umfasst 28.807 Byte und hat den SHA-256 `1aa78773bd1caa19ce019e4b6aa2257461cd5d912512259338ed39103568e77a`. [Lokale Karte](2p-Water_Drama.wz) · [Originaldownload](https://github.com/Warzone2100/maps-2p/releases/download/v3/2p-Water_Drama.wz) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

## Versuchsfrage für NTWFor2

Für einen späteren Abschlusstest die KI-Version vorab festschreiben und NTWFor2 bis dahin von der Parameterabstimmung ausnehmen. Als Startprofil eignen sich **Advanced Bases** und dieselbe Schwierigkeit für beide Plätze. Bei Advanced Bases erhält die Startregel die Gebäude aus der Kartendatei. Andere Basis- und Schwierigkeitseinstellungen verändern die tatsächlich verfügbare Ausstattung. Beide Startpositionen abwechseln und zu Spielbeginn Generatoren, Fördertürme und Fabriken pro Seite protokollieren. Neben dem Ergebnis zeigen die Zeit bis zur ersten produzierten Kampfeinheit und die Belegung der fünf Labore, ob die KI den ausgebauten Start verarbeitet. Die Prüfung hier umfasst Kartendaten und Integrität. Eine Testpartie steht aus. [Startregeln von 4.7.0 im Repo](../../upstream/4.7.0/data/mp/multiplay/script/rules/setup/base.js)
