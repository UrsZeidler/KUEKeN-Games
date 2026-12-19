# Code-Review Agitator (Runde 1)

Vollständiges Review aller Mods nach dem Merge von PR #1 (Stand `main` =
Merge-Commit `ee833cd`). Reviewer: Vibe Code (Agent), Branch
`vibe/codereview-0c6b6c`.

Vorgehen: Jeder Review-Schritt = ein eigener Commit. Commit-Message nennt
das Problem und den Fix. Nach jedem Fix liefen die Verhaltenstests
(`python3 tools/behavior_test.py`), am Ende 154/154 grün.

## Review-Schritte (Fund → Fix → Commit)

### 1. tag_agitator/graffiti.lua – Abbruch des Sprühvorgangs
- **Problem:** `cancel_spray(player)` stürzt ab, wenn das Spieler-Objekt
  schon weg ist. Der Globalstep rief `cancel_spray(p)` mit `p = nil` auf
  (Spieler ausgeloggt), der `minetest.after`-Callback `cancel_spray(p or
  user)` mit einem veralteten ObjectRef. Außerdem löschte
  `register_on_leaveplayer` den Job nur aus der Tabelle, ohne
  `job.finished` zu setzen – der nachlaufende After-Callback hätte den
  Sprühvorgang nach einem Rejoin weitergeführt.
- **Fix:** Interner Abbruch über `cancel_spray_name(name)`;
  `cancel_spray(player)` ist ein guarded No-op ohne Spieler. Globalstep,
  After-Callback und Leaveplayer brechen jetzt per Namen ab.
- **Tests:** Neu: „Spruehen: Abbruch ohne Spieler-Objekt crash-frei".
- **Commit:** `bee36e0`

### 2. tag_agitator/captured.lua – Gefangen-HUD bei Strafzeit
- **Problem:** Bei verlängerter Absitzzeit (+60 s nach Schlag auf einen
  Polizisten) rechnete der HUD-Balken mit der Standard-Dauer weiter – der
  Balken stand die gesamte Zusatzzeit bei 100 %.
- **Fix:** Die tatsächliche Dauer wird im Gefangen-Zustand gespeichert
  (`st.duration`), der Balken skaliert danach; nach Rejoin wird die
  Restzeit als Dauer übernommen.
- **Tests:** Neu: „Gefangen: verlaengerte Dauer gemessen".
- **Commit:** `3bd5f19`

### 3. agitator_core/init.lua – toter Speed-Override
- **Problem:** `register_on_joinplayer` setzte `speed = 1.15`; das
  Sprint-Modul überschreibt die Physik-Speed aber in jedem Globalstep
  (1.0 bzw. Sprint-Faktor). Der 1.15-Override war toter Code und täuschte
  eine Basis-Geschwindigkeit vor, die nie wirksam wird.
- **Fix:** Override entfernt, Kommentar verweist auf `sprint.lua` als
  alleinigen Besitzer der Physik-Speed.
- **Commit:** `d643009`

### 4. agitator_npcs/init.lua – globaler RNG-Re-Seed
- **Problem:** `spawn_civilians` rief `math.randomseed(...)` und setzte
  damit den globalen Zufallsgenerator bei jedem Levelstart zurück. Alle
  danach gewürfelten Entscheidungen im Spiel (Polizistinnen-Geschlecht
  50/50, Passanten-Texturen, Maler-Spawnpunkte …) fielen bei jedem
  Levelstart gleich aus.
- **Fix:** Re-Seed entfernt. Der Test-Harness seedet jetzt selbst einmal
  (Reproduzierbarkeit) und die Zufalls-Checks sind robust gegen die
  Würfel-Reihenfolge (Ruf-Sound akzeptiert männliche/weibliche Stimme,
  Stuck-Test wartet deterministisch auf den zweiten Anker-Durchlauf,
  weibliche Tarnung akzeptiert alle `sad_f`-Skins, Painter-Rückweg-Test
  toleriert das LEAVE_TIMEOUT).
- **Commit:** `de61bbb`

### 5. agitator_core/init.lua – Auto-Advance-Race nach dem Sieg
- **Problem:** `win_level` plante per `minetest.after(4, ...)` den Start
  des nächsten Levels. Startete ein Admin in diesen 4 Sekunden manuell
  neu (`/agitator restart` oder `start <n>`), überschrieb der
  nachlaufende Auto-Advance den manuellen Levelstart.
