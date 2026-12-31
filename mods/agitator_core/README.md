# agitator_core — Level-Zustandsmaschine

Herzstück des Spiels K-Agitator: verwaltet den Level-Ablauf über allen anderen Mods.

## Aufgaben

- **Level-Zustand:** `agitator.level` (running, current_level, Zeitlimit,
  Symbol-Ziel, gezählte Symbole), inklusive Schutz des gemeinsamen Fortschritts
  (Score nur gemeinsam, kein individueller Score).
- **Level-Start:** Chatcommand `/agitator start <n>` (Privileg `server`) oder
  das **Level-Menü** (Formspec mit Dropdown, Meta-Infos und Minimap-Vorschau);
  alle Spieler werden in den Umkleide-/Lobby-Bereich bzw. auf die Karte teleportiert.
- **Auto-Menü im Server-Betrieb:** Das Level-Menü öffnet sich beim Join
  automatisch für Spieler mit Privileg `server`, solange kein Level läuft
  (bei Erstanmeldung erst nach der Charakter-Wahl – der Gender-Dialog hat
  Vorrang). Der Start-Klick prüft das Privileg selbst, beide Dialoge
  schließen nach der Auswahl via `minetest.close_formspec`.
- **Symbol-Zählung:** Wrapper um `place_graffiti` — Symbole auf dem
  Kartenzeichen `#` bleiben als Decal und Storage-Eintrag erhalten, zählen
  aber nicht zum Score. `H` und alle anderen bisherigen Zählflächen behalten
  ihr Verhalten. Ein Symbol zählt außerdem nur, wenn kein gezähltes Symbol im
  Umkreis des Level-Metas `! abstand` liegt (Level 1–4 und 6: 20 Nodes,
  Level 5: 24 Nodes, Level 7: 15 Nodes, Level 8 bis 10: je 25 Nodes); zu nah
  gesprühte Symbole geben eine Chat-Meldung. Der Storage-Eintrag speichert
  das tatsächliche Ergebnis als `counted = true/false`; Legacy-Einträge ohne
  Flag werden beim Laden nicht nachträglich gecountet.
- **HUD:** Info-Zeile unten links (Issue #86) — Dose-/Uhr-Icon plus Zahlen
  (Symbole X/Y, Restzeit M:SS, Level N) in festen Slots ueber der Alarm-Zeile;
  die Zahlen sind sprachneutral, nur das Level-Label wird serverseitig in der
  Client-Sprache aufgeloest (`minetest.get_translated_string`). API:
  `agitator.core_hud` (`ensure_info_hud`/`update_hud`/`clear_hud`, `hud.lua`).
- **Sieg/Niederlage:** Zeit abgelaufen oder Ziel erreicht → gemeinsame Meldung,
  Sieg-Jingle (`sounds/win_theme*.ogg`). Bei normalen Levelsiegen und
  Niederlagen kehren alle Spieler in die Lobby zurück; nach Level 4 startet
  automatisch der Stadtpark als Level 5, nach Level 5 die Altstadt als Level 6
  und nach Level 6 die Plattenbau-Siedlung als Level 7, nach Level 7 das
  Stadion als Level 8, nach Level 8 die Shopping Mall als Level 9 und nach
  Level 9 das Regierungsviertel als Level 10. Nach dem finalen Sieg in Level 10
  bleiben sie zum risikofreien Weiterspielen in der Stadt. Der Entity-Cleanup
  benutzt `level_size()` statt einer festen 128er-Größe und erreicht damit auch
  die Ecken `(191,191)` der 192×192-Level 7 bis 9 und `(255,255)` in Level 10.
- **Stiller Rasenalarm:** `agitator.check_grass_alarms(dtime)` wertet den Boden
  unter Spielern aus. Der Wechsel auf `protected_lawn = 1` und ein gültiger
  Sprühstart auf demselben Node rufen gemeinsam `agitator.grass_alarm_at()` auf.
  Die Funktion alarmiert über `nearest_patrol_alarm_at()` die nächste freie
  `PATROL`-Patrouille ohne Sound und teilt ihren Acht-Sekunden-Cooldown zwischen
  beiden Auslösern. Der Core-Wrapper um `on_use_spray` reagiert nur auf einen
  tatsächlich neu angelegten Sprühjob; abgelehnte Starts und Doppelaufrufe
  lösen nichts aus. Stehen bleiben löst keinen weiteren Alarm aus, Gefangene
  und gewöhnliches Gras bleiben wirkungslos. Levelstart, -ende und Verlassen
  setzen den Zustand zurück.
- **Spieler-Modell:** eigenes B3D-Modell (`models/agitator_player.b3d`, Hoodie).
- **Minimap:** Level-Übersicht + Punkte für Spieler/Polizei/Symbole
  (`minimap.lua`, Texturen aus `agitator_mapgen`). `RANGE` und `PPN` werden
  beim Lesen auf die Grenzen aus `settingtypes.txt` geklemmt (8–64 Nodes,
  1–8 px/Node). Kleine Kartenachsen werden zentriert; bei `PPN` ungleich der
  generierten Basisauflösung von 3 skaliert ein escaped `[resize]` die Basis.

## Schnittstellen

- `agitator.level`, `agitator.current_level`, `agitator.counted_symbols`
- `agitator_mapgen.symbol_abstand(level)`
- `agitator_mapgen.is_exterior_wall(level, pos)` (Kartenzeichen `#`)
- `agitator.check_grass_alarms(dtime)` / `agitator.reset_grass_alarms(name)`
- Chatcommand `/agitator start <n>` / `/agitator` (Menü), Privileg `server`

## Abhängigkeiten

Depends auf alle anderen Mods (`agitator_nodes`, `agitator_mapgen`,
`agitator_npcs`, `tag_agitator`) und lädt deshalb zuletzt.

Details: `../../docs/TECHNISCHES_SPEC.md`.
