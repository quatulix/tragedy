# Eine laufende Produktion über Save/Load prüfen

Am 10. Dezember 2026 hat die unveränderte Windows-ARM64-Engine 4.7.0 einen Fabrikauftrag des produktiven Mod nach dem Laden abgeschlossen. Die erste Speicherung erfolgte bei 60 602 ms. Die Fabrik-ID 165089 und die interne Vorlagen-ID 226160 waren auch im zweiten nativen Speicherstand bei 62 802 ms identisch. Die verbleibende Bauarbeit fiel von 307 auf 241 Punkte, während die gespeicherte Startzeit unverändert bei 60 602 ms lag. Bei 70 902 ms lieferte dieselbe Fabrik den Droiden aus. Dazwischen hatte die KI keinen zweiten Fertigungsauftrag an diese Fabrik geschickt. [Messwerte und Prüfsummen](results-4.7.0.json)

In beiden Speicherständen existierte genau ein `trTick`-Timer für die KI. Er behielt ID 4, ein Intervall von 100 ms und lief in 2 200 ms genau 22-mal weiter. Die sieben zuvor gebuchten Eingaben blieben in der Historie. Weitere 14 Gesten sind über das Folgeprotokoll nachweisbar. Der Prüfer verknüpft beide Protokolle auf der tatsächlichen Fortsetzungslinie und prüft Mindestabstand sowie die rollenden 1- und 60-Sekunden-Grenzen. [Prüfer](check_native.py)

Der Durchlauf verwendet eine bytegleiche private Kopie des eingefrorenen Archivs mit SHA-256 `492822f8eb76af0ea7f4dccf18960f3ee1de0cc0dc782329e28b1f0d510435c3`. Ein separater Beobachter fordert die erste Speicherung erst an, wenn eine eigene KI-Fabrik tatsächlich ein Fahrzeug produziert. Der Folgeprozess lädt genau diesen Speicherstand. Der Beobachter zeichnet eine weitere Speicherung sowie die Auslieferung auf. Die KI erhält keine Hinweise vom Beobachter. Das anfängliche technische Start-Save kann mapseitige ConstructionDroid-Vorlagen beim Laden überspringen, was die Engine auch in diesem Lauf meldete. Geprüft wurde die Fortsetzung der anschließend vom Bot begonnenen Produktion auf Gamma mit ausgebauten Basen. [Beobachter](referee.js)

Vom Repo-Stamm mit der gewünschten 4.7.0-Binärdatei ausführen:

```powershell
python -B tests/savegame/check_native.py --package dist/TRAGEDY.wz --engine 'C:/Pfad/zu/warzone2100.exe'
```

Das Skript zeigt den isolierten Profilpfad unter `research/04-testing/runs` an. Der Ordner enthält das geprüfte Mod, die vollständigen Spielstände und Eingabeprotokolle sowie bei Erfolg `verification.json`. Die gesicherten Prüfsummen identifizieren die verwendete Engine und das damalige Mod-Paket. Nach Änderungen kann sich der früheste Fertigungszeitpunkt verschieben.