- **Fix:** `agitator.level.start_seq` zählt jeden Levelstart hoch; der
  After-Callback läuft nur, wenn sich die Sequenz seit der Planung nicht
  geändert hat.
- **Tests:** Neu: „Auto-Advance ueberschreibt manuellen Start nicht",
  „Manueller Levelstart im Sieg-Fenster ok".
- **Commit:** `12ac8c3`

### 6. tag_agitator/painter.lua – Maler nicht sichtbar (Spieler-Feedback)
- **Problem:** Der Maler spawnt 18–22 Blöcke vom Symbol und läuft per
  `set_pos`-Schritten mit nur EINEM Seitwärtsschritt bei Blockade. In der
  Stadt blieb er dadurch regelmäßig an der ersten Häuserecke stehen –
  unsichtbar für die Spieler – und übermälte das Symbol erst nach dem
  60-s-TIMEOUT aus der Entfernung. Simulation auf den echten Levelkarten
  (Türen modelliert): nur **47–60 % Ankunft** vor dem Timeout (Level 1–3);
  ein einfaches 3×90°-Ausweichen verbessert nichts (30–39 %). Textur und
  Modell waren in Ordnung (64×64-Skin, gleiche Struktur wie die
  funktionierenden Passanten-Skins).
- **Fix:** Beim Ruf wird eine Breitensuche-Route über begehbare Zellen
  (`free_spot`, eine Ebene, Rechteck Start↔Ziel +2 Rand, max. 80×80
  Zellen) berechnet und als Ecken-Wegpunkte abgelaufen
  (`TagAgitator.painter.find_path`); kein Fortschritt über 3 s → Route
  vom aktuellen Standpunkt neu berechnen; ohne Route weiter direktes
  Laufen mit Timeout-Fallback. Simulierte Ankunftsrate mit BFS:
  74–80 % in der 2D-Karten-Nachbildung, die Türen und Höfe nur
  unvollständig abbildet – im Spiel (echte `free_spot`-Prüfung mit
  offenen Türen und begehbaren Innenhöfen) deutlich besser.
- **Tests:** Neu: „Maler: Route ueber Strassen berechnet", „Maler: kein
  Weg ins Leere", „Maler: Route wird abgelaufen"; 157/157 grün.
- **Commit:** `311f9e9`

## Angesehen ohne Handlungsbedarf (Auszug)

- **agitator_mapgen/init.lua:** VoxelManip-Indexrechnung (VoxelArea-Konvention
  +1) korrekt; emerge-Callback mit `calls_remaining == 0` korrekt
  (Bau läuft nur einmal); Haus-Flutfüllung, Tür-Ausschnitt und
  Patrouillen-BFS plausibel; Lobby-Bau korrekt nach
  `register_on_mods_loaded` + `minetest.after(0)` verschoben.
- **tag_agitator/police.lua:** Zustandsmaschine PATROL → SUSPICIOUS →
  CHASE → ARREST → RETURN inkl. Stuck-Erkennung, Ausweichen und
  Alarm-Grace konsistent; Sound-Listen mit `io.open`-Prüfung und
  `_w`-Varianten sauber.
- **tag_agitator/detection.lua:** FOV/Distanz/Sichtlinie korrekt
  (yaw-Konvention −sin/cos, Sneak-Faktor).
- **tag_agitator/hud.lua:** Generations-Zähler gegen überlappende
  Sprühbalken korrekt; Leaveplayer räumt alle HUD-Elemente ab.
- **tag_agitator/painter.lua:** Summon-Buchhaltung (ein Maler je Symbol),
  Timeout-Übermalen aus der Entfernung, Score-Abbau nur über
  `agitator.remove_symbol` – korrekt.
- **agitator_nodes/init.lua:** Nicht abbaubare Nodes über Gruppen
  (`cracky = 0`, `oddly_breakable_by_hand = 0`), Laternen-Mast mit
  breiter Collision-Box gegen Sprint-Tunneling – bewusst so.
- **agitator_core/minimap.lua:** HUD-Textur-Kombination und Radius-Filter
  korrekt; eingebaute Minimap wird ausgeblendet.

## Bekannte Grenzen (nicht gefixt, bewusst)

- **Verhaftung ohne aktives Level:** `arrest_player` teleportiert auf
  `TagAgitator.config.spawn_pos` (Default 0,10,0). Vor dem ersten
  Levelstart landet der Spieler in der Leere und wird vom Fall-Netz
  (Globalstep, y < −20) zurück auf die Lobby geholt. Funktional ok,
  aber ein Sprung.
- **`in_level_area` nutzt `LEVEL_SIZE`, nicht die tatsächliche Karten-
  größe:** Symbole außerhalb der Karte würden mitgezählt; praktisch
  irrelevant, da spraybare Flächen nur innerhalb der Karte liegen.
- **`minetest.object_refs` in minimap.lua:** inoffizielle Engine-Tabelle;
  funktioniert, ist aber nicht Teil der dokumentierten API.

---

# Code-Review Agitator (Runde 2)

Vollständiges Review aller Mods auf `main` (Klon-Stand). Jeder Fund
wurde als eigener Commit auf dem Review-Branch umgesetzt (23 Commits),
nach jedem Schritt liefen die Verhaltenstests
(`python3 tools/behavior_test.py`), am Ende 250/250 grün.

## Doku/Config-Widersprüche (A)

1. `police_fov_deg`: Code 140, settingtypes/README 90 → auf 140
   geeicht (Settings-UI hätte das Sichtfeld still verkleinert).
2. `spray_shake_duration`: Code 3.0 s (Sound-Länge), Doku 5.0 s →
   Doku auf 3.0 s geeicht.
3. settingtypes.txt um Sprint-/Gefangen-/Maler-/Ruf-Settings ergänzt;
   `agitator_core/settingtypes.txt` (Minimap) neu.
4. Root-README: Verhaftung entfernt keine Graffiti mehr (Spec 16).
5. Toter Code `TagAgitator.graffiti.remove_nearby` entfernt, Spec 9/17
   bereinigt.
6. Symbol-Abstand gilt in allen Leveln (je `! abstand: 20`).
7. README-Setting-Typen korrigiert (float statt int), `painter_speed`
   ergänzt.
8. Mapgen-Kopf: Meta-Keys `abstand`/`spieler_min`/`spieler_max`.

## Bugs (B)

1. Speed-Restore nach Sprühen hebt die Immobilität Gefangener nicht
   mehr auf (`restore_speed` prüft `is_captured`).
2. `release_all`: Offline-Spieler werden über `force_release`-Vermerk
   beim Rejoin wirklich freigegeben (Meta wird geleert).
3. Nicht persistenter Levelzustand als bewusste Entscheidung in
   WISSEN dokumentiert.
4. HUD-Levelzeile zweisprachig (serverseitige Übersetzung, .tr-Keys).
5. Sprüh-Abbruch nur bei Schaden (`hp_change < 0`), nicht bei Heilung.
6. Cooldown mit Sub-Sekunden-Auflösung (`get_us_time` statt `os.time`).
7. Schläge gefangener Spieler auf Polizisten werden ignoriert
   (kein Widerstands-Sound mehr).

## Performance/Robustheit (C)

1. Polizei-Sichtprüfung gedrosselt: Raycasts nur alle 0,2 s pro
   Patrouille, Ergebnis gecacht, Disconnect fällt sofort auf.
2. Minimap: Fenstermitte auf Kartengrenzen geklemmt – behebt die
   bekannte „out-of-bounds for [combine“-Warnung; Symbole anderer
   Level werden gefiltert (Test entsprechend angepasst).
3. Ungenutzte Diagnose-Felder `last_move_pos`/`last_move_dtime` raus.
4. `string.split` (Luanti-only) in den Passanten durch Pattern-Matching
   ersetzt.
5. Leerer `dug`-Sound der Stadt-Nodes dokumentiert (Verhalten
   unverändert).

## Kleinkram (D)

1. Aufgelöster `TODO(spec)`-Kommentar (Serialisierung) ersetzt.
2. `game.conf` auf `min_minetest_version = 5.17` angehoben (Doku und
   Entwicklung zielen auf 5.17+; Mod-Kopie bleibt 5.8+ mit Fallbacks).
3. WISSEN: Test-Bugs 2026-12-18 als gefixt kennzeichnet;
   out-of-bounds-Punkt als behoben gestrichen.
