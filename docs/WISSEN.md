# Agitator – Wissens-/Handoff-Dokument

Zusammenfassung aller wichtigen Fakten für neue Arbeitssitzungen am Spiel.
Details zur Technik: `docs/TECHNISCHES_SPEC.md` (Abschnitte 1–19 inkl.
Fallstricke 12.x, Skins/Geschlecht 15, Maler 16 und Polizei-Verhalten 18).

## Setup

- Repo: `github.com/UrsZeidler/KUEKeN-Games`; das Spiel liegt im
  **Repo-Root**. Neue Task-Branches vom aktuellen `main` ableiten.
- Mods unter `mods/`: agitator_core (init.lua + minimap.lua +
  **hud.lua** (HUD-Helper) + **players.lua** (Spieler-Verwaltung) +
  **menu.lua** (Level-Menue) — alle drei aus init.lua ausgelagert),
  agitator_mapgen, agitator_nodes,
  agitator_npcs (init.lua + **wander.lua** — Bewegung/Wandern aus
  init.lua ausgelagert), agitator_tag. agitator_tag-Module unter
  `mods/agitator_tag/src/`: config, detection, police_move (Bewegung/
  Pfadpruefung) und police_perception (Sicht/Gehoer) — beide aus
  police.lua ausgelagert —, police (Zustandsmaschine), graffiti,
  **painter_path** (Maler-Wegfindung, aus painter.lua ausgelagert),
  **painter**, hud, sprint, **cop_ai** (Spieler-Cop-KI + Bewegungs-
  Helper, aus captured.lua ausgelagert), captured, commands.
- Luanti 5.18.1 (Snap); die User-Kopie liegt unter
  `/home/urs/snap/luanti/common/.minetest/games/k_agitator/` – der User zieht
  selbst per pull und testet im Spiel.
- Der User pusht gelegentlich selbst kleine Dinge (z. B. Sounds): vor dem
  Push immer `git fetch origin <branch>` auf dem aktuellen Task-Branch,
  prüfen (`git log --oneline HEAD..FETCH_HEAD` muss leer sein), ggf.
  fast-forward mergen, dann pushen. Single-Branch-Clone: `origin/<branch>`
  existiert nicht, `FETCH_HEAD` nutzen.

## Verfahren

- Historische Kleinkram-Liste mit Commit-Hashes:
  [`minor-changes.md`](../minor-changes.md).
- **Commit-Stil:** deutsch; Praxis auf `main` ist `Issue #N: ...` bzw.
  `Review PR #N ...: ...` (ältere Commits teils mit Präfix `agitator:`/
  `agitator_tag:`); niemals `tools/__pycache__/` committen, immer gezielt
  per Pfad adden.
- **Tests (jeweils aus dem Repo-Root):** Abhängigkeiten mit
  `pip install -r tools/requirements-test.txt` installieren, danach
  `python3 tools/behavior_test.py` und
  `python3 -m unittest discover -s tools -p "test_*.py"` ausführen.
  Stand: 899/899 Behavior-Checks und 131/131 Unittests grün.
  Der Behavior-Einstieg lädt 56 Domänen aus `tools/ltest/domains/`; Engine-Stub,
  Loader und gemeinsamer Mod-Katalog liegen ebenfalls unter `tools/ltest/`.
  **Coverage-Messung:** `python3 tools/coverage.py` startet den Harness
  im Coverage-Modus (Call-Hook via `KUEKEN_COVERAGE=1`) und listet pro
  Mod-Datei die nie aufgerufenen Funktionen bzw. nie ausgefuehrten
  Zeilen (Line-Hook, Maske per `KUEKEN_COVERAGE_MASK` umstellbar).
  Stand nach Coverage-Batch 6+7, Npcs-Wander-Refactoring,
  Dead-Code-Cleanup, Core-Aufteilung Stufen 1-3, HUD-Umbau (#86)
  und Polizei-Lauflogik (#85, inkl. Review PR #94 P2) und
  Werbetafeln (#90, inkl. Review PR #95 P2) und Spieler-Cop-Regeln
  (#84, inkl. Review PR #96 P3) und Polizei-Tempo als Level-Parameter
  (#91), Level-Skins (#104), Industriebrache als Level 1 (#103), Level 5/6
  sowie Maler-Routen-Review, geschlossene Altstadt-Türen und zweigeschossige
  Fachwerkaltstadt, NPC-Reachability (PR #110), Plattenbau-Siedlung
  als Level 7, Stadion als Level 8, Stadion-Patrouillen-Review und Shopping
  Mall als Level 9 inklusive Leuchtreklamen, Zaun-Schutz, stillem Ladenalarm,
  Mall-Helligkeit, gelbem R11, neuen Schaufensterauslagen, klaren
  Glasscheiben, vier ladengenauen Plakaten, L04 ohne Drogerie-Plakat
  und freier PATROL-Auswahl beim Schaufensteralarm sowie Regierungsviertel
  als Level 10 mit eigenem Skin, stillem Rasenalarm beim Betreten und Sprühen
  sowie geschlossenen straßenseitigen Haustüren, Minimap-Clamp (#122) sowie
  Metadaten und Robustheit (#124), interne Cleanups (#121), zentralen
  Config-Zugriff (#119), Spieler-Cop-Sound (#120) sowie scorefreie
  `#`-Symbole (#127): Funktionen 312/312
  (100 %), Zeilen 5516/5557 (99 %). Der Zeilen-Nenner kommt
  aus Luas activelines (debug.getinfo "L"), die der Hook am
  Call-Event jeder aufgerufenen Funktion einsammelt — strukturelle
  Zeilen (else, end, Klammern, Fortsetzungen) sind so per
  Konstruktion ausgeschlossen (vorher textbasierter Nenner: 898
  Missing-Eintraege, davon 661 Artefakte). Einschraenkung: Nie
  aufgerufene Funktionen liefern keine Activelines (siehe
  Funktions-Report). Probe-Tests in tools/test_coverage_lines.py
  pinnen die Metrik-Semantik. "Aufgerufen/ausgefuehrt" ist ein
  Gap-Indikator, kein Verhaltensbeweis — Batch 3 hat die
  Branch-Tiefe in den refactoring-kritischen Modulen erhoeht
  (Police-Zustandsmaschine, check_path, Config-Fallbacks),
  Batch 4 die zwei schwaechsten Module vertieft (Maler
  painter.lua 89 -> 98 % Zeilen, Passanten agitator_npcs
  82 -> 95 %), Batch 5 Core/Captured/HUD auf 99-100 %
  gehoben (hud.lua jetzt 100 %), Batch 6 die drei groessten
  Rest-Luecken mit mutations-geprueften Checks geschlossen
  (agitator_mapgen 651/654, graffiti.lua 312/316, police.lua
  514/528; die Restzeilen sind Load-Zeit-Pfade oder defensive
  Guards, Begruendung im zugehoerigen PR). Das
  Npcs-Wander-Refactoring (wander.lua aus init.lua ausgelagert)
  haelt die Coverage: wander.lua 107/107 (100 %), init.lua
  141/154 — die 13 Restzeilen sind dieselben wie zuvor
  (Sound-Pfad durch #15 blockiert, Load-Zeit-/pos-nil-Zweige).
  Vier Review-Checks zu PR #76 schliessen danach die
  Verdrahtungs-Luecken (Anim-Wiring, Spawn-Fallback bei
  beidseitig blockiert, 25-%-Retargeting, Log-Throttle-Decay)
  — je mit Mutationsprobe, 624 -> 628 Checks.
  Das Dead-Code-Cleanup entfernte 7 nachweislich nie
  ausgefuehrte Guard-Zeilen (mapgen patrol_route-Zielguard und
  #route-Guard, street_points-Bounds, core update_hud-Running-
  Guard, captured wander_step-dir-Guard und cop_set_target-
  Gleichname-Guard, painter_path find_path-#route-Guard — je
  mit Unerreichbarkeitsbeweis im zugehoerigen PR) und
  verdrahtete das bisher ungenutzte SPAWN_TRIES: Zeilen
  4116/4183 -> 4109/4169 (99 %), painter_path jetzt 100 %,
  keine neue Missing-Zeile entstanden (Vorher/Nachher-Diff
  der Missing-Listen geprueft).
  Coverage Batch 7 schloss 22 weitere Zeilen mit 15 Checks
  (628 -> 643), je mutationsgeprueft: config-Validwerte,
  detection-Degenerativfaelle, face_towards-Nullrichtung,
  Perception-Cache-Invalidierung, vier pos-nil-Guards
  (police/npcs on_step, npcs on_punch, painter on_step),
  spawn_cops-Fallback-Quadrat (ueber Rand-C-Marker),
  Cmd-Spawnfehlermeldung und vier Minimap-Guards.
  Danach 100 % Zeilen in config, detection, police_move,
  police_perception, painter_path, hud, sprint, commands,
  agitator_nodes, agitator_tag/init; verbleibende 38 Zeilen
  sind Load-Zeit-Fallbacks (Dateien vorhanden), der durch
  #15 blockierte Sound-Pfad, defensive Guards oder Hook-
  Artefakte — Begruendung im zugehoerigen PR).
  Refactoring cop_ai.lua (captured.lua 794 -> 436 Zeilen):
  Cop-KI-Block samt geteilter Bewegungs-Helper ausgelagert,
  captured.lua greift ueber Aliase zu; zusaetzlich zwei Checks
  (643 -> 645), die waehrend der Proben zwei vorher
  mutations-unempfindliche is_captured-Bedingungen aufdeckten
  (gefangene Spieler werden nicht als Opfer gesehen; Alarm
  eines gefangenen Opfers bleibt beim Chase-Ende erhalten).
  Refactoring core/hud.lua Stufe 1 (init.lua 984 -> 933 Zeilen):
  HUD-Helper (level_hud_def/hud_for/update_hud/clear_hud samt
  hud_state) ausgelagert, init.lua greift ueber Aliase zu —
  alle 10 Aufrufstellen byte-identisch, hud.lua 48/48 (100 %).
  Refactoring core/players.lua Stufe 2 (init.lua 933 -> 668 Zeilen):
  Spieler-Verwaltung (Join/Leave/Newplayer-Handler, Gender-Formspec,
  Anim-Globalstep, fs_text) ausgelagert, Export
  agitator.core_players { fs_text } fuer das Level-Menue; einziger
  inhaltlicher Swap in_level_area -> agitator.in_level_area
  (oeffentliche API), players.lua 173/173 (100 %).
  Refactoring core/menu.lua Stufe 3 (init.lua 668 -> 558 Zeilen):
  Level-Menue (show_level_menu, receive_fields-Handler, menu_sel,
  Labels) verbatim ausgelagert — keine inhaltlichen Swaps; menu.lua
  holt fs_text ueber agitator.core_players.fs_text, der init.lua-Alias
  dafuer entfiel (einziger Nutzer war das Menue). Die Quit-Probe war
  zuerst vakuum-gruen (kein Check sah das menu_sel-Aufräumen), daher
  ein neuer Check 645 -> 646: "Esc vergisst Dropdown-Auswahl" — nach
  quit zeigt das Menue wieder current_level statt der gemerkten Auswahl;
  menu.lua 73/73 (100 %).
  HUD-Umbau (Issue #86, 646 -> 670 Checks): Alarm-Anzeige von der
  Textzeile oben links auf Icon + Kurzztext unten links umgestellt.
  `TagAgitator.hud.set_alarm(player, key)` mit Schluesseln
  sicher/verdacht/verfolgung/cop/npc (statt Text+Farbe); Icons als
  SVG-Quellen in textures/, PNG-Exporte fuer das Engine-HUD (Luanti-
  HUD-Bilder brauchen PNG, Alignment {x=1,y=-1} an position {0,1} =
  unten links, aus lua_api.md verifiziert). Die Verfolgungs-Anzeige
  pulsiert zwischen zwei Frames (globalstep, 0,5 s, ueber
  TagAgitator.hud.pulse_step auch direkt testbar). Die Core-Info-Zeile
  (agitator_core/hud.lua) zeigt jetzt Dose/Uhr-Icon plus Zahlen
  (Symbole/Zeit/Level) in festen Slots ueber der Alarm-Zeile;
  ensure_info_hud/update_hud/clear_hud ersetzen level_hud_def/hud_for.
  Beide hud.lua-Dateien 100 % Zeilen-Coverage; 10 neue Checks
  (Icon-Position, Icon-Wechsel, Puls x3, unbekannter Key No-op,
  Review PR #93: Puls bei deaktiviertem HUD, gleicher Key erhaelt
  Icon, Dosis-/Uhr-Icon-Definitionen, clear_hud entfernt alle fuenf
  Info-Elemente), alle mutations-geprueft. Review PR #93 ausserdem:
  Puls-Globalstep mit enable_hud-Guard; Icon-Generator als
  tools/make_hud_icons.py committed (ohne PIL, write_png aus
  gen_textures.py) mit Byte-Reproduzierbarkeitstest in
  test_generators.py (14 Unittests, Stand PR #93); Alarm-Doku in README/SPEC auf
  die neuen Keys/Labels umgestellt.
  Bugfix PR #93 (User-Screenshot): Gefangene zeigten kurz "Getarnt",
  dann dauerhaft "Verdacht". Ursache: der Wahrnehmungs-Cache in
  police_perception.visible_player lieferte den gerade Verhafteten
  bis zu PERCEPTION_INTERVAL weiter, patrouillierende Cops
  ueberschrieben den Capture-Alarm mit "Verdacht" -- und der
  Capture-Alarm wurde nur einmal bei der Verhaftung gesetzt. Fixes:
  Cache validiert is_captured erneut; Capture-Globalstep bestaetigt
  den Modus-Alarm alle CHECK_INTERVAL (0,5 s) periodisch. 14 neue
  Checks (656 -> 670) in einem hermetischen Block AM SUITE-ENDE vor
  dem Batch-1e-Anker (Captures konsumieren zwangsläufig math.random
  -- Skin-Wahl, Wander-Ziele -- und der Harness seedet mit
  randomseed(12345); ein Block mitten in der Suite verschiebt die
  Folge fuer spaetere positionsabhaengige Checks). Darin auch ein
  zweiphasiger NPC-Filter-Check (Kontrolle freies Opfer / gefangenes
  Opfer, Assertion sofort nach dem Cop-Schritt): der is_captured-
  Filter in find_visible_player war praexistent ungetestet (auch auf
  8d2d901 gruen bei entferntem Filter) -- jetzt geschlossen. Beide
  Fixes und der Filter je mit genau 1 FAIL gegenprobe-verifiziert;
  police_perception.lua 56/56 und captured.lua 285/285 (100 %).
  Polizei-Lauflogik (Issue #85, 670 -> 677 Checks): Cops pendelten
  vor Hindernissen, statt eine neue Richtung einzuschlagen. Repro
  (60-s-Simulation im Harness mit emulierter Engine-Integration:
  pos += vel*dtime, Kollision stoppt; Cop vor langer Wand, Wegpunkt
  dahinter): Alt-Code erreichte den Wegpunkt nie (70 Richtungs-
  wechsel, Pendelradius ~10 Nodes), neuer Code umrundet die Wand
  und erreicht das Ziel. Drei Fixes: F1 Ausweich-Suche waehlt die
  freie Richtung mit dem kleinsten Ausschlag (90° vor 180°,
  avoid_side nur noch Tie-Break) — die alte Suche probierte erst
  drei Drehungen auf der bevorzugten Seite, dadurch gewann an
  Ecken das Umdrehen (180°) gegen das Entlanglaufen (90°).
  F2 Wandfolgen: endet ein Detour bei weiter blockierter
  Direktlinie, laeuft der Cop in gespeicherter detour_dir weiter,
  statt kopf-on erneut anzulaufen (Pendel-Ursache). F3 Bei
  Festhaengen aktive Richtungswahl (pm.reorient) statt nur
  Wegpunkt-Skip; STUCK_SKIP_TIME 1.5 -> 1.0 s. reorient tastet
  bewusst nur die vier kardinalen Richtungen ab (Blickrichtung
  per dot >= 0.5 ausgeschlossen, senkrecht vor rueckwaerts): die
  0.7-Sonde rundet bei Diagonalen in die eigene Zelle und meldete
  dort faelschlich "frei" (von Check F aufgedeckt). 7 neue Checks
  in einem Block vor dem Batch-1e-Anker (kein math.random-
  Verbrauch), davon ein Integrationscheck mit emulierter Engine-
  Integration. Gegenproben je Fix mit exakt vorhergesagten FAILs:
  F1 revertiert -> Wand-Check + 90°-Check (vel=-0.00,-2.00);
  F2 revertiert -> Wand-Check + Fortsetzungs-Check (detour=4.0,4.0
  statt -4); reorient-Aufruf in patrol_step entfernt ->
  Richtungswahl-Check (detour=false) + Wand-Check; STUCK_SKIP_
  TIME zurueck auf 1.5 -> drei Checks (beide Skip-Checks mit
  index=1/stuck=1.20 plus RETURN-Check mit state=RETURN);
  reorient-Aufruf in return_step entfernt -> RETURN-Check
  (detour=false). Nebenbei gehaertet: der Cop-KI-Suspicion-Lost-
  Check teleportierte das Opfer nur 4 Nodes hinter den Cop —
  drehte sich der Cop durch eine verschobene Zufallsfolge um, sah
  er es wieder und der Check kippte; jetzt 20 Nodes hinter den Cop
  (ausserhalb Sichtweite 15, Blickrichtung egal). Defensiv-Guard
  dokumentiert statt Schein-Check: der reorient-pos-nil-Guard
  (police_move.lua Z248) ist unerreichbar — einzige Aufrufer
  patrol_step/return_step laufen unter dem pos-Guard von on_step,
  und der Stub-get_pos liefert nie nil. Coverage: police_move.lua
  154/155 (nur Z248), police.lua 519/532 (Rest sind bekannte
  Load-Time-/Defensiv-Klassen).
  Review PR #94 P2 (677 -> 678 Checks): Der Reviewer reproduzierte
  mit einer Anflug-Matrix (beide Ausweichseiten x Startreihen
  z=-10..10, 42 Laeufe, Cop (2,1,z), Wegpunkt (9,1,z) hinter Wand
  x=5) vier weitere Pendel-Faelle (right/z1, right/z5, left/z-5,
  left/z-1) — exakt lokal nachvollzogen mit identischen
  Endpositionen. Ursache per Tick-Trace gefunden: Bei DIAGONALEM
  Anflug auf die Wand liegt die wandparallele Richtung zwischen
  den 90°-Kandidaten der F1-Suche (Ausschlag ~34° statt 90°) —
  der Cop waehlte stattdessen die 90°-Richtung "von der Wand weg"
  und pendelte zwischen Wand und offenem Feld. Zwei
  Versuchskorrekturen am Detour (bei Blockade atomar ersetzen
  bzw. invalidieren) machten es schlimmer (8 bzw. 12 Fehllaeufe:
  rollender Detour mit resettetem Timeout bzw. staendiges
  Neu-Verankern) und wurden verworfen. Fix: die vier
  Himmelsrichtungen als zusaetzliche Kandidaten in der
  Ausweich-Suche; gewaehlt wird der freie Kandidat mit dem
  groessten dot zur Wunschrichtung (kleinster Winkel, avoid_side
  als Tie-Break über die Listenreihenfolge) — nur kardinal, weil
  die 0.7-Sonde bei Diagonalen in die eigene Zelle rundet. Die
  Matrix ist jetzt permanenter Regression-Check (42/42).
  Gegenprobe: Kardinale entfernt -> exakt 1 FAIL, die Matrix mit
  den vier Reviewer-Faellen in identischen Endpositionen
  (right/z1=(3.9,9.2), right/z5=(4.0,-2.9), left/z-5=(4.0,2.9),
  left/z-1=(3.9,-9.2)). Ausserdem Proben-Doku korrigiert
  (zweite Review-Anmerkung): STUCK_SKIP_TIME-Revert laesst mit
  dem finalen Check-Set drei Checks rot (beide Skip-Checks +
  RETURN-Check), nicht zwei — die erste Probe lief vor
  Einfuehrung des RETURN-Checks.
  Werbetafeln (Issue #90, 678 -> 681 Checks): Gespruehtes Symbol
  landete auf dem Block vor dem Plakat statt auf dem Poster.
  Ursache: das Wand-Paneel war ein duennes Nodebox-Panel in der
  Luftzelle VOR der Wand — pointed_thing.under war beim Anvisieren
  die Luftzelle, und place_graffiti setzte das Decal in deren
  Mitte + DECAL_OFFSET statt auf die Poster-Flaeche. Fix nach
  User-Votum: Poster als voller Block IN der Wand — der Mapgen
  ersetzt die Fassadenzelle auf ground_y + 2 (Suffix im Node-Namen
  = Strassenseite, Poster-Tile auf deren Face, uebrige Faces
  Rahmen-Look, Gruppen wie die Fassade). pointed_thing.under ist
  damit die Poster-Zelle und das Decal landet 1 cm vor der
  Poster-Flaeche wie auf jeder anderen Wand. Die r()-Aufruf-
  reihenfolge des Mapgen blieb exakt gleich (deterministische
  Suite-Folge stabil, Suite sofort gruen). Checks im do-Block
  (200-Local-Limit!): Node-Def (Wuerfel statt Nodebox, begehbar,
  Poster auf Strassen-Face), Geometrie-Scan ueber vm_all (Poster
  auf ground_y+2, Strassenzelle davor air, Zelle darunter solid),
  Fenster-Regression umgeschrieben (Zelle DIREKT UEBER dem Poster
  ist kein Fenster — der alte Check probierte mit alter
  Seiten-Semantik in die Strassenzelle und waere nach dem Fix
  vakuum-gruen geworden), End-to-End-Spruehcheck (place_graffiti
  auf gefundene Poster-Zelle: Decal auf Poster + dir*0.51,
  Decal-Zelle air, Zelle dahinter das Poster). Stolperstein: der
  Stub mappt unbekannte Content-IDs (0 = ungeschrieben) wie
  get_node zu "air" — der VM-Probe muss diese Konvention folgen.
  Gegenproben: Node-Def alt -> genau 1 FAIL (Node-Def-Check,
  zp/zn/xp/xn); Mapgen-Platzierung alt -> 2 FAILs (Geometrie
  166/166 "davor=<Wandnode>", Spruehcheck mit eigener Assertion
  decalzelle=wall_cream — das ist der Issue-Bug); Fenster-Spalten
  invertiert -> genau 1 FAIL (Fenster-Check, 166 Treffer), kein
  Collateral (Wall-Loop ohne r()-Aufrufe). Coverage: Funktionen
  281/281 (billboard_tiles entfiel), Zeilen 4307/4346 (99 %);
  agitator_nodes/init.lua 81/81 (100 %), Mapgen-Luecken
  unveraendert die bekannten Z163/Z371/Z602 (durch den Clear-Loop
  zeilenverschoben).
  Review PR #95 P2 (681 -> 682 Checks): Legacy-Paneele in den
  frueheren Strassenzellen blieben bei einem Rebuild auf
  persistenter Map stehen — mit der neuen Full-Cube-Definition als
  schwebende solide Bloecke (der Mapgen schreibt nur Zellen, die er
  baut, und leerte das Bau-Volumen nie). Fix: build_level zieht vor
  dem Bau das ganze Bau-Volumen min..max auf Luft (nicht die
  16-er-alignte Emerge-Area, damit Nachbarlevel unangetastet
  bleiben; min..max liegt per Engine-Vertrag in emin..emax).
  Regressionstest am Suite-Ende vor dem Batch-1e-Anker: Persistenz
  simuliert durch vorbefuelltes VM-data (Stub-get_voxel_manip
  liefert sonst frische Daten pro Aufruf) mit alter Billboard-Node
  in einer offenen Strassenzelle auf ground_y+2 — nach dem Build
  muss die Zelle luft sein, waehrend der Boden darunter gebaut ist
  (Build-Nachweis gegen Vakuum-Gruen). build_level nutzt rng_for
  (eigener LCG), kein math.random — keine Folgen-Verschiebung;
  vm_last wird restauriert. Gegenprobe: Clear entfernt -> genau
  1 FAIL (legacy=billboard_wall_zn_regierung, boden=sidewalk).
  G2 (Mapgen alt) mit Clear an Bord erneut verifiziert: unveraendert
  2 FAILs mit identischer Attribution.
  Spieler-Cop-Regeln (Issue #84, 682 -> 691 Checks): Spieler-
  Polizisten (Cop-Modus aus #16) unterliegen denselben Regeln wie
  NPC-Polizisten. Regel-Pruefung des Issues: Wahrnehmung durch
  NPC-Cops (police_perception filtert is_captured, Z55/Z82 — durch
  den Capture-Bugfix PR #93 gehärtet), Verhaftung durch NPCs und
  Spieler-Cop-KI (cop_visible_victim filtert is_captured), Sprühen
  als Cop (graffiti blockt is_captured) und Schlag Cop -> NPC-Cop
  (on_punch-Guard) waren bereits abgedeckt — is_captured gilt fuer
  beide Modi. Einzige Luecke war die Kernregel: Schlag auf einen
  SPIELER-Cop macht den Schlager zum Cop. Fix: neuer Export
  captured.is_cop(name) (nur mode == "cop", nicht Passant) und
  minetest.register_on_punchplayer in police.lua direkt neben dem
  NPC-on_punch (teilt PUNCH_EXTRA_TIME + play_state_sound):
  Opfer muss is_cop sein, Schlager darf nicht is_captured sein,
  Widerstands-Sound am Opfer, Schaden/Rueckgabe unveraendert
  (Symmetrie zum NPC). Stub um register_on_punchplayer ergaenzt.
  9 Checks in einem Block AM SUITE-ENDE (play_state_sound und
  Passanten-Starts konsumieren math.random): Kernregel (Modus,
  Dauer == Referenz + 60 s, Opfer unveraendert, Sound), Passanten-
  und Normalos-Opfer loesen nichts aus, gefangener/Cop-Schlager
  ausgeschlossen (kein Refresh), Nicht-Spieler ignoriert.
  Gegenproben: Opfer-Guard entfernt -> 2 FAILs (Passanten-/Normalos-
  Opfer); Schlager-Guard entfernt -> 2 FAILs (Gefangener/Cop-
  Schlager, Sound feuert); start-Aufruf entfernt -> 2 FAILs (Modus/
  Dauer, Sound bleibt); is_cop auf "passant" gebrochen -> 5 FAILs
  (Kernregel-Kaskade + Passanten-Opfer loest aus). Coverage:
  Funktionen 283/283 (+2: is_cop, Handler-Closure), Zeilen
  4334/4373 (99 %); captured.lua 289/289 (100 %), police.lua
  534/547 (13 bekannte Luecken, neue Zeilen alle abgedeckt).
  Review PR #96 Doku-Audit (nur Doku, keine Checks): SPEC 14.1 um den
  Ausloeser Spieler-gegen-Spieler ergaenzt (register_on_punchplayer,
  is_cop, Schlager-Guard, unveraendertes Opfer/Schaden, +60 s), SPEC-
  Sound-Abschnitt um player_gender bei Spieler-Cops inkl. Fallback,
  Root-README und police_punch_sound-Setting um Spieler-Cop-Opfer.
  Review PR #96 P3 (691 -> 692 Checks): weibliche Spieler-Cops
  hoerten den maennlichen Punch-Sound (Handler uebergab nil statt
  des Geschlechts). Fix: agitator.player_gender(victim) == "f" als
  viertes Argument an play_state_sound (wie self.female beim NPC);
  Fallback auf den Basis-Sound bleibt. Neuer Check T7 (weibliches
  Opfer per Meta agitator_gender=f -> _w-Variante, Schlager wird
  trotzdem Cop). Gegenprobe: Fix revertiert -> genau 1 FAIL
  (sound=wiederstand_staatsgewalt statt _w — der Reviewer-Befund).
  Bekannte Stub-Fidelitaetsluecke: register_node hat keinen
  liquidtype-Default ("none" wie in echt Luanti) — Tests mit Boden
  muessen das beachten (Batch-2-Testwelt bewusst ohne Boden).
  Lupa/Pillow nach einem Sandbox-Neustart neu installieren.
  Stub-Besonderheiten: `urs`-Spieler lokal im Chunk (extern per
  `players_by_name["urs"]`), `minetest.after` → `pending`-Liste manuell
  ausführen, Globalsteps in `registered_globalsteps` selbst aufrufen,
  Node-Map via `node_at`/`vm_last`, Texturliste in `get_dir_list` hartkodiert
  (neue Skin-Varianten dort ergänzen!), abgespielte Sounds landen in
  `played_sounds`, Formspecs in `shown_formspecs`.
- **Texturen:** Passanten-, Spieler- und Maler-Skins sowie `_f`-Ableitungen
  kommen aus `python3 tools/gen_textures.py` (ohne PIL; PNG-Reader
  `read_png` vorhanden, 8-bit RGBA, Filter 0–4). Polizei-Basis und
  Front-Sprite vorher mit `python3 tools/render_police_hires.py` (mit
  Pillow) rendern. `gen_textures.py` ist deterministisch (feste Seeds) –
  erneutes Laufen ändert bestehende PNGs nicht. Bei weiblichen Passantinnen
  enden Hosen-Nähte und Stoff-Rauschen am Rock; die nackten Beine bleiben
  davon frei. Weibliche Varianten tragen `_f` im Dateinamen; beim Einsammeln
  der Dateien
  `^agitator_person_sad_f_` **vor** `^agitator_person_sad_` prüfen.

## Spielmechanik-Kernfakten

- Entities ruhen real bei y=0,5: alle Boden-Sonden mit
  `floor(pos.y + 0.6)` (Fuss) / Kopf entsprechend (Fallstrick 12.x).
  Stub-Simulation findet solche Ruhehöhen-Bugs nicht.
- Passanten: wandernde Entities mit Stuck-Erkennung, Ausweichen,
  Kollision (`collide_with_objects = true`), Geschlecht 50/50 je Spawn,
  traurig/glücklich je nach Graffiti-Nähe (Texturwechsel bleibt im
  Geschlecht).
- Spieler: Geschlecht wird beim ersten Join per Formspec
  (`agitator:gender`) gewählt, Meta `agitator_gender`, Helfer
  `agitator.player_gender(player)`. Skin je Geschlecht, auch bei
  Verhaftung (Tarnung als Passant/-in) und Freilassung.
- Polizei: 50/50 Geschlecht beim Spawn, Sound-Infrastruktur über
  `register_sound_list` + `play_state_sound` (Settings wie
  `agitator_tag.police_painter_sound`, Komma-Listen möglich, Ogg only,
  Verfügbarkeit wird beim Laden geprüft).
- **Maler** (`src/painter.lua`): Polizist prüft alle 0,5 s Symbols in
  Rufweite (3 Blöcke), ruft dann den Maler + spielt `ich_ruf_den_maler`.
  Maler spawnt **garantiert** 18–22 Blöcke entfernt (Y-Scan, kein
  Am-Symbol-Fallback – findet er keinen Punkt, wird der Anruf schlicht
  später wiederholt). `summon_near` bevorzugt innerhalb von bis zu 96
  Spawn-Versuchen freie Kandidaten mit lokaler BFS-Route; hat keiner eine
  Route, bleibt der erste freie Kandidat mit Direktlauf und Timeout-Fallback.
  Er läuft zum Zielpunkt = Symbol-Front (`pos + dir`, damit er nicht halb in
  der Wand steht), hält < 0,8 Blöcke, übermalt
  **20 s** (`agitator_tag.painter_paint_time`), entfernt dann Decal +
  Storage + **Level-Score** (`agitator.remove_symbol`). TIMEOUT 60 s
  (malt notfalls aus der Entfernung). Nur der Maler dekrementiert den
  Score. Eine Verhaftung entfernt keine Graffiti und verändert weder
  Score noch die Liste gezählter Symbole.

## Bewusste Design-Entscheidungen (nicht "versehentlich" ändern)

- Verhaftung entfernt keine Graffiti und ändert weder den Score noch die
  Sperrliste gezählter Symbole.
- Polizisten kollidieren mit Passanten, aber Passant-KI hat eigene
  Ausweichlogik; Polizei ruft Maler in jedem Zustand (auch Chase).
- Diagnose-Logs (Spawn, blockiert, bewegt sich nicht, kein Wanderziel,
  Maler-Wegpunkte) sind noch drin – User hat Entfernen noch nicht
  angefordert.
- Level-Größen vom User erhöht: L1 5 cops/15 Passanten, L2 6/20,
  L3 10/28 (`mods/agitator_mapgen/levels/level*.txt`).
- **Cop-Modus (Issue #16):** Schlag auf einen Polizisten macht den
  Spieler selbst zum Polizisten (statt Festnahme): `police.b3d`-Optik
  mit `police_skin[_f].png`, HUD-Alarm „Cop-Modus" (Issue #86),
  Countdown als „Dienst @1:@2". Dauer captured_time + 60 s, Ende nur
  nach Zeit oder Level-Reset — User-Entscheid: keine Symbol-Befreiung,
  kein Festnahme-Teleport. **Cop-KI (User-Entscheid):** Ab dem naechsten
  Globalstep uebernimmt eine Cop-KI den Charakter (Spiegelung von
  police.lua chase_step, vereinfacht um Stuck-Erkennung/Suchschleifen):
  Patrouille (Level-Route via agitator_mapgen.patrol_route, ausserhalb
  von Leveln Zufallsziele wie beim Wandern), Sichtkegel-Verdacht
  (Alarm „Verdacht" + Sound, 1,5 s) -> Verfolgung (Alarm „Verfolgung!",
  pulsierend, Chase 3,5/s),
  Verhaftung bei Kontakt (dist < 1,5, via TagAgitator.police.arrest_player),
  bei verlorenem Opfer nach 5 s Aufgeben + call_reinforcements an der
  letzten bekannten Position. Verhaftet wird nur bei Sichtkontakt,
  ohne Sicht läuft die KI zur letzten bekannten Position (kein Tracking
  durch Waende). **Zielwechsel (Review PR #64 P1):** Wechselt das
  naechste sichtbare Opfer, wird wie bei NPC-Cops (end_chase/add_chase)
  der Alarm des alten Opfers zurueckgesetzt und Alarm/Timer fuer das
  neue Opfer initialisiert (cop_set_target) - keine verwaisten
  Verdacht-/Verfolgungs-Daueralarme. Der besitzende Spieler hat keine eigene
  Bewegung (speed 0); die KI bewegt den Charakter per set_pos-Schritte
  auf begehbarem Boden und dreht ihn inkl. Blick — set_yaw ist bei
  Spieler-Charakteren die Kamera-Yaw, wie bei der Passanten-Tarnung
  technisch nicht trennbar (Review PR #64 P2, User-Entscheid: Text
  praezisiert statt Verhalten geaendert, Chat-Text entsprechend).
  **Springen bleibt funktionsfaehig (Review P2, Re-Review P1):** Die KI
  haelt die Hoehe, sobald der Spieler springt (Jump-Control), nach
  oben Geschwindigkeit hat (Velocity — erfasst den Absprung mit
  ~0.585 Nodes/Schritt, unter dem alten 0.6-Schwellwert) oder spuerbar
  in der Luft ist; nur am ruhenden Boden snappt sie auf die
  Oberflaeche. In der Luft setzt sie nur x/z und laesst der Engine-
  Gravitation das y — bewusst Abweichung vom Tarnungs-Template
  (wander_step snappt weiter, Follow-up denkbar).
  **Alarm-Lebenszyklus (Re-Review P1):** Verwerfen des Cop-Zustands
  raeumt die Cop-KI ueber cop_discard_state auf ALLEN Pfaden auf
  (Release, Offline-Expiry, Release_all offline, Rejoin/reapply) —
  sonst bliebe der Opfer-Alarm haengen.
  **Geteilte Chase-Buchhaltung (Re-Review P2):** police.lua exportiert
  chase_begin/chase_end/is_chased auf der gemeinsamen chasers-Registry;
  NPC- und Spieler-Cops melden sich dort an/ab. Alarm-Resets der
  Cop-KI (cop_reset_victim_alarm) erfolgen nur, wenn keine andere
  Patrouille das Opfer noch jagt.
  **Atomarer Level-Reset (3. Review P2):** police.reset_chases() ruft
  zusaetzlich captured.reset_cop_chases() auf - start_level() resetet
  synchron, release_all() erst im asynchronen Build-Callback; ohne den
  Abgleich jagte ein Spieler-Cop im Fenster mit altem Ziel ohne
  Registry-Eintrag und bei "Sicher"-Alarm weiter. Der Modus zaehlt als
  `is_captured` (Wahrnehmung ignoriert ihn, kein Sprühen/Sprinten/
  Alarm-Auslösen, nicht verhaftbar) und ueberlebt Rejoin via Meta
  `agitator_tag_captured_mode`. Der Widerstands-Sound beim Schlag
  bleibt; `arrest_player` (NPC-Verhaftung) ist unveraendert.
  **Sperr-Niveau (User-Entscheid nach Review PR #64):** wie die
  Passanten-Tarnung — eigene Bewegung gesperrt (speed 0, die Cop-KI
  bewegt den Charakter), Sprühen/Sprinten/Alarm-Auslösen gesperrt; Springen,
  Graben und Inventar sind wie bei bestehenden Gefangenen offen
  (Issue-Text entsprechend präzisiert). Der Maler-Hook hat den
  Captured-Guard der anderen Hooks nachgezogen (Defence in Depth).
- **Passanten rufen die Polizei (Issue #15, Review PR #63):** Schlag eines
  Spielers auf einen Passanten loest `TagAgitator.police.alarm_at` aus
  (Maler-Muster, grosser Radius) und spielt `ich_ruf_die_polizei.ogg` bzw.
  `ich_ruf_die_polizei_w.ogg` aus `agitator_tag/sounds` (Dateien seit
  PR #174 geliefert). Wie der Polizei-Hook sind **gefangene Schlager
  ausgeschlossen** (Review P1: ein Tarn-Spieler darf im Passanten-Kleid
  keinen Alarm ausloesen). Tarn-Spieler als Schlagopfer sind
  Spieler-Objekte, keine Passanten-Entities: Der Entity-Hook greift bei
  ihnen nie.
- **Lobby-Optik (Issue #28, Review PR #62):** 8 Laternen im Ring um die
  Lobby-Mitte (Mast 3 hoch + `lantern_on` mit light_source 14,
  Level-'L'-Muster) und ein zusammenhaengender Teppich als 11x11-Flaeche
  um den Spawn: nahtloses Grundgewebe innen (`agitator_nodes:carpet`),
  Goldband als Aussenring (`carpet_trim`, Chebyshev-Abstand 5),
  Ornament nur in der Mitte (`carpet_ornament`) – drei eigene
  PIL-Texturen aus `tools/upgrade_city_textures.py::carpet()`
  (pack-unabhaengig via `--carpet-only`, Doku in
  `docs/TEXTURE_SOURCES.md`). Hintergrund: Die Lobby liegt ausserhalb
  der Level-Textkarten und hatte keine Lichtquellen – die Level
  beleuchten sich ueber Laternen/erleuchtete Fenster, die Lobby war zu
  duester. Bauhoehe dafuer von ground_y+2 auf +6 erweitert. Der
  Review-Hinweis zu 81 einzeln gerahmten Fliesen ist so behoben;
  Feinschliff (Positionen, Groesse) nach Spielrunde mit
  `/agitator lightdebug` moeglich.
- **Lobby-Leuchtschrift (Issue #83):** vier blinkende 4-seitige Banner
  (Mesh-Kasten, 5 Bloecke breit, duenn) an den Lobby-Aussenseiten, nach innen
  zeigend, auf `ground_y + 5`. Textur aus User-Upload
  `docs/textur-beispiele/lobby/grafik.png` („Welcome to the Lobby / be a
  K-Agitator") via `tools/gen_lobby_banner.py` als on/off-Variante (128x32,
  Letterbox); blinkt per on_timer alle 0,6 s zwischen `lobby_banner_on`
  (light_source 14) und `lobby_banner_off`. Die Lobby-Laternen aus #28 sind
  dafuer entfernt (versperrten den Weg; Licht kommt von den Bannern).
- **Entities mit `static_save = false` ueberleben Block-Unload nicht**
  (Issue #41): Polizei, Passanten und Maler verschwinden endgueltig, wenn
  ihr Mapblock entladen wird – bewusste Grenze; ein Level-Neustart
  (`/agitator restart`) spawnt sie neu. Graffiti-Decals werden seit #41
  automatisch nachgespawnt (periodischer Abgleich alle 2 s per Globalstep,
  nur in geladenen Bloecken via `get_node_or_nil`-Guard) – vorher waren
  Symbole nach Block-Reload unsichtbar, zaehlten aber weiter fuer den
  Score. Das im Issue genannte `minetest.register_on_emergearea` existiert
  in der Engine nicht (geprueft gegen `builtin/game/register.lua`).
  Respawn-Mechanik fuer Polizei/Passanten/Maler waere ein eigenes Feature,
  falls der Bedarf aufkommt.
- **Finaler Sieg räumt auf** (Spielrunde 2026-12-19): Nach dem letzten
  Level verschwinden Polizei, Passanten und laufende Maler (Summons
  werden freigegeben), gefangene Spieler kommen frei. Weitersprühen auf
  der Karte ist risikofrei; Verstärkungs-/Maler-Rufe enden.
- **Level-Menü öffnet automatisch beim Join** (Server-Betrieb): Spieler mit
  `server`-Privileg bekommen das Menü ohne `/agitator` angezeigt, solange
  kein Level läuft; Erstanmeldung verkettet es nach der Charakter-Wahl.
  Der Start-Klick prüft das Privileg selbst (Formspec kann ohne das
  priv-geschützte Kommando erscheinen). Beide Dialoge schließen nach der
  Auswahl (`minetest.close_formspec` – die Engine schließt Formspecs bei
  Button-Klicks nicht von selbst).
- **Tageszeit ist ein Level-Parameter** (Issue #29): Die Zeit steht still
  (`time_speed = 0` als Game-Default; bestehende Welten brauchen den Eintrag
  einmal manuell in der Welt-Konfiguration), Grundstellung 0.5 = Mittag.
  Optionales Meta `! tageszeit` pro Level (Default 0.5, geclamped 0..1),
  gesetzt wird sie beim Levelstart, die Lobby-Rueckkehr stellt Mittag wieder
  her; Nachzuegler im laufenden Level und im Bau-Fenster aendern die Zeit
  nicht (agitator.level.time_locked). Level 4 spielt bei Nacht (0.95) -
  Laternen (light 14) und erleuchtete Fenster (6) tragen die Beleuchtung.
  `/agitator lightdebug` liefert Licht-Werte an der Blickposition.
  **Issue #29 erledigt (PR #30, geschlossen 2026-12-21):** Die Zeit wird
  pro Level stillgestellt (time_locked); ursprünglich spielte Level 3 bei
  Nacht (0.95), seit dem Level-Shift in Issue #103 ist es Level 4.
  Die alte Arbeits-Hypothese ('Beleuchtung spinnt' durch Tag/Nacht-Zyklus
  unter plain-Himmel) ist damit gegenstandslos; `/agitator lightdebug`
  liefert weiterhin Licht-Werte an der Blickposition zur Diagnose.
- **Gefangenen-Wandern nutzt die Spieler-Anker-Hoehe** (#27): Die Engine
  verankert SPIELER-Positionen einen halben Node unter den visuellen
  Fuessen (lightdebug 2026-12-21: stehender Spieler auf vollem
  Bordstein-Node meldet Fuesse 0.50, Oberflaeche 1.00) - Beobachter
  sehen den Anker + 0.5. Das Wandern pinnte zunaechst die Oberflaechen-
  Hoehe (fuer Spieler 0.5 Nodes zu hoch) und davor sogar `pos.y`: Die
  getarnte Figur schwebte sichtbar fuer andere, waehrend der eigene
  Client korrekt fiel. `ground_y_at()` liefert jetzt Oberflaeche - 0.5
  (Suchfenster 32 Nodes nach unten - auch grosse Abweichungen wie die
  3,2-Nodes-Repro aus Review PR #31 werden korrigiert), und die
  Verhaftung snappt sofort nach dem Spawn-Teleport. Engine-Semantik
  sorgfaeltig pruefen, bevor Entity-Positionierung (Anker = Fuesse) auf
  Spieler uebertragen wird. Testzahl: 705/705.
- **Movement-Anticheat ist aus** (`movement_anticheat = false` als
  Game-Default): Sprühen/Gefangenschaft setzen physiks speed=0, die
  Engine-Anticheat hat dabei null Toleranz und loeste im Spiel 2026-12-19
  endlose 'moved too fast; resetting position'-Loops aus. Bestehende
  Welten brauchen den Eintrag manuell in der Welt-Konfiguration.
- **Levelzustand ist nicht persistent** (bewusst): `agitator.level` lebt
  nur im Speicher, Polizei/Passanten/Maler sind `static_save = false`.
  Nach einem Server-Restart ist kein Level mehr aktiv. Neue Spieler sowie
  Spieler unter der Lobbyhöhe werden auf die Lobby gesetzt; Spieler ab
  dieser Höhe bleiben zunächst an ihrer gespeicherten Position. Neu
  gestartet wird mit `/agitator start <n>`. Graffiti-Decals persistieren
  über den Mod-Storage und werden beim Start von `agitator_tag` per
  `respawn_all()` neu aufgebaut.
  Soll das Level je über Neustarts weiterlaufen, müssen Level-Index,
  Restzeit, Score, `counted_symbols`, Spawn-Marker für Cops/Passanten
  persistiert und die Entities beim Start neu gespawnt werden.

## Offene Punkte

### Bugs aus dem Test 2026-12-18 (Tonspuren) – ALLE GEFIXT

1. **Spruehen bricht nicht ab** (`20261218152456.WAV`): gefixt –
   Spruehen bricht jetzt bei Waffenwechsel und Drehung > 30 Grad ab
   (`graffiti.lua`, Globalstep).
2. **Level 2 zu dunkel** (`20261218152638.WAV`): gefixt – Beleuchtung
   (Laternen, erleuchtete Fenster, Lichtberechnung im Mapgen).
3. **Rennanzeige defekt** (`20261218152749.WAV`): gefixt –
   Rennbalken mit Prozentanzeige (`hud.show_stamina`).
4. **Verstaerkungsruf kommt nicht an** (`20261218170000.WAV`): gefixt –
   ohne Patrouille im Ruf-Radius eskaliert der Ruf auf den
   Alarm-Radius 60 (`call_reinforcements`).
5. **HUD-Alarm aktualisiert nicht** (`20261218170105.WAV`): gefixt –
   Alarm-Element wird bei Aenderung neu angelegt statt per hud_change.
   Seit Issue #38 gilt das Muster zentral fuer alle Text-HUD-Elemente
   (Alarm, Renn-Label, Sprueh-Label, Gefangen-Countdown, Level-Zeile)
   ueber den Helper `TagAgitator.hud.set_text`; ob `hud_change("text")`
   auf Text-Elementen mit neuer Engine-Version doch zuverlaessig
   funktioniert, ist im Spiel zu verifizieren (Issue #38).

### Wuensche aus dem Test 2026-12-18 (merken, nicht gefixt)

- **Schoene Hand** (#13, `20261218152605.WAV`): First-Person-Hand-Modell,
  "wenn wir mal nichts zu tun haben" (aktuell kein Bug, bewusst offen).
- **Schwarze Punkte auf den Beinen** (#14, `20261218170804.WAV`): kleine
  schwarze Punkte auf den Beinen der Passantinnen/Polizistinnen
  (Skins/UV, kosmetisch; am Spielerskin keine).

### Sonstige offene Punkte (Bestand)

- **#170 Spawn-Boden aus Nachbarschaft:** gefixt – Spawn-Zeichen (P/C/N/n)
  nehmen den Boden per Mehrheits-Treffer aus den 8 Nachbarzellen (nur explizite
  ground-Mappings, Fallback ground_default) statt festem Asphalt/Default
  (`neighbor_ground` in `agitator_mapgen/init.lua`).
- **ContentDB-Veröffentlichung (#140):** Paket `k_agitator` auf ContentDB angelegt
  (state WIP, 5 Screenshots, Metadaten vollstaendig: Lizenzen inkl. The Unlicense,
  Tags, ai_disclosure GENERATED, dev_state BETA). #149–#151 erledigt
  (PRs #171, #172); README-Installation nennt ContentDB als empfohlenen Weg.
  Offen: #152 Release taggen + erste CDB-Release, #153 Submit for Approval,
  #154 oeffentliche Installation verifizieren + Doku abschliessen.
- **#15 Sounds geliefert:** Code fuer „Passanten rufen die Polizei" ist
  gemergt (PR #63, Design siehe oben); die Sound-Dateien
  `ich_ruf_die_polizei.ogg` bzw. `ich_ruf_die_polizei_w.ogg` liegen seit
  PR #174 in `mods/agitator_tag/sounds/` – der Ruf-Sound spielt, der
  Fallback im Code bleibt als Absicherung erhalten.
- **#42 (I18n Chat Server-/Client-Sprache): vom User verworfen**
  (invalide Prämisse, „lassen wir aus") — das GitHub-Issue bleibt offen,
  wird aber nicht bearbeitet; nicht als nächstes Issue aufgreifen.
- Optional von mir vorgeschlagen, vom User noch nicht entschieden:
  Augenlider/Brauen für traurige Passanten; Maler-Anfahrtsradius als
  Settings; Verhaftung doch Score-senkend (falls User es will).

## ContentDB-Veröffentlichung (VORBEREITET, bewusst ZURÜCKGESTELLT)

Stand 19.12.2026, User-Entscheidung: **Wir veröffentlichen erst später.**
Die komplette Vorbereitung liegt in PR #17 (`vibe/cdb-prep-0c6b6c`):
Spiel im Repo-Root, Umbenennung K-Agitator (game id `k_agitator`),
Lizenzen (MIT + CC BY-SA 4.0, SharpNet = Unlicense) in game.conf/LICENSE.md,
screenshot.jpg 3:2-nah (1718x1100; PNG wurde wegen der Größe entfernt,
Luanti und ContentDB lesen png/jpg/jpeg gleichermaßen), `.cdb.json` (englische short_description
und long_description, Tags multiplayer/singleplayer/category_action/pve, `licenses`-Array —
gegen cdb_schema geprüft), READMEs für alle Unterverzeichnisse.

Wenn veröffentlicht werden soll, in dieser Reihenfolge:
1. Tag `v1.0.0` auf main setzen und pushen (CDB-Update-Detection auf TAG).
2. CDB-Konto: Package anlegen (Typ GAME, technischer Name `k_agitator`,
   passend zur game.conf), GitHub-Repo verknüpfen, Submit for Approval,
   Review-Thread abonnieren.
3. Lange CDB-Beschreibung auf der Package-Seite: Englisch zuerst, Deutsch
   darunter (Kurzbeschreibung im Client bleibt englisch).
4. Webhook für Auto-Releases optional: API-Token (Profile > API Tokens),
   Payload-URL mit Secret, Event „Branch or tag creation".
5. Optional Forum-Topic „WIP Games" (`[Game] K-Agitator [k_agitator]`).
Wichtig: Game-ID hat sich geändert — alte Welten („Agitator") inkompatibel,
Spiel neu nach `games/k_agitator` kopieren, Welten neu anlegen.

## Meilensteine (Commit-Reihenfolge, alle gepusht)

1. `7e5b738`/`c6b1e60` Diagnose-Logging + Ruhehöhen-Fix (Sonden
   `floor(y+0.6)`).
2. `29d0aff`/`30b7617`/`cab8632` Laterne: schmale Pfosten-Box +
   `collision_box` 0,6 (vom User bestätigt).
3. `f5f6d68` Sprühen nur bei gehaltener Taste (LMB/RMB-Job, Abbruch
   bricht, kein Symbol, Cooldown frei).
4. `b042557` Dosen-Sounds (shake_can, spray_hiss) beim Abbruch stoppen.
5. `1f5db22` Sprint-Ausdauer (50 Blöcke Rennweg, Erholung 15 s,
   Rennbalken, Sprüh-Immobilität respektiert).
6. `e841b44` Passanten kollidieren mit Passanten und Spielern.
7. `bca8e6d` Verhaftung macht zum Passanten (3 min oder Symbol frei).
8. `6fc69df` weibliche Skins (Passantinnen, Polizistinnen, Spielerin)
   + Geschlechtswahl beim ersten Join.
9. `cd53335` Freilassung beachtet das gewählte Geschlecht.
10. `1bc8d1b` Maler-Feature (Anruf, Übertünchen, Score runter).
11. `33f7f7b` Maler: ~20 Blöcke Anfahrt, 20 s Malen.
12. `7d36086` Sound `ich_ruf_den_maler` beim Anruf (User-Sound
    `2232c34`).
13. `87cd42e` Maler spawnt garantiert 18–22 Blöcke entfernt.
14. `a35bcc3` Maler steht vor der Wand (Ziel = Symbol-Front).
15. `368626c` weibliche Skins femininer (dünne Lippen, Rock, schmale
    Strähnen).
16. `7e8f584` traurige Passanten mit echten hängenden Mundwinkeln.

## Level 3: "Marktviertel" (neu designt, tools/gen_level3.py)

Groesster Umbau der Karte: zentraler Marktplatz (23x23 Asphalt, P im
Zentrum, 4 Grasecken mit Baeumen), 8 Radialgassen (2 breit, abwechselnd
Asphalt und Kopfstein) zu einem 8 breiten Patrouillenring am Kartenrand,
dazwischen Haeuserblocks mit schmalen Kopfsteinlaenen (2 breit, bei
x/z = 30/31 und 92/93) und vier Gras-Innenhoefen. Passanten 16 -> 20
(Meta im Level-File). Validiert: 55 5x5-Strassenzonen (vorher 29), alle
per Patrouillen-BFS ab P erreichbar, 22 Haeuserregionen (kleinste Kante
10), Rand/Start unveraendert. Minimap neu generiert (tools/gen_minimap.py).
tools/gen_level_maps.py schreibt Level 2 und 4 als Strassengitter -
Level 3 nur ueber tools/gen_level3.py neu erzeugen; Level 1 kommt aus
tools/gen_industriebrache.py.

## Spawn-Marker im Kartenformat (C / N)

Level-Dateien koennen Spawnpunkte direkt festlegen: `C` = Polizist,
`N` = Passant (Boden wird wie Asphalt gebaut, zaehlt als Strasse fuer
Patrouillen-BFS, 5x5-Spawnzonen und Bordsteine). API:
`agitator_mapgen.cop_spawns(level)` / `.civilian_spawns(level)` –
Marker-Punkte, sonst Fallback auf `street_points()`. Level 1 nutzt
3 C- und 6 N-Marker, Level 3 weiterhin 6 C-Marker (4 am Ring, je 1 in den
Asphalt-Radialgassen Ost/West – User-Edit dde1312; statt vormals 2 am Marktplatz,
4 am Ring) und 20 N-Marker (Platz-Kreuz, Radialgassen, Ring verteilt);
gesetzt in tools/gen_industriebrache.py bzw. tools/gen_level3.py
(COPS/PASSANTS bzw. COP_SPAWNS/PASSANT_SPAWNS, nur auf
Asphaltzellen, Laternen haben Vorrang). Level 2 und 4 haben keine C/N-Marker
und verwenden die Streetpoint-Punkte. Verteilung: Cops/Passanten
laufen die Punktliste zyklisch durch, mehr Marker als Entities ist
sinnvoll. Minimap-Palette kennt C/N (Asphalt-Farbe).

## Symbol-Zaehlung und Symbol-Abstand (Level-Meta "! abstand")

Nur das Kartenzeichen `#` ist scorefrei (Issue #127); `H` und alle anderen
bisherigen Zaehlflaechen behalten ihr Verhalten. `is_exterior_wall(level,pos)`
prueft das Zeichen am levelbezogenen Kartenraster, nicht den Node-Namen.
`#`-Decals und ihre Storage-Eintraege bleiben erhalten, erzeugen aber weder
Score noch `counted_symbols`-Eintraege und koennen allein nicht gewinnen.
Der Storage-Eintrag speichert `counted = true/false`; Legacy-Eintraege ohne
Flag werden beim Laden nicht nachtraeglich gecountet.

Ein Symbol ausserhalb von `#` zaehlt nur in den Score, wenn kein GEZAEHLTES
Symbol im Umkreis liegt (Level 1–4 und 6: `! abstand: 20`, Level 5: 24,
Default 0). Der Abstand muss strikt groesser als der Eintrag sein. Nur die
Zaehlung ist betroffen (Decal/Passanten/Maler/Befreiung unveraendert).
Buchhaltung: `agitator.counted_symbols` in agitator_core, gefuellt im
place_graffiti-Wrapper; `agitator.remove_symbol(pos)` senkt den Score
nur fuer gezaehlte Positionen (der Maler meldet jetzt die Symbol-Pos,
nicht den Front-Punkt). Eine Verhaftung laesst Score UND Sperre
bestehen (kein Re-Farming der Stelle); clear_all (Levelstart/cleargraffiti)
leert Liste und Score.
Zu nah gesprühte Symbole: Log + Chat-Hinweis an den Spieler.

## Polizei-Wahrnehmung (dokumentiert in Spec Abschnitt 18)

Sehen: 15 Nodes Sichtweite (agitator_tag.police_sight_range), 140 Grad
FOV (police_fov_deg), Sichtlinie via core.line_of_sight auf Augenhoehe
(+1,6); Sneak reduziert die Sichtweite auf Faktor 0,4 (~6 Nodes).
Gefangene (is_captured) werden ignoriert. Hoeren:
police_hearing_radius = 12 Nodes, Ausloeser ist NUR das Dosen-Schuetteln
(graffiti.lua ruft
police.hear_sound); Reaktion = nur Umdrehen zur Quelle (3 s
look_timer), kein Zustandswechsel; Wichtige Abgrenzung
max_hear_distance = 25 der Polizeirufe gilt nur fuer Spieler-Ohren.
Zustaende: PATROL(2,0) -> SUSPICIOUS(1,5 s Sicht -> CHASE; 2,0 s
Sichtverlust -> PATROL) -> CHASE(3,5; Arrest < 1,5: 5 HP, Spawn,
Captured, Symbole bleiben erhalten - nur der Maler-Anruf entfernt sie
und senkt den Score; > 20 -> PATROL;
nach 5,0 s blind bei freiem Cooldown zunächst Verstärkungsruf und
`lost_timer = -10`; danach erneute Abbruchprüfung) -> RETURN -> PATROL. Zeitwerte sind lokale Konstanten in
police.lua, Sicht-/Hoerwerte Settings.

## Polizei-Tempo als Level-Parameter (Issue #91)

`! polizei_tempo: <nodes/s>` in der Level-Datei setzt das Patrouillen-
Tempo fuer dieses Level (Level 1: 1,8; Level 4/Nachtlevel: 2,6). Kette:
Mapgen parst
das Meta nach `LEVELS[i].police_speed` (nil = kein Override),
`agitator_core.spawn_cops` reicht es als drittes Argument an
`TagAgitator.police.spawn` durch, das es als `luaentity.patrol_speed`
am Cop setzt; `patrol_step`/`search_step`/`return_step` lesen ueber
`current_patrol_speed(self)` — Feld schlaegt globale Config
`police_patrol_speed`, diese schlaegt Default 2,0. Bewusst pro Entity
statt modul-global: White-Box-Cops (add_entity) und der
`/agitator_tag spawn`-Befehl behalten die Config-Fallback-Kette,
Bestands-Checks bleiben unveraendert. Chase-Tempo bleibt bewusst
global (Issue #91: "erstmal nur Patrol-Tempo"). Level-Dateien sind
generiert (Reproduzierbarkeits-Unittest): das Meta gehoert in die META-Tabelle
von tools/gen_level_maps.py (Level 4) bzw. in META von
tools/gen_industriebrache.py (Level 1), nicht von Hand in die .txt.
Tests: 6 Checks (Meta geparst/nil, Feld-Config-Default-Dreistufigung
in PATROL + RETURN-Zweig, spawn-Feld, start_level-Integration mit
echter Level-4-Karte bei Config 5,0 -> Feld 3,0 und v~3,0 in
Luft-Welt). Gegenproben mit exakter Attribution: Mapgen-Parsing
raus -> nur Meta-Check FAIL (nil); Helper ignoriert Feld ->
PATROL-/RETURN-/Integrations-Check FAIL (jeweils v=5,0 statt 3,0);
spawn setzt Feld nicht -> Spawn- + Integrations-Check FAIL
(feld=nil); Core reicht nicht durch -> nur Integrations-Check FAIL
(feld=nil, v=5,0). Testzahl: 698/698.

## Level-Skins (Issue #104)

`! skin: <name>` im Level-Kopf waehlt eine Material-Palette; die
Karten-Zeichen behalten ihre Funktion ("." = offene Flaeche, "-" = Strasse,
"H" = Gebaeude ...), nur die Node-Auswahl aendert sich. `resolve_skin`
(nil/leer/unbekannt -> "default" + Warnung) und `skin_palette` sind fuer
Tests exportiert. `load_levels` speichert `cfg.skin`; `build_level` liest
Boden (`pal.ground[c] or pal.ground_default`), H-Wandmaterial
(`pal.walls` statt der festen Wohn-Palette), Sockel/Gesims
(`pal.sockel`/`pal.cornice`), Spruehwand (`pal.spray_base`/`pal.spray_wall`)
und Dach (`pal.roof`) aus der Palette. Default-Skin = exakt das bisherige
Mapping (Bestandslevel unveraendert, Regression-Check). Bewusst NICHT
skin-gesteuert (Funktion, Follow-up): Bordsteine, Tuer-Pflasterweg,
Innenhof-Gras, Werbetafeln, Fensterraster. Erste Skin `industrie`
(Betonplatten/Schotter/Klinker/Hallentor/Sheddach/Backstein-Perimeter)
mit sechs neuen Nodes in `agitator_nodes`; Texturen aus SVG-Quellen via
`tools/gen_industrie_texturen.py` (Reproduzierbarkeits-Unittest),
Minimap-Farben pro Skin in `tools/gen_minimap.py` (`read_skin`/
`palette_for`). Betonplatte abgeleitet aus "Concrete texture" von
rejon/Openclipart (Public Domain) — Quellenangabe in
`docs/TEXTURE_SOURCES.md` und `docs/textur-beispiele/industriebrache/
beton_v2/QUELLE.md` mitfuehren. Tests: 7 Checks (resolve_skin 3x, Meta-
Parsing, Default-Palette, Industrie-Integration, Ohne-Skin-Regression)
plus 7 Unittests (Textur-Reproduzierbarkeit, Minimap read_skin/palette_for,
Minimap-Renderfarben, Form-Vollzaehlung je SVG, factory_wall-Randpixel,
gate_metal-Ecke/Warnstreifen, render_vector-Dokumentreihenfolge).
Gegenproben: resolve_skin ignoriert Eingabe ->
2 FAILs; Build ignoriert cfg.skin -> nur Integrations-Check FAIL;
Default-Palette verbogen -> Default-Palette- + Regression-Check FAIL;
Industrie-Palette verbogen -> nur Integrations-Check FAIL (.=gravel);
palette_for immer Default -> 2 Minimap-Unittests FAIL; SVG-Quelle
veraendert -> Textur-Reproduzierbarkeits-Test FAIL. Testzahl: 705/705.
Review PR #105 (3 Befunde, alle behoben): P2 SVG-Rasterizer uebersah
negative Koordinaten (Rand-Ziegel/Wrap-Kopien) — Regex gefixt, PNGs neu
generiert (factory_wall 168 Pixel, gravel 8 Pixel geaendert; (0,9) jetzt
#74382c wie aus der Quelle erwartet), neue Tests: Form-Vollzaehlung je
SVG + unabhaengige Randpixel-Erwartung. P3 Minimap: Spawn-Marker P bleibt
in allen Skins blau + Regression-Assertion. P3 Provenance: referenzierte
Dateien (ableiten.py, v2-PNG, Alternativ-Crops) nachcommitten. Gegen-
proben: alter Regex + neu generierte PNGs -> 2 Industrie-Tests FAIL;
P grau -> Minimap-Rendertest FAIL. Unittests 17 -> 19.
Self-Review PR #105 (Doku-/Code-Audit, 2 neue Befunde behoben): (1) der
SVG-Rasterizer zeichnete <defs>-Pattern-Definitions-Rects als sichtbare
Formen - in agitator_gate_metal.png landete das Warnstreifen-Pattern als
gelber Block (52 Pixel) in der Bildecke; render_vector entfernt <defs>
jetzt vor dem Rendern, PNG neu generiert (nur gate_metal geaendert, alle
anderen Texturen byteidentisch). (2) render_vector zeichnete in
Typ-Gruppen statt Dokumentreihenfolge; jetzt ein kombinierter SHAPE-
Regex in Dokumentreihenfolge, die alten Einzel-Regexe RECT/CIRCLE/
ELLIPSE sind entfernt und der Form-Vollzaehlungstest prueft gegen
SHAPE. Neue Unittests: gate_metal-Ecke/Warnstreifen (Pixel-Erwartungen
aus der SVG-Quelle) und render_vector-Dokumentreihenfolge mit
synthetischem SVG (inkl. defs-Ueberspringen). Gegenproben: defs wieder
mitgezeichnet + neu generiert -> 2 FAILs (Ecke + Dokumentreihenfolge);
Typ-Gruppen-Sortierung -> 1 FAIL (Dokumentreihenfolge); Warnstreifen
t<0 + neu generiert -> 1 FAIL (Ecke/Warnstreifen); Restores diff-
verifiziert. Unittests 19 -> 21.
Self-Review PR #105, Fortsetzung (Doku-/Code-Audit): read_skin in
`tools/gen_minimap.py` an das Lua-Meta-Parsing angeglichen ('! skin:'
gilt nur vor der ersten Kartenzeile, sonst haetten Minimap und Spiel
verschiedene Skins angenommen; Gegenprobe: break entfernt -> 1 FAIL),
totes FALLBACK entfernt, ASCII-Stilbruch in fuenf neuen Kommentaren
behoben (nur PR-neue Zeilen, Bestand unangetastet), tools/README-
Testzahl 8 -> 15 und `gen_industrie_texturen.py` in der Skript-Tabelle
ergaenzt, Root-README-Neuzustand an den Unicode-Dateistil angeglichen.
Paletten-Namen statisch gegen die cid-Tabelle geprueft: alle aufloesbar,
kein nil-Risiko im Bestand.
Re-review PR #105 (Head d1bca6d, 2 P3-Befunde behoben): read_skin
uebernimmt wiederholte ! skin:-Header jetzt wie parse_level_file mit dem
letzten Wert vor der ersten Kartenzeile; auch ein leerer letzter Wert
ueberschreibt und faellt auf Default zurueck. Regressionstests im
bestehenden test_read_skin_und_palette_for fuer das default/industrie-
Duplikat und den leeren letzten Wert. Gegenproben: First-wins -> 1 FAIL
mit 'default' != 'industrie'; ignorierter leerer letzter Header -> 1 FAIL
mit 'industrie' != ''; Restores diff-verifiziert. Die toten Einzel-Regexe
RECT/CIRCLE/ELLIPSE sind jetzt tatsaechlich entfernt; die Regeneration
aller fuenf Industrie-PNGs blieb byteidentisch. Zaehler unveraendert:
705/705 Behavior-Checks und 21/21 Unittests.

## Industriebrache als produktives Level 1 (Issue #103)

Der freigegebene 128x128-Entwurf ist produktiv integriert. Level 1 hat
480 s, 3 Symbole, 3 Cops, 6 Passanten, 1-4 Spieler, `polizei_tempo: 1.8`
und `skin: industrie`. `tools/gen_industriebrache.py` validiert Dimensionen,
Marker, zusammenhaengende begehbare Flaechen, das Strassennetz und beide
Umgehungsrouten. Die zentrale Halle `(38,47)-(89,74)` ist 10 Nodes hoch,
West `(8,48)-(22,72)` und Ost `(105,48)-(119,72)` sind 8 Nodes hoch. Der
runde Schornstein steht auf dem Betonpad `(60,16)-(68,24)` mit `R=(64,20)`;
die drei Spruehziele des Levels sind `S=(64,74),(22,60),(80,47)`.

Bestandslevel-Shift (Nutzdaten unveraendert, nach Review PR #106 P2 auch
normalisierte Node-Namen-Streams und Routen): alt Level 1 -> neu Level 2
(Stadtviertel), alt Level 2 -> neu Level 3 (Marktviertel), alt Level 3 ->
neu Level 4 (Nachtlevel). `tools/gen_level_maps.py` schreibt weiterhin
`make_level(variant)` mit den Varianten 1 und 3, nur die Ausgaben sind 2 und
4; `tools/gen_level2.py` wurde zu `tools/gen_level3.py` umbenannt.
Nutzdaten-Hashes vor dem ! seed-Nachtrag:
alt 1 `f419638283884706a70c5b61faa94663ca6296a2daf010ad21c9eb0442b0249f`
= neu 2, alt 2 `85d37ad77de46859651dbfec35ce5a7acbd90c1fcc352fd174fc0b4c13fb8f18`
= neu 3, alt 3 `beae1b9ea77255f3b8d08cf2703e2952144a8bf49d5cb01d71ff1e1c4de6132c`
= neu 4. Minimap-Hashes ebenfalls exakt verschoben:
`264e5a43a9a7725fd639e2f6fb16cf8f60b905e8c2c78eb315373f3db811ebb2` -> Level 2,
`1eca83f61ff2feabace4e516ec06299440433654946870e79b3dc572c9a2c9e4` -> Level 3,
`0680568fd8451c78c45d04c60b4129040bee30b57e34e829474430d009f8548e` -> Level 4.

`F` und `R` werden in `agitator_mapgen/init.lua` aus der Level-Palette gebaut
und verbrauchen kein `math.random`; Geometrie und Materialien stehen in SPEC
12.7. `tools/gen_minimap.py` kennt F-Farben sowie `R`/`R_rim` und zeichnet den
Kranz mit Radius 4 und Zentrum `d2 <= 4`. `street_points()` verwendet zuerst
`collect(4)` und nur bei leerem Ergebnis `collect(0)`; Bestandslevel mit
vorhandenen Punkten bleiben unveraendert. Die Docs-Vorschau unter
`docs/level-entwuerfe/industriebrache/` rendert direkt aus dem Produktiv-
generator; Docs-TXT und produktives Level 1 sind byteidentisch.

Testzahl: 705/705 und 21/21 zu Beginn, 706/706 und 23/23 nach den finalen
Texturen, 712/712 nach F/R, 726/726 und 28/28 nach Level-Shift und End-to-end-
Checks, Stand vor Review PR #106: 729/729 und 28/28. Coverage damals:
Funktionen 288/288 (100 %), Zeilen 4465/4504 (99 %). Gegenueber dem Parent
432fe88 (712 Checks, 4459/4498) sind Nenner und abgedeckte Zeilen je um 6
gestiegen; die 39 bekannten
Restzeilen sind unveraendert. Der Vergleich hatte zuerst echte Shift-
Regressionen an Haus-Tuer, Maler-Seitenschritt und Cop-Wegpunktwechsel
gezeigt; drei gezielte Checks schlossen sie.

Gegenproben mit exakter Attribution und diff-verifizierten Restores:
- Industrie-Perimeter auf alten Node -> genau 1 FAIL (`Industrie-Perimeter
  nutzt Backsteinmauer`), Restore 706/706. Altes Main-Hallentor -> genau 2
  Unittest-FAILs (Gate-Ecke/Warnstreifen + Embedded-Wrapper), Restore 23/23.
- F-Hoehe 8 -> 7 -> genau 3 F-FAILs; R-Schaft `<= 9` -> `< 9` -> genau 3
  R-FAILs; R-Kranz y18 -> y19 -> genau 3 R-FAILs; Restores 712/712.
- Streetpoint-Fallback entfernt -> genau 2 FAILs (`Abstand Level 1:
  Test-Punkte gefunden` und `Issue #103: Streetpoint-Fallback und Marker am
  echten Level`); `draw_chimneys()` entfernt -> genau 2 Unittest-FAILs
  (Committed-Minimaps + Render Factory/Schornstein); falscher Shift
  `((1,1),(3,4))` -> genau 1 Unittest-FAIL (Committed-Levels); Restores
  726/726 und 28/28.
- Haus-Tuer `if door` -> `if false` -> genau 1 FAIL (Haus-Tuer/Pflasterweg,
  tuer=rusticated/facade2); Maler `if pp.free_spot(alt)` -> `if false` ->
  genau 1 FAIL (pos=6000.000,6000.000); Cop-Wegpunkt-Schwelle
  `< COP_WAYPOINT_REACH` -> `< 0` -> genau 1 FAIL (index=1);
  Restores jeweils 729/729.

Deterministischer Komplettlauf ueber `gen_industriebrache.py`,
`gen_level_maps.py`, `gen_level3.py`, `gen_minimap.py` und den Docs-Preview-
Renderer: alle 14 generierten Dateien byteidentisch, keine zusaetzlichen
Aenderungen. Die finalen Industrietexturen und ihre Quellen sind im Commit
5e927ff und in `docs/TEXTURE_SOURCES.md` dokumentiert.

## Review PR #106: vier Befunde behoben

Stand nach diesen vier Review-Fixes: 734/734 Behavior-Checks und 35/35
Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4512/4551 (99 %).
Die 39 bekannten Restzeilen sind unveraendert, der neue Torcode ist vollstaendig
ausgefuehrt.

**P2 Kartenseeds (Commit 4bd57be):** `! seed` ist ein optionaler, pro Karte
stabiler prozeduraler Seed. Industriebrache/Stadtviertel/Marktviertel/
Nachtlevel tragen 1/1/2/3; H-Bau, Baeume und Patrouillenrouten verwenden
`cfg.seed or level_index`, damit Fake-Karten ohne Feld kompatibel bleiben.
Die gepinnten rollierenden Hashes aus main 114bc79 sind Geometrie
2052678371/526787882/1865919884 und Routen 598861076/1894994976/470504527
fuer alt1/neu2, alt2/neu3 und alt3/neu4. Ein zusaetzlicher voller Vergleich
aller normalisierten Node-Namen und Wegpunkte ergab 0 Abweichungen; SHA-256
der Geometriestroeme alt1/neu2 `8e8bd0ae0e963e5ee5385f907ff839404ddb89d62b2357e0cf71b531504afd76`,
alt2/neu3 `b574b3087776d8185d578fca83b766062045ca6917bba9ed340e6592943fec10`,
alt3/neu4 `96c07146cb02c83ce78e84c5e1ab9b8169c32896b51351faaa9a6212dca61c0f`.
Gegenproben: Baum-, Haus- und Routen-Seed auf Index -> je genau 1 FAIL
(Geometrie/Routen); Meta ignorieren -> genau 2 FAILs (Seed-Meta +
Geometrie/Routen); Restores jeweils 731/731.

**P2 Hallentore (Commit 7379530):** Nur F-Regionen mit gueltigem S-Tor werden
hohl gebaut; das Ostwerk ohne S-Tor bleibt massiv. Die Torfindung verlangt
genau einen offenen Aussen-Nachbar und sechs passende F-Zellen (drei breit,
zwei tief) auf einer Seite. Sie schneidet drei Nodes breit, vier Nodes hoch
(`y=1..4`) und zwei Nodes tief frei; `y=5` bleibt Sturz. Die S-Saeule bleibt
als Spruehflaeche erhalten (Industrie: factory_wall auf Node 1, gate_metal auf
Nodes 2-4). Reale Oeffnungen: Sued `(61..63,73..74)`, West `(21..22,61..63)`,
Nord `(81..83,47..48)`. Behavior-Checks pruefen Approach, Boden, Sturz, Breite,
Hoehe, die zwei Tiefenzellen und die solid bleibende vierte seitliche Zelle.
Der Python-Validator spiegelt 18 Tor-/Durchgangszellen und die Regionenlogik. Gegenproben: Massivbau oder Torfindung aus -> je 4 FAILs;
Freischnitt aus, Breite 2, Hoehe 3 oder alle Regionen hohl -> je 3 FAILs;
Restores jeweils 734/734.

**P3 Validator (Commit 48026a7):** Neue Invalid-Grid-Tests fuer
Schornsteinpad, Spruehziel-Erreichbarkeit, Strassennetz, Ost-/Westumgehung
und Hallentor-Oeffnungen. Jede der sechs zugehoerigen Assertions wurde
einzeln deaktiviert; jeweils genau der benannte Test schlug fehl, nach jedem
Restore liefen 35/35 Tests. Zusaetzlich existiert ein Torgeometrie-Test mit
den 18 erwarteten Zellen und der Unterscheidung: Zentral-/Westwerk hohl,
Ostwerk massiv.

**P3 Preview (Commit 48026a7):** Die Legende heisst jetzt `Schotter` statt
`Pflaster`; das PNG wurde neu erzeugt und die Beschriftung bildlich geprueft.
Docs-TXT und produktives Level 1 sind byteidentisch.

Der finale Generatorlauf ueber alle fuenf Skripte veraenderte keine
versionierte Datei; saemtliche Ausgaben blieben byteidentisch.

## Review PR #106 Re-Review: spezifische Tor-Diagnose abgesichert

Stand nach dem Re-Review-Fix: 734/734 Behavior-Checks und 36/36
Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4512/4551 (99 %). Die Coverage ist
unveraendert, weil dieser Fix nur den Python-Validator und seine Tests betrifft.

Die spezifische Pruefung aller 18 Torzellen steht jetzt nach der
Spruehzielpruefung und vor `assert seen == walkable`. Dadurch bleibt die
Spruehziel-Attribution erhalten, waehrend `Hallentor nicht erreichbar` vor der
generischen Mengen-Gleichheit gemeldet werden kann.

Der neue Invalid-Grid-Test `test_validator_erkennt_unerreichbares_hallentor`
blockiert die aeusseren Westwerk-Zugaenge `(23,61..63)` mit `#`, stellt
sicher, dass weiterhin alle 18 Torzellen gefunden werden, und erwartet genau
`Hallentor nicht erreichbar`. Vor dem Fix reproduzierte derselbe Fall die
generische Diagnose `Nicht erreichbare begehbare Zellen (301)`; nach dem Fix
kommt die spezifische Tor-Diagnose.

Gegenprobe: `assert cell in seen` auf `assert True` mutiert -> genau 1 FAIL,
naemlich `test_validator_erkennt_unerreichbares_hallentor`; 36 Tests mit
`FAILED (failures=1)` und keinem ERROR. Restore byteidentisch, danach 36/36
Tests OK. Der komplette Lauf aller fuenf Generatoren veraenderte erneut keine
versionierte Datei; Docs-TXT und produktives Level 1 blieben byteidentisch.

## Doku-Audit PR #106: Legende und SVG-Quellenmetadaten

Stand nach dem Doku-Audit: 734/734 Behavior-Checks und 37/37 Unittests; Coverage
Funktionen 288/288 (100 %), Zeilen 4512/4551 (99 %). Die Lua-Coverage ist
unveraendert, weil dieser Fix nur Doku, SVG-Metadaten und Python-Tests betrifft.

In `docs/level-entwuerfe/industriebrache/README.md` heißt `F` jetzt Fabrikhalle
mit Sheddach, mit gueltigem S-Tor hohl und sonst massiv; `S` ist als
Spruehflaeche am Hallentor mit erhaltener S-Saeule beschrieben.

Die vier Ableitungsskripte fuer Beton, Schotter, Hallentor und Sheddach
schreiben die Quellen jetzt dauerhaft in `title`/`desc`: Beton mit rejon,
Openclipart-URL, Künstler-URL und Public Domain; Schotter, Hallentor und
Sheddach zusaetzlich mit dem Hinweis "From an image on opengameart.org shared
by Scouser". Die Backstein-Textur hatte die Pflichtangaben bereits. Die
Haupt-Wrapper aller vier Ableitungen sowie die Alternativ-Wrapper bei Hallentor
und Sheddach wurden regeneriert; die produktiven Haupt-SVGs sind byteidentisch
mit ihren Wrappern. Saemtliche PNG-Payloads, produktiven PNGs,
Vorschaubilder und Original-SVGs blieben unveraendert. Ein zweiter kompletter
Regenerationslauf veraenderte keine versionierte Datei.

Der neue Test `test_sqlquellenmetadaten_in_title_und_desc` prueft die
Pflichtangaben in `title`/`desc` fuer fuenf extern abgeleitete Texturen, jeweils
in produktiver SVG und Wrapper. Gegenproben: `rejon` im produktiven
Beton-SVG entfernt -> genau 1 FAIL im neuen Test; `Scouser` im Schotter-Wrapper
entfernt -> genau 1 FAIL im neuen Test. Beide Laeufe: 37 Tests mit
`FAILED (failures=1)` und keinem ERROR. Restores byteidentisch, danach 37/37
Tests OK.

## Nutzer-Feedback PR #106: beidseitige Hallentor-Rahmen ohne Warnstreifen

Stand nach dem Hallentor-Feedback: 734/734 Behavior-Checks und 38/38
Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4523/4562 (99 %).
Die 39 bekannten Restzeilen sind unveraendert.

Auf das native Bildschirmfoto hin entfaellt der gelb-schwarze Warnstreifen
bei y=52..57 aus `hallentor_v2`. Die `S`-Saeulen `(64,74)`, `(22,60)` und
`(80,47)` sowie ihre Gegenseiten `(60,74)`, `(22,64)` und `(84,47)` bestehen
jetzt auf y=1..4 durchgehend aus `gate_metal`: drei Tore, zwei Seiten und
vier Nodes ergeben 24 Metall-Nodes. Die 18 Durchgangszellen bleiben als
3x4x2-Oeffnungen frei und erreichbar; y=5 gehoert nicht zum Metallrahmen.

`gate_geometry` im Python-Generator liefert Oeffnungen und sechs Rahmenzellen;
der Validator verlangt beide Anzahlen. Der neue Test
`test_validator_erkennt_fehlenden_hallentor_rahmen` setzt `(60,74)` auf `.` und
erwartet `Hallentor-Rahmen` mit vier statt sechs Zellen. Der Texturtest heisst
jetzt `test_gate_metal_ecke_und_unterer_abschluss` und pinnt die Pixel;
zusaetzlich verbietet er die Warnfarbe im ganzen Band y=52..57.

Gegenproben mit exakter Attribution:
- Validator-Assertion deaktiviert -> genau 1 Unittest-FAIL im neuen
  Rahmentest, 38 Tests mit `FAILED (failures=1)` und keinem ERROR.
- Rahmenhoehe y=1..4 auf y=2..4 mutiert -> genau 5 Behavior-FAILs (Zaehler
  gate=18, finale Textur und drei Tore), 729/734.
- Gegenseitenregistrierung auf die S-Zelle mutiert -> genau 5 Behavior-FAILs
  (Zaehler gate=12, finale Textur und drei Tore), 729/734.
- Gelbe Pixel bei (0,54) und in der verstaerkten Bandprobe bei (63,57)
  eingefuegt -> je genau 1 Unittest-FAIL im Texturtest, 38 Tests mit
  `FAILED (failures=1)` und keinem ERROR.

Alle Restores waren byteidentisch und danach gruen; der gesamte versionierte
Stand nach allen Proben entsprach exakt dem gruenen Fix. Native Luanti ist
fuer eine neue Sichtpruefung nicht verfuegbar; Geometrie und Material wurden
mit Lupa und Projekt-Stubs verifiziert, nicht als neuer nativer Screenshot.

## Nutzer-Feedback PR #106: vier Schotterhügel als Sichtschutz

Stand nach den vier äußeren Hügeln: 735/735 Behavior-Checks und 40/40
Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4542/4581 (99 %).
Die 39 bekannten Restzeilen sind unveraendert.

In den freigegebenen vier äußeren Kartenecken liegen jetzt Schotterhügel mit
Zentren `(14,18)`, `(114,18)`, `(14,110)` und `(114,110)`, Radius 6 und
113 Zellen je Kegel (452 insgesamt). Das neue Kartenzeichen `h` wandelt
nur bisherige `.`-Zellen um; Straßen, Grünflächen, Marker und Perimeter
blieben kollisionsfrei. Default-Skin und Industrie-Skin verwenden `cobble`
bzw. `gravel`. Lua und Python berechnen die Höhe übereinstimmend als
Manhattan-Abstand zum nächsten Nicht-`h`-Nachbarn, begrenzt auf 6.
`BUILD_MAX_Y=21` lässt auch den Raum über den Hügeln zu.

Der Validator verlangt vier Komponenten, den exakten Fussabdruck und
Maximalhöhe 6. Für die 2D-Reachability zählt `h` nicht als frei begehbare
Fläche; die bestehenden Road-/Reachability-Prüfungen bleiben grün. Minimap
und Preview haben eigene `h`-Farben. Der
Preview-Text verwendet ASCII `Schotterhuegel`, weil die Fallback-Schrift das ü
als Fehlersymbol darstellte.

Neu sind zwei Unittests für die Geometrie und die Erkennung eines
fehlenden Hügels sowie ein Behavior-Check für alle vier Zentren, Kanten und
die Luft ab y=7. Ein
unabhängiger temporärer Vollvergleich prüfte alle 452 Spalten: Boden und
jede Höhe bestand aus `gravel`, direkt darüber lag Luft; der erweiterte
Lauf endete mit 736/736 inklusive dieses Zusatzchecks.

Gegenproben mit exakter Attribution:
- Komponenten-Assertion deaktiviert -> genau 1 Unittest-FAIL im neuen
  Fehlender-Hügel-Test, 40 Tests mit `FAILED (failures=1)` und keinem ERROR.
- Lua-Standardhöhe 6 auf 7 mutiert -> genau 1 Behavior-FAIL im Hügelcheck,
  734/735.
- Hügelmaterial auf `ground_default` mutiert -> genau 1 Behavior-FAIL,
  734/735.
- Hügelbau mit `if false` deaktiviert -> genau 1 Behavior-FAIL, 734/735.

Alle Restores waren byteidentisch und danach gruen. Preview und Minimap
wurden bildlich geprüft; eine neue native Luanti-Sichtprüfung war nicht
verfuegbar.

## Nutzer-Feedback PR #106: zwei kleinere Schotterhügel beim Spawn

Stand nach den zwei kleinen Hügeln: 736/736 Behavior-Checks und 42/42
Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4548/4587 (99 %).
Die 39 bekannten Restzeilen sind unveraendert.

In den beiden Betonflächen links und rechts von `P=(64,104)` liegen jetzt
zwei zusätzliche kleine Hügel mit Zentren `(46,95)` und `(82,95)`. Das neue
Kartenzeichen `k` steht für Radius 4, maximal 4 Nodes Höhe und 49 Zellen je
Hügel (98 zusätzlich). Zusammen mit den vier unveränderten `h`-Hügeln sind
es 550 Zellen in sechs Komponenten. Nur bisherige `.`-Zellen wurden
umgewandelt; die Fussabdrücke hatten keine Kollisionen. Spawn, Straßen,
Grünflächen, Marker und Perimeter bleiben unverändert.

Lua und Python verwenden für `h` und `k` dieselben Materialien, aber
zeichenabhängige Höhenlimits 6 beziehungsweise 4. Der Validator meldet
fehlende große und kleine Hügel getrennt (`Vier grosse Schotterhuegel` und
`Zwei kleine Schotterhuegel`), prüft die exakten Fussabdrücke und beide
Höhenlimits. Für die 2D-Reachability zählt weder `h` noch `k` als frei
begehbare Fläche; die Road-/Reachability-Prüfungen bleiben grün. Minimap
und Preview haben Farben für beide Zeichen; der kleine Preview-Eintrag
lautet ASCII `kleiner Huegel`.

Der Geometrie-Test wurde auf alle sechs Hügel erweitert. Neu sind
Invalid-Grid-Tests für einen fehlenden und einen zu hohen kleinen Hügel, ein
Behavior-Check für beide kleinen Zentren, Kanten und Luft ab y=5 sowie
`k`-Prüfungen im Minimap-Skintest. Ein unabhängiger temporärer
Vollvergleich prüfte alle 550 Spalten: Boden und jede Höhe bestanden aus
`gravel`, direkt darüber lag Luft; der erweiterte Lauf endete mit 737/737
inklusive dieses Zusatzchecks.

Gegenproben mit exakter Attribution:
- Große Komponenten-Assertion deaktiviert -> genau 1 Unittest-FAIL im
  Fehlender-großer-Hügel-Test, ohne ERROR.
- Kleine Komponenten-Assertion deaktiviert -> genau 1 Unittest-FAIL im
  Fehlender-kleiner-Hügel-Test, ebenfalls ohne ERROR.
- Validator-Höhenlimit `k` von 4 auf 5 mutiert -> genau 1 Unittest-FAIL
  im Zu-hoher-kleiner-Hügel-Test.
- Lua-Höhenlimit `k` von 4 auf 5, Material auf `concrete` oder Bau nur für
  `h` mutiert -> jeweils genau 1 Behavior-FAIL im Kleine-Hügel-Check, 735/736.

Nach jeder Probe folgte ein grüner Restore; damals waren 42/42 Unittests
und 736/736 Behavior-Checks grün. Der Hash-Vergleich aller versionierten
Dateien war nach allen Proben byteidentisch mit dem grünen Fix. Preview und
Minimap wurden bildlich geprüft; eine neue native Luanti-Sichtprüfung war
nicht verfuegbar.

## Review PR #106: Fussabdruck-Regressionstest

Stand nach dem Fussabdruck-Fix: 736/736 Behavior-Checks und 43/43 Unittests;
Coverage Funktionen 288/288 (100 %), Zeilen 4548/4587 (99 %). Die 39 bekannten
Restzeilen sind unveraendert.

## Coverage-Stand 2027-01-02 (vor Release-Tag)

Gemessen auf `main` (ohne offenes PR #175) via `python3 tools/coverage.py`:
**Funktionen 323/323 (100 %), Zeilen 5751/5791 (99 %) — 40 Restzeilen**,
Behavior 903/903. Coverage-Modus ist ENV-lokal (`KUEKEN_COVERAGE=1`) und nach
dem Lauf wieder deaktiviert; normale Testlaeufe bleiben schnell.

Das intensive Re-Review zu Head `4354053` fand kein P2-Korrekturproblem, aber
eine P3-Testluecke: Das Deaktivieren der exakten Fussabdruck-Assertion blieb
bisher ohne Testfehler. Ein neuer Invalid-Grid-Test verschiebt deshalb den
ersten großen Hügel von `(14,18)` nach `(15,18)`. Dabei bleiben 113 Zellen
dieses Hügels, insgesamt 452 `h`- und 98 `k`-Zellen, vier große und zwei
kleine Komponenten sowie 550 Höhenzellen erhalten. Der aktuelle Validator
meldet dazu exakt `Schotterhuegel-Fussabdruecke`.

Gegenprobe: Die Mengenprüfung wurde durch eine blosse Prüfung auf 550
Höhenzellen ersetzt. Die direkte Probe endete dann mit `VALIDATION_ACCEPTED`;
die vollständige Suite meldete genau einen FAIL im neuen Test für den
verschobenen Fussabdruck, `FAILED (failures=1)` und kein ERROR. Der
Restore war byteidentisch und anschließend 43/43 grün; der Hash-Vergleich
aller versionierten Dateien zeigte keine Abweichung.

Nur der Python-Test und die Doku wurden geändert. Karte, Lua-Builder,
Behavior-Checks und Coverage bleiben unverändert.

## Level 5 Stadtpark: produktiv aktiviert

Stand bei der Aktivierung: 744/744 Behavior-Checks und 46/46 Unittests; Coverage
Funktionen 288/288 (100 %), Zeilen 4551/4590 (99 %). Die 39 bekannten
Restzeilen sind unveraendert.

Der Stadtpark ist als finales Level 5 produktiv eingebunden. `tools/gen_stadtpark.py`
ist der einzige Karten-Generator und schreibt ausschließlich
`mods/agitator_mapgen/levels/level5.txt`. `tools/gen_minimap.py` erzeugt die
produktive Level-5-Minimap. Die dynamische Level-Liste umfasst
jetzt fünf Einträge; Menu, Auto-Advance von Level 4 zu Level 5 und finaler Sieg
nach Level 5 sind durch Behavior-Checks abgesichert.

Das Layout nutzt vorhandene Kartenzeichen: asphaltierter Patrouillenring und
zwei Kreuzachsen, Wiesen, 27 Bäume, runder Zentralplatz, Rund- und
Diagonalwege, Café/Pavillon/Gartenhaus als drei H-Regionen sowie acht
verteilte Sprühwände und 14 Laternen. Der Spawn liegt bei `(64,88)`. Die
aktiven Metadaten sind 420 Sekunden, 8 Symbole, 7 Cops, 18 Passanten, Abstand
24, 2–6 Spieler, Seed 5, Mittag, Polizei-Tempo 2.0 und Default-Skin.

Der Zeichenraster-Validator bestätigt 4.800 zusammenhängende Asphaltzellen und
15.450 zusammenhängende Zeichenraster-Zellen, freie 5×5-Umgebungen aller
C/N/P-Marker und erreichbare Sprühziele und Laternen. Die acht S-Marker haben
mindestens 25,08 Nodes Abstand. Ein fester Kapazitätszeuge mit drei
Haus-Eckzellen und sechs S-Positionen belegt neun gültige Wandplätze mit
mindestens 24,41 Nodes Abstand; bei acht erforderlichen Symbolen bleibt damit
eine Reserve. Die Abstandsregel ist strikt `> 24`, weil das Spiel auch genau
24 ablehnt.

Der Post-Build-Voxelcheck in `tools/behavior_test.py` bewertet dagegen die
gebaute Geometrie mit solidem Boden auf y=0 und Luft auf y=1/y=2. Er bestätigt
15.527 freie Voxelzellen, die vollständig vom Spawn aus erreichbar sind,
einschließlich der Innenräume von Café, Pavillon und Gartenhaus. Die Zugänge
zu Café und Pavillon laufen jetzt von z=29 bis z=33 und erzeugen Türen bei
(44,28) und (84,28); das Gartenhaus behält seine Tür bei (44,103).

Die Generator-Tests reproduzieren jetzt alle fünf produktiven TXTs und
Minimaps. Drei Stadtpark-Tests sichern die produktive TXT, die
Sprühflächen-Reserve und die Minimap-Verarbeitung. Acht zusätzliche
Behavior-Checks prüfen Level-Meta, Marker/Route, Spawn und acht gebaute
Sprühwände, drei Gebäude samt Gartenhausweg, Menu/Minimap, Auto-Advance,
Türen/Innenräume und das gesamte freie Voxelgitter. Die Gegenprobe mit den
alten z=30-Zugängen erzeugte genau zwei FAILs: 15.525 freie, aber nur 15.381
erreichbare Voxelzellen und 144 unerreichbare Innenraumzellen. Mit z=29 sind
744/744 Checks grün. Die vier Bestands-TXTs und Minimaps blieben
byteidentisch.

Wasser, Spielgeräte, Bänke und eigene Café-/Pavillon-/Gartenhaus-Builder sind
bewusst nicht enthalten. Der User hat den Stadtpark inzwischen als spielbar
bestätigt. Zusätzliche native Collision-, Lighting- oder automatisierte
Gameplay-Tests wurden nicht von mir durchgeführt; Geometrie und Ablauf sind mit
Python, Lupa und dem produktiven Minimap-Renderer geprüft.

## Level 6 Altstadt: produktiv aktiviert

Historischer Stand vor Maler-Review und Türschließung: 755/755 Behavior-Checks
und 52/52 Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4551/4590
(99 %). Die 39 bekannten Restzeilen sind unveraendert.

Die Altstadt ist als finales Level 6 produktiv eingebunden. `tools/gen_altstadt.py`
schreibt ausschließlich `mods/agitator_mapgen/levels/level6.txt`; `tools/gen_minimap.py`
erzeugt die produktive Level-6-Minimap. Menu, Auto-Advance von Level 5 zu Level 6
und der finale Sieg nach Level 6 sind durch Behavior-Checks abgesichert. Die
aktiven Metadaten sind 420 Sekunden, 7 Symbole, 8 Cops, 25 Passanten, Abstand
20, 3–8 Spieler, Seed 6, Tageszeit 0.75, Polizei-Tempo 3.0 und Default-Skin.

Sechs versetzte, fünf Nodes breite `-`-Gassenzüge bilden ein zusammenhängendes,
verwinkeltes Netz. Die Rechteckzerlegung erzeugt 41 H-Regionen mit 9.740
H-Zellen (rund 59,4 % der Karte), dazu 28 S-Fassaden und 14 Laternen. Der Spawn
liegt bei `(66,64)`; alle 34 P/C/N-Marker haben freie 5×5-Strassenzonen und alle
acht C-Marker eine Patrouillenroute. Der Zeichenraster-Validator bestätigt
6.094 zusammenhängende Zellen und 24 Kapazitätszeugen mit paarweise strikt
mehr als 20 Nodes Abstand für sieben erforderliche Symbole.

Die Rechteckform verhindert mehrzellige Wandringe. Hofbaumberechtigte Rechtecke
haben keine Seite von genau fünf Nodes, damit das automatische 3×3-Baumlaub
keine Innenhöfe abriegelt. Gewählte Türanflüge verwenden `X` statt `,`: Die
Türsuche akzeptiert beide Zeichen, die Poster-Kandidaten nur `,`. Dadurch
versperren Werbetafeln die Türen nicht auf y=2; die Türwahl bleibt nachweislich
unverändert. Der Post-Build-BFS bestätigt alle 41 Türen, 35 Innenraumzeugen und
13.390 freie Voxelzellen, die vollständig vom Spawn erreicht werden.

Sechs Altstadt-Generator-Tests sichern TXT/Minimap, Rechteck- und Baumgeometrie,
posterfreie Türanflüge, Marker, Gassen und Sprühflächen-Reserve. Elf neue
Behavior-Checks decken Meta, sämtliche Routen, Spawn/S/L/H-Bau, Türen,
Innenräume, gesamtes Voxelgitter, Menu, Auto-Advance und Finalsieg ab. Die
Mutation `polizei_tempo: 2.9` erzeugte genau einen FAIL im Meta-Check (754/755).
Das Öffnen des `X`-Anflugs bei `(81,49)` zu `,` erzeugte genau drei FAILs für
Türen, Innenräume und Gesamt-BFS (752/755; 13.389 freie, 13.303 erreichte und
86 unerreichbare Zellen). Beide Restores waren byteidentisch und anschließend
wieder 755/755 grün.

Zwei komplette Regenerationsläufe ließen das Hash-Manifest aller Repo-Dateien
unverändert; alle fünf Bestands-TXTs und Minimaps blieben byteidentisch. Die
Minimap wurde bildlich geprüft. Native Luanti-, Collision-, Lighting- und
automatisierte Gameplay-Tests wurden nicht durchgeführt; Geometrie und Ablauf
stammen aus Python, Lupa und den Projekt-Stubs. Ein User-Playtest der Altstadt
steht noch aus.

## Review PR #110: Maler-Spawn mit lokaler Route

Historischer Stand nach dem Maler-Review, vor der Türschließung: 758/758
Behavior-Checks und 52/52 Unittests; Coverage Funktionen 288/288 (100 %),
Zeilen 4557/4596 (99 %). Die 39 bekannten Restzeilen sind unveraendert,
`painter_path.lua` ist mit 102/102 Zeilen wieder vollstaendig ausgefuehrt.
Die folgende 28-Fassaden-Probe bezieht sich auf diese damalige Kartengeometrie.

Der Review reproduzierte an Level 6 freie Maler-Spawns in großen H-Innenräumen.
Bei diesen lag der einzige Ausgang außerhalb der lokalen Start-/Ziel-Box. Die
globale Voxel-Konnektivität war trotz fehlender lokaler Route gegeben; nach 60 s
entfernte der Timeout-Fallback das Symbol aus der Entfernung. `summon_near`
ruft `find_spawn_pos` deshalb jetzt mit Route-Präferenz auf. Innerhalb von bis
zu 48 Spawn-Versuchen wird jeder freie Kandidat mit der realen BFS geprüft und
der erste Kandidat mit Route verwendet. Hat keiner eine Route, bleibt der erste
freie Kandidat mit Direktlauf und Timeout-Fallback erhalten. Der bisherige
Aufruf ohne dritten Parameter verwendet weiterhin 24 Versuche und liefert den
ersten freien Kandidaten. Karten und Generatoren wurden nicht geändert.

Drei neue Behavior-Checks verwenden die gebaute Level-6-Voxelwelt und die
produktive `summon_near`-/`on_step`-Logik. Deterministische Zufallswerte erzeugen
zuerst den Review-Spawn `(4.194982, 28.726544)` im H-Inneren ohne Lokalroute,
danach den freien Ersatzspawn `(21, 9)` mit einer 19 Nodes langen Route. Die
Fixture prüft auch den Legacy-Aufruf ohne Route-Präferenz. Die Anfahrtssimulation
verlangt das Übertünchen in weniger als 0,8 Nodes Abstand und vor dem
60-s-Timeout statt der bisherigen Fernlöschung.

Eine zusätzliche gepaarte Probe der Spawn-Funktion über alle 28 S-Fassaden mit
je 100 deterministischen Versuchen (2.800 Paare) reduzierte fehlende Lokalrouten
von 1.322 auf 0; alle 1.322 früheren Fehlerfälle fanden eine Route. Die längste
neue Route maß 47,999 Nodes, keine überschritt 96 Nodes (60 s bei Tempo 1,6).
Damit bleiben auch Anfahrt und 20 s Malzeit im bisherigen Timeout-Rahmen.

Gegenproben am finalen Teststand: Sowohl die produktiven Dateien vor dem Fix
als auch die Mutation der Route-Versuchszahl auf einen einzigen Versuch
erzeugten genau dieselben zwei FAILs (756/758): Spawnwechsel und Nah-Anfahrt
schlugen fehl, die Fixture blieb grün. Die Fernlöschung erfolgte bei 7,701594
Nodes nach 60 s. Beide Restores waren byteidentisch, danach wieder 758/758 grün.
Native Luanti-Collision- oder Gameplay-Tests wurden nicht durchgeführt; Tests
und Probe stammen aus Lupa und den Projekt-Stubs, ein User-Playtest steht weiter
aus.

## Nutzer-Feedback PR #110: Engstellen und Haustüren geschlossen

Historischer Stand nach Engstellen und Haustüren: 759/759 Behavior-Checks
und 54/54 Unittests; Coverage Funktionen 288/288 (100 %), Zeilen 4574/4613
(99 %). Die 39 bekannten
Restzeilen sind unveraendert.

Der Generator schließt jetzt alle Ein-Zellen-Lücken zwischen H-Blöcken in
beiden Richtungen. Zwei Durchläufe füllen 312 plus 8 Zellen, insgesamt 320.
Aus 41 Rechtecken werden 16 zusammengezogene H-Regionen mit 10.060 H-Zellen;
vier Regionen bleiben rechteckig. Die 28 S-Fassaden, 14 Laternen, 34 P/C/N-
Marker und 24 Kapazitätszeugen bleiben erhalten. Das Zeichenraster ist mit
5.774 Zellen vollständig zusammenhängend, `X`-Türanflüge entfallen vollständig.

Das neue Meta `house_doors` hat Default `open`, wodurch die Bestandslevel ihre
bisherige Geometrie behalten. Level 6 verwendet `closed`: Statt Luftöffnungen
und Pflasterwegen setzt der Mapgen 16 solide Türpaare aus `door_lower` und
`door_upper` erst nach den Werbetafeln. Eigene SVG-Quellen und der deterministische
Generator `tools/gen_altstadt_texturen.py` erzeugen die beiden 64x64-PNGs; die
Bildprüfung bestätigt eine geschlossene Holztür mit Steinrahmen, Vierfachfenster
und genau einem Griff. Die deutsche Übersetzung liegt in `locale/*.de.tr`
(englische Quellsprache im Code, siehe TECHNISCHES_SPEC Abschnitt 19).

Nur elf Regionen haben einen Stamm und eine vollständige 3x3-Krone innerhalb
ihrer H-Region und behalten ihren Hofbaum. Der Post-Build-BFS zählt 13.953
freie Voxelzellen: 5.774 erreichte Außen-/Wegzellen und 8.179 absichtlich
geschlossene H-Innenzellen. Keine Außenzelle ist unerreichbar. Die drei
Maler-Regressionstests aus dem vorherigen Review bleiben grün. Für die neue
Geometrie verwendet die Route-Suche 96 statt 48 Versuche; die wiederholte
28-Fassaden-Probe reduziert fehlende Lokalrouten von 1.715 auf 0 von 2.800,
bei maximal 36,792 Nodes und keiner Route über 96 Nodes. Der Legacy-Aufruf
bleibt bei 24 Versuchen.

Mutationsproben: Das Deaktivieren von `close_narrow_gaps` scheitert im
Generator mit `Enge H-Luecken`, ohne die TXT zu schreiben. Das Öffnen einer
einzelnen Zelle `(41,1)` erzeugt genau zwei FAILs für H-Zellen/Lücken und
Außen-BFS (757/759). `door_lower` zu `air` erzeugt genau einen FAIL im
Türcheck (758/759). Deaktivierte Baum-Sicherheit erzeugt genau drei FAILs für
S-Wand, Baumzahl 16 statt 11 und Außen-BFS (756/759). `tries = 1` erzeugt
genau zwei Maler-FAILs (757/759). Alle Restores waren byteidentisch, danach
wieder 759/759 grün. Zwei Bildprüfungen bestätigen die
Türtextur und die Minimap ohne schmale Restwege. Native Luanti-Tests und der
User-Playtest stehen weiter aus.

## Nutzer-Feedback PR #110: Zweigeschossige Fachwerkaltstadt

Aktueller Stand: 761/761 Behavior-Checks und 56/56 Unittests; Coverage
Funktionen 288/288 (100 %), Zeilen 4624/4663 (99 %). Die 39 bekannten
Restzeilen sind unveraendert; `agitator_mapgen/init.lua` ist mit 910/913 und
`agitator_nodes/init.lua` mit 106/106 Zeilen erfasst.

Level 6 verwendet jetzt `skin: altstadt` und `house_floors: 2`. Ohne die
Hoehenangabe bleiben zwei bis vier zufaellige Geschosse zu je vier Nodes; der
Zufallswert wird auch bei fester Hoehe weiter gelesen, damit Wandfarben,
Werbetafeln und die uebrige deterministische Folge stabil bleiben. Die 1.828
Altstadt-Aussenwandzellen haben Fachwerk auf y=5, Gesims auf y=8, Dach auf
y=9 und Luft auf y=11. Der zweite Dachring liegt auf y=10. Grundriss,
Tuerpositionen, 13.953 freie Voxelzellen und der Aussen-BFS mit 5.774
erreichten und 8.179 geschlossenen Zellen bleiben unveraendert. Die
Bestandslevel-Regressionen bleiben grün.

Der neue Skin enthaelt eine eigene Fachwerkfassade aus hellem Putz, dunklen
Balken und polygonalen Diagonalstreben. Vier eigene 64x64-Fenstertexturen
bilden klare Scheiben, Vorhaenge, dunkle Reflexionen und warmes Licht ab;
die Warmlichtvariante hat `light_source = 6`. Alle vier Arten kommen auf y=3
und y=7 in beiden Geschossen vor. Die Zaehlung je Erd-/Obergeschoss betraegt:
klar 196/141, Vorhang 197/147, dunkel 144/172, warm 66/144. Auch die 28
S-Spruehwaende verwenden auf y=2..4 Fachwerk ueber dem rustizierten Sockel.
`tools/gen_altstadt_texturen.py` reproduziert sieben PNGs aus eigenen SVG-
Quellen; die Bildpruefung der Einzelkacheln und einer zusammengesetzten
zweigeschossigen Fassade zeigte keine Ubergangs- oder Renderingfehler. Die
Altstadt-Minimap nutzt weiter die Default-Farben und bleibt byteidentisch.

Zwei neue Behavior-Checks pinnen Geschosshoehe/Material und alle vier
Fensterarten in beiden Etagen. Zwei neue Unittest-Methoden pruefen sichtbare
Texturvarianten und volle SVG-Formabdeckung; der Reproduzierbarkeitstest
umfasst jetzt alle sieben Altstadt-PNGs. Vier Mapgen-Mutationen erzeugten je
genau einen passenden FAIL (760/761): drei Geschosse, Fassadenmaterial statt
Fachwerk, entfernte Klarglasvariante und verschobene Fensterhoehe. Alle
Restores waren byteidentisch und anschließend 761/761 grün. Das Entfernen der
Polygon-Erkennung erzeugte genau einen Reproduzierbarkeits-FAIL und vier
erwartete Polygon-subTest-FAILs (`FAILED (failures=5)`); der Restore war
byteidentisch und danach 56/56 grün. Native Luanti-Tests und der User-
Playtest stehen weiter aus.

## Review-Vorbereitung PR #110: Holz aufgehellt und Ressourcen bereinigt

Aktueller Stand bleibt 761/761 Behavior-Checks und 56/56 Unittests; Coverage
Funktionen 288/288 (100 %), Zeilen 4624/4663 (99 %). Das Fachwerkholz wurde von
fast Schwarz auf warme Brauntoene aufgehellt: Hauptbalken und Fensterkanten
`#4a3b2d`, Diagonalstreben `#55432f`, kleinere Streben `#5f4a35`, Highlight
`#6b5138` und Mittelpfosten `#524031`. Die Farbtests pinnen diese Werte; der
Vorher/Nachher-Vergleich der Einzelkacheln und der zusammengesetzten Fassade
zeigte einen ausgewogenen Kontrast ohne stoerende Uebergaenge.

Von 70 Dateien unter `docs/textur-beispiele/industriebrache/` wurden 45 alte
Alternativvarianten, Vergleichsbilder und Vorschaubilder entfernt. 25 finale
Quell-, Original- und Lizenzdateien bleiben erhalten. Die vier Ableitungsskripte
erzeugen nur noch die produktiven PNG-/SVG-Paare; Crop-, Blend- und
Renderfunktionen blieben unveraendert. Beton, Hallentor und Sheddach wurden in
einer temporaeren Kopie offline neu abgeleitet und waren pixelidentisch mit den
finalen und produktiven Texturen. Beim Schotter wurde der Wrapper ebenfalls
pixelidentisch geprueft; das nicht committete 13,3-MB-Original wurde nicht
heruntergeladen. Es entstanden keine der entfernten Dateien neu, und keine
Textreferenz zeigt auf einen geloeschten Dateinamen.

`docs/README.md` fuehrt jetzt sowohl die weiter genutzte produktive
Level-1-Draufsicht unter `level-entwuerfe/` als auch die finalen Texturquellen
unter `textur-beispiele/`. Die `QUELLE.md`-Dateien und `TEXTURE_SOURCES.md`
beschreiben nur noch die behaltenen Dateien und ihre Lizenznachweise.

Zwei komplette Regenerationsläufe über die reduzierten 262 Repo-Dateien waren
hash-identisch. Level 1–5, alle Minimaps und die produktiven Industrie-Texturen
blieben unverändert; die Industrie-Doku-TXT ist weiter byteidentisch mit Level 1.

## Review PR #110: NPC-Reachability und Maler-Testindex

Aktueller Stand: 768/768 Behavior-Checks und 56/56 Unittests; Coverage
Funktionen 296/296 (100 %), Zeilen 4730/4769 (99 %). Die 39 bekannten
Restzeilen sind unveraendert; `agitator_npcs/wander.lua` ist mit 209/209
Zeilen vollstaendig ausgefuehrt.

Der eigene Vorher-Lauf mit den realen NPC-Funktionen und der gebauten
Level-6-Geometrie reproduzierte den P2: 414/1250 Spawns waren ungueltig
(353 versiegelt, 61 ausserhalb der Karte), bei 5000 Wanderzielen waren es
3276 (2445 versiegelt, 831 ausserhalb). `is_reachable_spot` prueft jetzt
Fuss-/Kopfraum, tragenden Boden, Kartengrenzen und Koerperhoehe. Eine pro
Level gecachte Voxel-BFS startet am `P`-Spielerspawn; Heimat und Ziel muessen
in ihrer Komponente liegen. `spawn_civilians` invalidiert den Cache und
speichert den Level-Index am Entity. Auch der Basis-Fallback und der
Wander-Fallback verwenden diese Pruefung. Auch das Ausweichziel nach einer
90-Grad-Drehung wird validiert. Der P3 ist korrigiert: Der
Maler-Test ermittelt die Kartenposition mit `map_char6` aus den gerundeten
Spawn-Koordinaten und pinnt ausdruecklich Zelle `(4,29)` statt fest
`rows[29]:sub(5, 5)` zu lesen.

Die Suite enthaelt sieben neue Level-6-Checks fuer Außen-/Innenzellen,
versiegelte Spawn-Basis, Kartenrand und ungueltige Navigationskontexte,
fehlenden Boden an N-Marker und P-Spawn, gueltige und ungueltige
Ausweichziele sowie 250 deterministische Spawns und 1000 Wanderziele gegen
die unabhaengige Außen-BFS. Ein zusaetzlicher grosser Lauf mit 50 Seeds
geprueft 1250 Spawns und 5000 Wanderziele: 0 ungueltige Positionen, 768/768
gruen.

Mutationsmatrix (acht Proben): Entfernte Spawn-Kandidatenpruefung -> genau 2 FAILs
(765/767); entfernter Basis-Fallback -> 1 (766/767); entfernter
Wanderziel-Check -> 1; entfernter Boden-Check -> 1; entfernte Bounds -> 1;
entfernte Ziel-Komponentenmitgliedschaft -> 3 (764/767); deaktivierter
P-Anker -> 2 (765/767); falscher Maler-Erwartungswert z=28 -> 1. Alle
Restores waren byteidentisch und anschließend 767/767 gruen. Die ergaenzende
Probe mit deaktivierter Ausweichziel-Pruefung erzeugte genau einen FAIL
(767/768); auch dieser Restore war byteidentisch und danach 768/768 gruen.
Neun Generatorlaeufe fuer Level 1-6, Minimaps, Industrie-/Altstadt-Texturen und
Industrie-Vorschau veraenderten keine der 262 getrackten Dateien; die
Industrie-Doku-TXT blieb byteidentisch mit Level 1. Native Luanti-Tests und
der User-Playtest stehen weiter aus.

## Level 7 Plattenbau-Siedlung: 192x192 produktiv aktiviert

Aktueller Stand: 778/778 Behavior-Checks und 67/67 Unittests (61 Generator-
und Decoder-Tests plus 6 Coverage-Tests); Coverage Funktionen 296/296
(100 %), Zeilen 4753/4792 (99 %). Die 39 bekannten Restzeilen sind
unveraendert; `agitator_mapgen/init.lua` ist mit 934/937 und
`agitator_nodes/init.lua` mit 108/108 Zeilen erfasst. Luacheck meldet 0
Warnungen/0 Fehler in 24 Dateien, Pyflakes ist sauber und der native
Lua-Detection-Test besteht 12/12.

`tools/gen_plattenbau.py` schreibt ausschliesslich `level7.txt` mit 540 s,
9 Symbolen, 12 Cops, 35 Passanten, 4-10 Spielern, `abstand: 15`, Seed 7 und
Skin `plattenbau`. Zwoelf Strassenachsen (sechs je Richtung) mit Zentren bei
4/42/80/118/156/188 bilden 25 rechteckige H-Regionen mit 12.009 H-Zellen;
dazwischen liegen 13.539 `,`-Platzzellen. Spawn ist `(80,80)`, hinzu kommen
32 S-Ziele, 20 Laternen und 48 P/C/N-Marker. Alle 32 S-Positionen bilden
einen Kapazitaetszeugen mit paarweise strikt mehr als 15 Nodes Abstand, also
Reserve fuer neun Symbole. Der Python-Validator bestaetigt 24.039
zusammenhaengende Zeichenraster-Zellen. Neun Generator-Tests decken
TXT-Reproduktion,
Rechtecke/Tueren, Marker, Strassen, Spruehflaechen, Minimap und Textur ab;
Invalid-Grids loesen fehlende Bloecke/Markerzonen, unerreichbare S-Ziele,
fehlende Haustueren, getrennte Strassen und zu geringe Reserve mit exakter
Meldung aus. Zusammen mit zwei Texturtests liefen die fokussierten elf
Tests gruen.

Level 7 ist 192x192 und beginnt bei Origin x=1800; Level 6 endet bei 1627,
es gibt also keine Ueberlappung trotz `LEVEL_SPACING = 300`. `level_size()`
liefert die tatsaechlichen Kartenmasse. `in_level_area` ist darauf bereits
ausgelegt; der Entity-Cleanup verwendet jetzt ebenfalls Level-Index,
Zentrum und `math.max(w,h)` als Radius und erreicht nachweislich `(191,191)`.
Menu mit skalierter 576x576-Minimap, HUD-Basisausschnitt an `(191,191)`,
35 NPC-Spawns, 700 Wanderziele, Auto-Advance von Level 6 und finaler Sieg
ohne Auto-Advance sind durch Behavior-Checks abgesichert.

Der erste Voxel-BFS fand 276 versiegelte H-Innenzellen in genau einem Hof.
Ursache war keine zu lockere Testannahme: An der offenen Tür `(23,180)`
setzte die spaetere Werbetafel-Vergabe auf y=2 wieder
`billboard_wall_zp_regierung` und schloss den einzigen Zugang. Die neue
Palette-Option `keep_doors_clear` nimmt Tuerzellen nur im Skin `plattenbau`
aus den Poster-Kandidaten aus. Eine allgemeine Aenderung haette die gepinnte
Level-2-Geometrie veraendert und wurde daher verworfen. Danach sind alle
25 Tueren offen und saemtliche 33.800 freien Voxelzellen vom Spawn aus
erreichbar; 2.088 H-Aussenwandzellen und die Fassade/S/L-Materialien sind
gesondert gepinnt.

Die Fassade stammt aus dem User-Upload `RibbedConcrete2.svg` (1024x1024,
6.216.164 Bytes, 32.402 Pfade, SHA-256
`58d570e07c9873a81714bc0e0edb99ad58ff7c68a4820617fd047cbe88f3dfb0`).
Die finale Ableitung nutzt LANCZOS auf 64x64, UnsharpMask 1.0/60/2, dezente
16-Pixel-Fugen und 16 Farben ohne Dithering. SVG und PNG sind unter
`mods/agitator_nodes/textures/` committet; `gen_plattenbau_texturen.py`
reproduziert das PNG deterministisch aus dem Wrapper.

Nachtrag zu Issue #145: Der User hat **"Ribbed concrete 2" von Firkin**,
https://openclipart.org/detail/265264/ribbed-concrete2, ausdrücklich als
externe Quelle des Uploads identifiziert. Die OpenClipart-Detailseite nennt
**CC0 1.0**, das Datum 29.10.2016 und "From an image on opengameart.org
shared by scouser". Der Download
`https://openclipart.org/download/265264/RibbedConcrete2.svg` ist 6.248.577
Bytes groß, enthält exakt wie der Upload 32.402 Pfade und hat SHA-256
`f4ba2a3dfef60e3a39098ad1146fca89411d482d6eef3ba808c1b529eeaa8a8c`.
Upload und Download sind nicht byteidentisch. Die Zuordnung wird durch die
Nutzerangabe, die gleiche Pfadzahl und einen Bildabgleich mit normalisierter
Korrelation von etwa 0,971 gestützt; eine vollständige Bearbeitungskette oder
Pixelidentität wird nicht behauptet. Upload-Hash, Lizenznachweis und
Transformationskette stehen in
`docs/textur-beispiele/plattenbau/QUELLE.md` und `docs/TEXTURE_SOURCES.md`;
eine SharpNet-Herkunft wird nicht angenommen. Texturkachel und Minimap
wurden bildgeprueft.

Mutationsmatrix mit byteidentischen Restores und jeweils anschliessend
778/778 gruen:
- `keep_doors_clear = false` -> genau 2 FAILs (Geometrie/Tueren und BFS),
  776/778; der versiegelte Hof wird wieder gefunden.
- H-Wandmaterial `fachwerk` statt `plattenbau` -> genau 1 passender FAIL,
  777/778.
- `in_level_area` auf maximal 128 Nodes begrenzt -> genau 1 FAIL fuer die
  192er-Grenzen, 777/778; die aelteren 100x90-/128er-Proben bleiben gruen.
- Cleanup-Radius auf maximal 128 begrenzt -> genau 1 FAIL an `(191,191)`,
  777/778.

Acht Generatorlaeufe fuer Level 1-7, Minimaps und die Plattenbau-Textur
veraenderten im anschliessenden Hash-Vergleich keine der Arbeitsdateien
(REGENERIERUNGS-DIFF: 0). Level 1-6 einschliesslich ihrer Minimaps sind
byteidentisch zu `origin/main`; der gepinnte Shift-Vergleich der
Voxelgeometrie und Patrouillenrouten bleibt gruen. Native Luanti-, Collision-,
Lighting- und automatisierte Gameplay-Tests wurden nicht durchgefuehrt;
Geometrie und Ablauf stammen aus Python, Lupa und den Projekt-Stubs. Ein
User-Playtest der Plattenbau-Siedlung steht noch aus.

## Level 8 Stadion Review 2: Treppen, Tunnel, Aussen-Cops und Abstand 25

Stand nach Review 2: 791/791 Behavior-Checks und 75/75 Unittests (69 Generator-
und Decoder-Tests plus 6 Coverage-Tests); Coverage Funktionen 296/296
(100 %), Zeilen 4817/4856 (99 %). Die 39 bekannten Restzeilen sind
unveraendert; `agitator_mapgen/init.lua` ist mit 986/989,
`agitator_nodes/init.lua` mit 118/118 und `agitator_npcs/init.lua` mit
149/160 Zeilen erfasst. Luacheck meldet 0 Warnungen/0 Fehler in 24 Dateien,
Pyflakes ist sauber und der native Lua-Detection-Test besteht 12/12.

`tools/gen_stadion.py` schreibt ausschliesslich `level8.txt` mit 600 s,
10 Symbolen, 15 Cops, **0 Passanten**, 5-12 Spielern, **`abstand: 25`**, Seed 8
und `skin: stadion`. Der Spawn `(96,12)` liegt ausserhalb der aeusseren
Rangellipse 88/70. Zwei Raenge bestehen aus je sechs Treppenstufen: innen
Hoehen 1-6, aussen 7-12. Die Rangkörper bestehen aus `gravel`, Trittflaechen,
Wege und Spraywaende aus `concrete`; ohne H-/F-Regionen gibt es keine Fenster,
Tueren oder Werbetafeln.

Der Zwischenraum ist jetzt ein echter begehbarer Tunnel: 1.640 `U`-Zellen
bieten auf y=1..5 Luft und tragen eine durchgehende Betondecke auf y=6. Acht
radiale Zugänge mit insgesamt 200 Zellen (`d`, `e`, `f`, `g`, `i`, `j`)
führen unter dem aeusseren Rang hindurch; dessen Stufen 7-12 bleiben über
Decke und Gehweg erhalten. Der BFS erreicht Außen- und Tunnelwege vom Spawn.
Der Rasen bleibt mit 7.300 Zellen hinter 624 zwoelf Nodes hohen,
voll kollisionsaktiven und nicht kletterbaren `Z`-Zaunzellen abgeschirmt.
Der Zaun nutzt weiterhin die originale transparente Metallgittertextur mit
`glasslike`, voller Kollision und `climbable = false`; Herkunft und Hashes
stehen in `docs/textur-beispiele/stadion/QUELLE.md` und
`docs/TEXTURE_SOURCES.md`, `gen_stadion_texturen.py` reproduziert das PNG.

Die 15 Cops liegen ausschließlich außen, mit mehr als 50 Nodes Abstand zum
Spawn und mehr als 20 Nodes zueinander; die konkreten Minima sind 68,6 und
33,5 Nodes. Alle 32 S-Ziele liegen ebenfalls außen. 16 davon bilden einen
Kapazitaetszeugen mit paarweise strikt mehr als 25 Nodes Abstand und damit
Reserve fuer zehn Symbole. Ein eigener Score-Test beweist: Genau 25 Nodes
zaehlt nicht, 26 Nodes zaehlt. `passanten: 0` deaktiviert auch den
Spawn-Fallback und die fruehere Warnung.

Der Python-Validator bestaetigt 18.736 zusammenhaengende begehbare Außen-
und Tunnel-Zellen. Der Post-Build-BFS zaehlt 26.036 freie Voxelzellen:
18.736 erreicht er vom Aussen-Spawn, genau die 7.300 Rasenzellen bleiben
unerreichbar, keine andere Zelle ist versiegelt. Dreizehn Behavior-Checks
decken Meta, Cop-Verteilung/Routen, Stufen, Tunneldecke und -luft, Zaun,
Origins, BFS, Nullspawn, 192er-Grenzen/HUD, Menu/Minimap, Symbolabstand 25,
finalen Sieg und Cleanup an `(191,191)` ab.

Mutationsmatrix mit byteidentischen Restores und jeweils anschliessend
791/791 gruen:
- U-Tunnelbau deaktiviert -> genau 1 FAIL fuer die fehlende Decke, 790/791.
- U-Luftzellen mit Schotter gefuellt -> genau 2 FAILs (Tunnel und BFS),
  789/791; der Tunnel ist nicht mehr durchgehend begehbar.
- Ein Cop nahe am Spawn versetzt -> genau 1 FAIL fuer die Cop-Verteilung,
  790/791; das Spawn-Minimum faellt auf 12 Nodes.
- `abstand: 15` statt 25 -> genau 2 FAILs (Produktivpruefung und echter
  Score-Test), 789/791.
- `rank_top = "gravel"` -> genau 2 FAILs (Stufen und Tunneldecke), 789/791.
- Z-Bau deaktiviert -> genau 2 FAILs (Geometrie und BFS), 789/791.
- Nullspawn-Guard deaktiviert -> genau 2 FAILs (Marker/Routen und Nullspawn),
  789/791.
- Früher Return in `spawn_civilians` deaktiviert -> genau 1 FAIL fuer die
  unerwuenschte Warnung, 790/791.

Zehn Generatorlaeufe fuer Level 1-8, Minimaps, Plattenbau- und Stadion-Textur
veraenderten im Hash-Vergleich keine der 276 erfassten Dateien
(REGENERIERUNGS-DIFF: 0). Level 1-7 einschliesslich TXT und Minimaps sind
byteidentisch zu `origin/main`; Shift-Geometrie und Patrouillenrouten bleiben
gruen. Die Minimap zeigt die acht Tunnelzugaenge und wurde bildgeprueft.

Der bereits alt/neu verifizierte Coverage-Funktions-Cache bleibt unveraendert.
Der finale Standard-Coverage-Lauf dauerte 354 s und bleibt damit im 570-s-Limit.
Native Luanti-, Collision-, Lighting- und automatisierte Gameplay-Tests wurden
nicht durchgefuehrt; Geometrie und Ablauf stammen aus Python, Lupa und den
Projekt-Stubs. Ein User-Playtest des überarbeiteten Stadions steht noch aus.

## Level 8 Stadion Review 3: Tunnel-Laternen, Rangschutz und 50 Passanten

Stand nach Review 3: 794/794 Behavior-Checks und 75/75 Unittests (69 Generator-
und Decoder-Tests plus 6 Coverage-Tests); Coverage Funktionen 296/296
(100 %), Zeilen 4830/4870 (99 %). Es gibt 40 bekannte Restzeilen;
`agitator_mapgen/init.lua` ist mit 999/1003, `agitator_nodes/init.lua` mit
118/118 und `agitator_npcs/init.lua` mit 149/160 Zeilen erfasst. Luacheck
meldet 0 Warnungen/0 Fehler in 24 Dateien, Pyflakes ist sauber und der native
Lua-Detection-Test besteht 12/12. Der finale Standard-Coverage-Lauf dauerte
359 s.

`tools/gen_stadion.py` schreibt weiterhin ausschliesslich `level8.txt` mit
600 s, 10 Symbolen, 15 Cops, **`abstand: 25`**, Seed 8 und `skin: stadion`.
Neu sind **50 Passanten**: 38 `N`- und 12 `n`-Marker. 30 Marker liegen
außerhalb der Ellipse 88/70, 20 auf inneren Radial-/Tunnelwegen; zwölf `n`
liegen im Tunnel, acht weitere `N` auf inneren Radialwegen. `marker_spawns`
liest im Stadion `N` und `n` gemeinsam in Zeilenreihenfolge. Saemtliche 50
produktiven NPC-Spawns liegen auf vom BFS erreichten Zellen; 1.000
deterministische Wanderziele bleiben
ebenfalls auf diesen Wegen. Der separate Nullspawn-Guard bleibt gruen.

Der Tunnel umfasst weiter 1.640 Zellen und 200 ueberdachte radiale Zugaenge,
besteht aber jetzt aus 1.612 `U`-, 16 `l`- und 12 `n`-Zellen. `l` baut die
vorhandene Laterne mit Mast auf y=1..3 und `lantern_on` auf y=4; `n` ist ein
Passantenmarker. `U` und `n` halten y=1..5 frei und tragen die Betondecke auf
y=6. `l` setzt denselben Luftraum und dieselbe Decke, bevor Mast und Licht
eingesetzt werden; dort bleiben y=1..3 der Mast, y=4 die Laterne und nur y=5
frei. Marker oeffnen die Decke damit nicht. Zusammen mit 24 aeusseren `L`
gibt es 40 Laternen.

Die komplette aeussere Hoehen-12-Kante ist durch **628 `Q`/`q`-Zellen**
abgesichert: 608 `Q` auf massiven Stufen und 20 `q` ueber Tunnelzellen. Auf
y=13–14 steht das vorhandene voll kollisionsaktive, nicht kletterbare
`fence`-Gitter, y=15 bleibt Luft. Die Menge entspricht exakt der
8-Nachbar-Aussenkante der Ellipse 88/70; keine Randzelle fehlt. Sie bildet
auch mit strikten 4-Nachbarn genau eine zusammenhaengende Komponente.
Alle 5.652 zugehoerigen Minimap-Pixel sind gepinnt und die Kontrollansicht
wurde bildgeprueft. Der innere Rasen-Zaun bleibt unveraendert bei 624
zwoelf Nodes hohen `Z`-Zellen um 7.300 Rasenzellen.

Der Post-Build-BFS zaehlt 26.020 freie Voxelzellen: 18.720 erreicht er vom
Aussen-Spawn, genau 7.300 Rasenzellen bleiben versiegelt, keine andere Zelle.
Die 16 zusaetzlichen Laternen reduzieren die frueheren 18.736 Wegzellen um
genau 16. Sechzehn Level-8-Behavior-Checks decken Meta, Cops, Stufen,
Auessenschutz, Tunnel/Laternen, Zaun, Origins, BFS, Nullspawn, 50 Spawns,
1.000 Wanderziele, 192er-Grenzen/HUD, Menu/Minimap, Symbolabstand 25, finalen
Sieg und Cleanup der Ecke sowie aller 50 Passanten ab.

Sieben neue Mutationsproben mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 794/794 gruen:
- `l`-Decke deaktiviert -> genau 1 FAIL (Tunnel), 793/794.
- `n`-Decke deaktiviert -> genau 1 FAIL (Geometrie), 793/794.
- `Q`-Gitter deaktiviert -> genau 1 FAIL (Auessenschutz), 793/794.
- `q`-Gitter deaktiviert -> genau 1 FAIL (Auessenschutz), 793/794.
- `n`-Marker nur fuer Level 8 ignoriert -> genau 3 FAILs (Marker/Routen,
  Nullspawn und Wanderziele), 791/794.
- Passanten-Spawn auf 49 gekappt -> genau 2 FAILs (NPC-Spawns und finaler
  Levelstart), 792/794.
- `passanten: 0` -> genau 7 FAILs (Produktivpruefung, Marker/Routen,
  Nullspawn, NPC-Spawns, Wanderziele, Menu und finaler Levelstart), 787/794.

Zehn Generatorlaeufe fuer Level 1-8, Minimaps, Plattenbau- und Stadion-Textur
veraenderten im Hash-Vergleich keine der 276 erfassten Dateien
(REGENERIERUNGS-DIFF: 0). Level 1-7 einschliesslich TXT und Minimaps sind
byteidentisch zu `origin/main`; Shift-Geometrie und Patrouillenrouten bleiben
gruen. Native Luanti-, Collision-, Lighting- und automatisierte Gameplay-Tests
wurden nicht durchgefuehrt; Geometrie und Ablauf stammen aus Python, Lupa und
den Projekt-Stubs. Ein User-Playtest des erweiterten Stadions steht noch aus.

## Level 8 Stadion Review 4: Plattenbau-Material und wandnahe Laternen

Aktueller Stand: 794/794 Behavior-Checks und 75/75 Unittests (69 Generator-
und Decoder-Tests plus 6 Coverage-Tests); Coverage Funktionen 296/296
(100 %), Zeilen 4832/4872 (99 %). Es bleiben 40 bekannte Restzeilen;
`agitator_mapgen/init.lua` ist mit 1001/1005, `agitator_nodes/init.lua` mit
118/118 und `agitator_npcs/init.lua` mit 149/160 Zeilen erfasst. Luacheck
meldet 0 Warnungen/0 Fehler in 24 Dateien, Pyflakes ist sauber und der native
Lua-Detection-Test besteht 12/12. Der finale Standard-Coverage-Lauf dauerte
360 s.

Der Stadion-Skin verwendet kein `gravel` mehr. Die fuenf bisherigen Rollen
`walls`, `sockel`, `spray_base`, `chimney` und `rank_body` sind auf das
vorhandene Node `agitator_nodes:plattenbau` umgestellt. `rank_top`,
`spray_wall`, Wege und Trittflaechen bleiben `concrete`. Damit bestehen
Rangkörper und S-Sockel aus der reduzierten Plattenbau-Betontextur; es ist
keine neue Texturdatei oder Abhaengigkeit entstanden. Die Behavior-Pruefung
erwartet `plattenbau` zellgenau an Stufen, ueberdachten Rangkörpern und
S-Sockeln.

Die 16 `l`-Laternen sind jetzt wandmontiert statt freistehend. Der Generator
akzeptiert nur Tunnelzellen mit einer massiven Wand auf y=4; offene
Tunnelzugänge zaehlen nicht als Wand. Alle 16 produktiven Laternen liegen in
`path_cells()` und haben insgesamt 26 Kontakte zur inneren Rangwand `6`:
zehn Zellen haben zwei Wandkontakte, sechs einen. Der Mapgen baut bei `l`
keine `lantern_post` mehr, sondern nur `lantern_on` auf y=4. y=1..3 und y=5
sind Luft, die Betondecke auf y=6 und Luft auf y=7 bleiben zellgenau gepinnt.
Die Behavior-Pruefung verlangt zusaetzlich einen tatsaechlich soliden
Nachbar-Node auf y=4.

Durch den Mastverzicht sind die Laternen-Bodenzellen wieder begehbar. Der
Post-Build-BFS zaehlt daher wieder 26.036 freie Voxelzellen: 18.736 erreicht
er vom Aussen-Spawn, genau 7.300 Rasenzellen bleiben versiegelt, keine andere
Zelle. Markerzahlen und Verteilung bleiben unveraendert: 1.612 `U`, 16 `l`,
12 `n`, 200 ueberdachte Zugaenge, 628 `Q`/`q`-Schutzzellen sowie 50 Passanten
mit 30 externen und 20 internen Markern. Alle 50 NPC-Spawns und 1.000
Wanderziele bleiben gruen.

Fuenf neue Mutationsproben mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 794/794 gruen:
- `rank_body = "gravel"` -> genau 2 FAILs (Geometrie und Tunnel), 792/794.
- `spray_base = "gravel"` -> genau 1 FAIL (Geometrie), 793/794.
- Laternenmasten wieder aktiviert -> genau 2 FAILs (Tunnel und BFS), 792/794;
  dabei fallen die Werte auf 26.020 frei und 18.720 erreicht.
- Eine `l`-Laterne ohne Wandkontakt versetzt -> genau 1 FAIL (Tunnel), 793/794.
- `l`-Tunneldecke deaktiviert -> genau 1 FAIL (Tunnel), 793/794.

Zehn Generatorlaeufe fuer Level 1-8, Minimaps, Plattenbau- und Stadion-Textur
veraenderten im Hash-Vergleich keine der 276 erfassten Dateien
(REGENERIERUNGS-DIFF: 0). Level 1-7 einschliesslich TXT und Minimaps sind
byteidentisch zu `origin/main`; Shift-Geometrie und Patrouillenrouten bleiben
gruen. Native Luanti-, Collision-, Lighting- und automatisierte Gameplay-Tests
wurden nicht durchgefuehrt; Geometrie, Material und Ablauf stammen aus Python,
Lupa und den Projekt-Stubs. Ein User-Playtest des erweiterten Stadions steht
noch aus.

## Level 8 Stadion Review 5: positive Cop-Patrouillen

Aktueller Stand: 794/794 Behavior-Checks und 75/75 Unittests (69 Generator-
und Decoder-Tests plus 6 Coverage-Tests); Coverage Funktionen 296/296
(100 %), Zeilen 4835/4875 (99 %). Es bleiben 40 bekannte Restzeilen;
`agitator_mapgen/init.lua` ist mit 1004/1008, `agitator_nodes/init.lua` mit
118/118 und `agitator_npcs/init.lua` mit 149/160 Zeilen erfasst. Luacheck
meldet 0 Warnungen/0 Fehler in 24 Dateien, Pyflakes ist sauber und der native
Lua-Detection-Test besteht 12/12. Der finale Standard-Coverage-Lauf dauerte
409 s.

Der Review zu PR #113 fand neun degenerierte Cop-Routen (Cops 1, 2, 3, 6, 7,
11, 13, 14 und 15). Generator und Validator betrachten im Stadion `,`-Platz-
sowie `-`-Strassenzellen als Patrouillennetz; der produktive Router akzeptierte
dagegen nur `-`, `C` und `N`. Neun isolierte C-Marker bildeten deshalb eine
BFS-Komponente aus genau einer Zelle. Die Zielwahl fiel auf den Start zurück
und die Eckenkonstruktion lieferte zwei identische Wegpunkte mit Laenge 0.
Der bisherige Test pruefte nur `#route >= 2` und verwendete `index` statt des
produktiven Seeds `index * 131 + 7`.

Der Fix ändert bewusst den Router, nicht Generator oder `level8.txt`: Nur für
`skin: stadion` zählt `patrol_route()` jetzt auch `,` als routbare Zelle und
entspricht damit dem bereits validierten Generator-Netz. Zusätzlich verwirft
eine BFS mit maximaler Distanz 0 die Route als `nil`. Der vorhandene
`spawn_cops()`-Fallback ersetzt sie durch sein Quadrat; andere Skins erhalten
keine zusaetzlichen Platzzellen. Die Level 1-7 haben keine isolierten
Cop-Startzellen und behalten ihre Routen.

Der Level-8-Behavior-Check verwendet jetzt saemtliche produktiven Seeds,
zaehlt eindeutige X/Z-Wegpunkte und summiert die euklidische Weglaenge. Alle
15 Routen haben mindestens zwei eindeutige Punkte und positive Laenge. Der
Core-Fallback-Test verwendet eine isolierte innere C-Zelle und erwartet
weiterhin exakt vier Quadrat-Wegpunkte statt zwei identischer Punkte.

Zwei neue Mutationsproben mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 794/794 gruen:
- Stadion-`,`-Routing entfernt -> genau 1 FAIL (Level-8-Routen), 793/794;
  erneut betroffen sind genau die Cops 1, 2, 3, 6, 7, 11, 13, 14 und 15.
- `fard == 0`-Abbruch entfernt -> genau 1 FAIL (Core-Fallback), 793/794;
  die isolierte Route enthaelt wieder zwei statt vier Wegpunkte.

Zehn Generatorlaeufe fuer Level 1-8, Minimaps, Plattenbau- und Stadion-Textur
veraenderten im Hash-Vergleich keine der 276 erfassten Dateien
(REGENERIERUNGS-DIFF: 0). Level 1-7 einschliesslich TXT und Minimaps sind
byteidentisch zu `origin/main`; Shift-Geometrie und Bestandsrouten bleiben
gruen. Native Luanti-, Collision-, Lighting- und automatisierte Gameplay-Tests
wurden nicht durchgefuehrt; Routing und Ablauf stammen aus Python, Lupa und
den Projekt-Stubs. Ein User-Playtest des erweiterten Stadions steht noch aus.

## Level 9 Shopping Mall (Issue #88)

Aktueller Stand: 819/819 Behavior-Checks und 86/86 Unittests (80 Generator-
und Decoder-Tests plus 6 Coverage-Tests, 270 s); Coverage Funktionen 302/302
(100 %), Zeilen 5079/5119 (99 %). Es bleiben 40 bekannte Restzeilen;
`agitator_mapgen/init.lua` ist mit 1101/1105, `agitator_nodes/init.lua` mit
223/223, `agitator_npcs/init.lua` mit 149/160, `agitator_tag/src/police.lua`
mit 566/579 und `agitator_tag/src/graffiti.lua` mit 327/331 Zeilen erfasst.
Luacheck meldet 0 Warnungen/0 Fehler in 25 Dateien, Pyflakes ist sauber und der native
Lua-Detection-Test besteht 12/12. Der Standard-Coverage-Lauf wurde mit einem
Timeout von 570 s erfolgreich ausgeführt.

Die Mall folgt der Nutzer-Skizze mit zwei breiten Längsgängen und drei
senkrechten Querwegen. Meta: 480 s, 8 Symbole, 10 Cops, 60 Passanten, 4-10
Spieler, `abstand: 25`, Seed 9 und `skin: mall`. Die Karte ist 192×192 groß.
Die Längsgänge auf x=60..89 und x=102..131 erstrecken sich über z=1..190; der
Spawn `(75,1)` liegt oben links. Der Mittelstreifen x=90..101 enthält 1.750
`A`- und 350 `E`-Wasserzellen, zusammen 2.100. Die Querwege auf z=30..34,
z=90..94 und z=150..154 enthalten 180 Brückenstrukturzellen: 108 begehbare
`u`-Zellen und 72 `G`-Geländerzellen. Level 9 beginnt bei Origin x=2400 und
endet bei x=2591.

Zwei Shopblöcke auf x=1..59 und x=132..190 enthalten 20 nicht betretbare
Geschäfte und 32 Frontabschnitte. Die Karte enthält 18.152 M-Wandzellen, 274 W-
und 548 V-Glaszellen, 1.644 O-Produktzellen, 32 S-Sprühziele, 30 B-Bänke,
13.069 `-`-Wegzellen und 108 `u`-Brückenzellen. Glas liegt auf y=2..4, ist
transparent und `glasslike`, aber voll kollisionsaktiv und unzerstörbar; direkt
dahinter stehen Produkte. Wasser ist ein nicht begehbarer Flüssigkeits-Node auf
y=-1 und y=0 und emittiert mit `paramtype = "light"` und `light_source = 6`;
Brücken sind begehbarer Boden auf y=0. Shopwände und Sprühwände reichen bis
y=10; y=11 ist durchgehend Mall-Decke.

Die 350 `E`-Zellen sichern beide Wasserlängskanten auf z=1..190 außerhalb der
Querwege, die 72 `G`-Zellen beide Längsränder jeder Brücke. Alle 422 verwenden
denselben transparenten, voll kollisionsaktiven, nicht kletterbaren und
unzerstörbaren `agitator_nodes:fence`-Node wie das Stadion, nur auf y=1..2;
y=3..10 ist darüber Luft. Die begehbare Brückenmitte bleibt drei Nodes breit;
`E` und `G` sind weder für Passanten noch für Patrouillen begehbar.

Die Kartendatei enthält keine Lampenzeichen mehr. Nach dem Deckenbau setzt
`build_level()` auf jeder Zelle mit `-`, `P`, `C`, `N` oder `u` und geradem `x`
und `z` ein Panel auf y=10. Ist `(floor(x/2)*3 + floor(z/2)*5) % 8 == 1`, wird
`mall_light_flicker` statt `mall_light` gesetzt. Das ergibt 3.393 Lampen: 2.971
statische und 422 flackernde. Jede begehbare Zelle hat höchstens zwei Nodes
Manhattan-Abstand zur nächsten Lampe. `mall_light_flicker` schaltet per ABM ohne
`math.random` zwischen Helligkeit 14 (Luanti-Maximum) und `mall_light_dim` (6).
Das Wasser emittiert ebenfalls mit 6 und hellt den Mittelstreifen auf. Durch
das Entfernen der früheren Lichtbelegung veränderten sich neun Passantenmarker bei
der neutralen Neuverteilung; Spawn und alle zehn Cops bleiben identisch. Die
Tests beweisen Raster, Node-Anzahl und ABM-Logik, nicht eine additive native
Helligkeit mehrerer Lichtquellen.

Über den 20 Hauptfronten ersetzt `build_level()` Wandzellen auf y=5..6 durch
468 Leuchtreklamen-Basis-Nodes. `tools/gen_mall_schilder.py` erzeugt 24
opake Atlanten mit höchstens 16 Farben, ihre SVG-Wrapper und die gemeinsame
`mods/agitator_nodes/mall_schilder.lua`. Damit registriert `agitator_nodes`
558 Node-Varianten mit voller Kollision; sie sind unzerstörbar. Sechzehn
Schilder leuchten statisch mit 6; L01 und L06 pulsieren zwischen 8 und 4, L03
und R02 wechseln zwischen Ladenname und Aufruf bei jeweils 6. Vier ABMs
arbeiten deterministisch ohne `math.random`. Die `[sheet]`-Syntax bleibt
unverändert; gemäß den UV-Achsen aus Luanti 5.18.1 läuft die Kachelfolge auf
`xp` mit z und auf `xn` entgegen z, Bildoben auf y=6 und Bildunten auf y=5.
Sechs Namen verwenden echte Umlaute. `font_text()` liefert die Grundbuchstaben,
`draw_sign_text()` ergänzt deren zwei Punkte und die Lua-Datei wird als UTF-8
geschrieben; eine systemabhängige Zusatzschrift ist nicht nötig.

Der gemeinsame `fence`-Node trägt `not_sprayable = 1`. Sowohl `on_use_spray()`
als auch `place_graffiti()` lehnen ihn ohne Job, Cooldown, Sound oder Symbol ab.
Beide Glasvarianten tragen `shop_window = 1`. Schon der gültige Sprühstart ruft
`shop_alarm_at()` ohne Telefon- oder Alarmsound auf. Aus der aktiven Registry
wird die nächste Patrouille ohne sichtbare Verfolgung gewählt; ihr `last_known`
liegt auf der Gangzelle vor dem Fenster in Spielerfußhöhe. Nach der Anfahrt
nutzt sie die vorhandene Suche um diesen Punkt.

Elf originale 64×64-Texturen für Boden, Wand, Decke, normales und beleuchtetes
Glas, Bank, Produkte, Brücke, Wasser sowie helle und gedimmte Panels entstehen
aus committeten PNG-Wrapper-SVGs über `tools/gen_mall_texturen.py`. Hashes und
Transformationskette stehen in `docs/textur-beispiele/mall/QUELLE.md`; alle 22
Dateihashes sind verifiziert. Die vorherige Lichtrevision benötigte keine
neue Textur; die Schilder-Revision ergänzt 24 Atlanten und 48 PNG-/SVG-Dateien.
Die Minimap zeigt bewusst weder Deckenlampen noch Leuchtreklamen und
verwendet ausschließlich die Zeichenpalette. Die Gesamtansicht wurde
bildgeprüft; ein zellgenauer Test vergleicht alle 36.864 Kartenpositionen mit
dieser Palette.

Der Level-9-Behavior-Block prüft 25 Bereiche: produktives Meta und Origins,
10 positive Cop-Routen auf beiden Wasserseiten, 20 Shops und Zeichenzahlen,
zellgenaue Voxelgeometrie bis y=11, zweistöckige Zaun- und Geländerverläufe mit
Luft auf y=3..10, Glas-/Wasser-/Brücken-/Zaun-Nodeeigenschaften einschließlich
voller Zaun-Kollisionsbox, 468 korrekt orientierte Schilder-Platzierungen und
UV-Eckkacheln auf beiden Gangseiten, 558 Schilder-Varianten mit Atlas, Licht
und Kollision sowie vier deterministische Schilder-ABMs ohne Zufall, Zaun-Schutz
bei Start und Direktplatzierung, stummer Schaufensteralarm nur für den nächsten
Cop sowie dessen Suche am Fenster, Wasser- und Restlicht mit 6 sowie helle
Panels mit maximal 14, 13.248 freie und erreichte Zellen, 3.393 prozedurale
Lampen mit korrektem statisch/flackernd-Raster und maximal zwei Nodes Abstand,
60 NPC-Spawns, 1.200 Wanderziele, deterministisches Flackern, 192er-Grenzen,
Menü und 576er-Minimap, Symbolgrenze 25/26 sowie finalen Sieg und Cleanup.
Level 8 besitzt Auto-Advance zu Level 9; nur Level 9 endet mit dem finalen
Sieg. Die Level 1-8 bleiben unverändert.

Fünfzehn Mutationsproben mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 810/810 grün:
- Prozedurale Lampen deaktiviert -> genau 2 FAILs (Zellgeometrie und
  Lichtraster), 808/810.
- Falsches Raster nur über `x % 2` -> genau 2 FAILs, 808/810.
- Flackern deaktiviert -> genau 2 FAILs, 808/810.
- Lampen auch über Nicht-Wegzellen -> genau 3 FAILs (Zellgeometrie, Zauncheck
  und Lichtraster), 807/810.
- `E`/`G`-Zäune wieder auf y=1..10 erhöht -> genau 2 FAILs (Zellgeometrie und
  Zaunverläufe), 808/810.
- `E`/`G`-Zäune durch Luft ersetzt -> genau 4 FAILs (Zellgeometrie,
  Zaunverläufe, BFS und Lichtabdeckung), 806/810; dabei 13.320 freie und
  erreichte Zellen sowie 30 Zellen ohne Lampe im 2er-Umkreis.
- Mall-Decke von y=11 auf y=6 zurückgesetzt -> genau 2 FAILs, 808/810.
- Wasser auf `walkable = true` -> genau 2 FAILs (Node-Eigenschaften und BFS),
  808/810.
- Brücke auf `walkable = false` -> genau 5 FAILs (Node-Eigenschaften, BFS,
  NPC-Spawns, Wanderziele, finaler Sieg), 805/810.
- Ein Lampen-Kartenzeichen wieder eingefügt -> genau 2 FAILs (Zeichenzahlen
  und BFS), 808/810; der Generator-Validator meldet zusätzlich
  `Unbekanntes Zeichen`.
- `abstand: 24` statt 25 -> genau 2 FAILs (produktives Meta und Symbolgrenze),
  808/810.
- Generator ohne Produkte hinter Glas -> Validator meldet `Produkte fehlen`.
- `BRIDGE_CHARS` ohne `G` -> Validator meldet `('Bruecken', 108, 180)`.
- Generator ohne `E`-Wasserzäune -> Validator meldet `Wasserzaun`.
- Generator ohne `G`-Brückengeländer -> Validator meldet
  `('Bruecken begehbar', 180, 108)`.

Vier weitere Mutationsproben mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 811/811 grün:
- Wasseremission entfernt -> genau 1 FAIL (Wasser/Restlicht), 810/811;
  Diagnose `water=nil dim=6 bright=14 flicker=14`.
- `mall_light_dim` auf 3 zurückgesetzt -> genau 1 FAIL, 810/811;
  Diagnose `water=6 dim=3 bright=14 flicker=14`.
- Helles Deckenlicht auf 15 erhöht -> genau 1 FAIL (Maximalwert), 810/811;
  Diagnose `water=6 dim=6 bright=15 flicker=14`.
- Minimap-Lichtoverride wieder eingefügt -> genau 1 fokussierter Unittest-FAIL;
  an `(60,2)` erscheint Weiss `(255,255,235)` statt Boden `(110,125,135)`.

Sieben weitere Mutationsproben mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 814/814 grün:
- Schilder-Platzierung deaktiviert -> genau 2 FAILs (Geometrie und Platzierung),
  812/814.
- Linke Leserichtung umgedreht -> genau 2 FAILs, 812/814; L01 erwartet Kachel 0,
  erhält Kachel 9.
- Atlas-Koordinaten vertauscht -> genau 1 FAIL (558 Varianten), 813/814.
- Schild-Lichtwert verändert -> genau 1 FAIL (Node-Eigenschaften), 813/814.
- Schilder-ABMs deaktiviert -> genau 1 FAIL, 813/814; keine Schilder-ABMs gefunden.
- Animationsphase ignoriert -> genau 1 FAIL, 813/814; zuerst Schedule L03.
- Generator-Atlas verändert -> genau 1 fokussierter Reproduktionstest-FAIL.

Sieben Follow-up-Mutationen mit exakter FAIL-Attribution und byteidentischen
Restores; nach den Proben ist die Suite wieder 819/819 grün:
- UV-Richtung zurückgedreht -> genau 3 FAILs (Geometrie, Platzierung und UV),
  816/819.
- Zaun-Startschutz entfernt -> genau 1 FAIL, 818/819.
- Schaufenster-Auslöser entfernt -> genau 2 FAILs (Alarm und Suche), 817/819.
- Weiterer statt nächster Cop -> genau 2 FAILs (Alarm und Suche), 817/819.
- Telefonsound ergänzt -> genau 1 FAIL (stummer Alarm), 818/819.
- `searching` vor der Anfahrt auf true gesetzt -> genau 1 FAIL, 818/819.
- Umlautpunkte deaktiviert -> genau 1 fokussierter Unittest-FAIL.

Die 13 Generatorläufe für Level 1-9, Minimaps, Plattenbau-, Stadion-, Mall-
Material- und Schilder-Texturen reproduzieren nach dieser Revision alle 353
versionierten Dateien ohne Hash-Diff (REGENERIERUNGS-DIFF: 0). `level9.txt` und
die Level-9-Minimap bleiben unverändert. Level 1-8 einschliesslich TXT und
Minimaps sind byteidentisch zu `origin/main`; alle 22 bisherigen Mall-
Texturhashes sowie die 48 neuen Schilder-PNG-/SVG-Dateien und `mall_schilder.lua`
sind reproduzierbar. Die Umlautrevision ändert davon sieben PNG- und acht
SVG-Dateien sowie `mall_schilder.lua`; alle 22 bisherigen Material-Hashes bleiben
unverändert. Der native User-Screenshot `grafik.png` mit SHA-256
`dd48c955e4d9eb08f2c918f72e676570f24b733a7f7656a3674c4a2dfd5aff50` zeigte die
vertauschte Schilderordnung und fehlenden Umlaute. Die Korrektur stützt sich auf
die Luanti-5.18.1-UV-Quellen, Python, Lupa und die Projekt-Stubs. Ein erneuter
nativer Playtest steht aus: tatsächlich lesbare Schilder auf beiden Gangseiten,
Umlautdarstellung, Zaunmeldung, Anfahrt und Fenstersuche des alarmierten Cops,
Wasser, Licht, Flackern, Kollision und ABM-Performance.

## Mall-Helligkeit, gelbes R11 und neue Schaufensterauslagen

Follow-up zu PR #114 nach der nativen Rückmeldung, dass die korrigierten
Schilder gut aussehen. Der Standard-Schildhintergrund stieg von
`(74,81,120)` auf `(82,90,130)`, der Dimfaktor von 0,70 auf 0,80. Statische
Schilder und Textwechsel leuchten mit 7, Pulse zwischen 9 und 6. Das zusätzliche
gelbe R11 trägt exakt `Schuster - Schustar` und liegt auf y=7..8 über dem
unveränderten R06. Damit gibt es 21 Schilder, 25 Atlanten, 492 Basis-Nodes und
582 Node-Varianten; die vier deterministischen ABMs bleiben unverändert.

Beide Glassorten leitete `gen_mall_texturen.py` aus nun committeten Original-
Wrappern unter `docs/textur-beispiele/mall/original/` ab. Ihre RGB-Mittelwerte
steigen, die Alpha-Mittelwerte sinken; die Node-Lichtstufen steigen von 0/8 auf
3/10. Produkte und Plakate dahinter bleiben sichtbar und lösen keinen Alarm aus.

Sechs weitere User-Uploads lieferten fünf 400×560-Werbeplakate in einer
1400×1240-SVG und fünf 64×64-Produktauslagen. Die Plakate wurden exakt
zugeschnitten, mit LANCZOS auf 256×256 skaliert und auf 16 Farben reduziert;
128×128 war nach der Bildprüfung zu klein. Die Produkte behalten ihre
ursprünglichen 16–63 Farben. Upload- und Final-Hashes sowie die vollständige
Ableitungskette stehen in `docs/textur-beispiele/mall/QUELLE.md`. CairoSVG war
nur das einmalige Ableitungswerkzeug; `gen_mall_auslagen.py` reproduziert die
committeten Wrapper ohne diese Zusatzabhängigkeit.

Der Mapgen verteilt ohne `math.random` und ohne TXT-/Minimap-Änderung auf
6.576 Produkt-Node-Positionen 1.041 bisherige Bücher-Nodes, 5.470 Nodes der
fünf neuen Produktsorten und 65 einzelne Plakate auf y=2..4. Die Motive
Bäckerei/Rabe/Drogerie/Lampen/Lotterie zählen 13/14/12/14/12, die Seiten
xp/xn/zp/zn 11/9/27/18. Fünf Produkt-Nodes und 20 seitenabhängige Plakat-Nodes
sind solide, unzerstörbar und haben kein `shop_window`; Plakate leuchten
mit 6 und zeigen nur zur angrenzenden Glasfront.

Verifikation dieser Revision:
- 820/820 Behavior-Checks, einschließlich aller 6.576 Auslagen, 65 Plakate,
  492 Schilder-Platzierungen und 582 Schilder-Varianten.
- Elf fokussierte Generator-/Texturtests grün; Alt/Neu-Glaswerte, Dimfaktor,
  R11 und byteidentische Reproduktion sind gepinnt.
- Neun Mutationsproben mit exakter Attribution und byteidentischen Restores:
  Dimfaktor und R11-Text jeweils ein fokussierter Unittest-FAIL; R11-Höhe zwei
  FAILs, 818/820; Glaslicht ein FAIL, 819/820; Glasfarben ein fokussierter
  Unittest-FAIL; Plakatauswahl zwei FAILs, 818/820; Plakatausrichtung ein
  FAIL, 819/820; Produktformel zwei FAILs, 818/820; Plakatgröße ein
  fokussierter Reproduktionstest-FAIL. Danach 820/820 und elf fokussierte
  Tests frisch grün. Schnelle Python-Mutationen erfordern `PYTHONDONTWRITEBYTECODE=1`
  beziehungsweise entfernte `__pycache__`, damit gleiche Zeitstempel keine
  veralteten Bytecode-Dateien wiederverwenden.
- Vierzehn Generatorläufe über 379 Dateien ohne Hash-Diff; Level 1–9, alle
  TXT-Dateien und Minimaps blieben unverändert.

Offen bleibt der native Playtest der neuen Helligkeit, R11-Position, Plakat-
leserichtung auf vier Frontausrichtungen, Sicht hinter beiden Glassorten und
Performance.
- Vollständiger Abschlusslauf: 90/90 Unittests in 269 s, 12/12 Detection-
  Tests, Luacheck mit 26 Dateien ohne Befund, Pyflakes und Whitespace sauber.
  Coverage mit 570-s-Timeout: 304/304 Funktionen und 5135/5175 Zeilen (99 %),
  40 bekannte Restzeilen; agitator_nodes 244/244, agitator_mapgen 1136/1140.
- Finale Kontaktbögen aller 25 Schilder-Atlanten und zehn Auslagentexturen:
  keine konkreten Probleme, keine abgeschnittenen Motive oder starken
  Artefakte; R11 exakt und die sehr kleinen Plakat-Fußzeilen noch entzifferbar.

## Plakate in der untersten Schaufensterreihe

Die native Rückmeldung bestätigte die Lesbarkeit der Plakate, wünschte sie aber
unten statt oben. Die variable Position `2 + (x*13 + z*7) % 3` ist deshalb
entfallen. Der Mapgen ersetzt ein ausgewähltes Plakat jetzt ausschliesslich bei
`hh == 2`; alle 65 Plakate liegen in der untersten Schaufensterreihe und keines
auf y=3 oder y=4. Motiv-, Seiten- und Produktzaehlungen bleiben unveraendert.

Der Behavior-Test prueft jetzt zusaetzlich jede einzelne Plakatposition auf
y=2. Verifikation: 820/820 Behavior-Checks, 90/90 Unittests in 266 s, 12/12
Detection-Tests, Luacheck mit 26 Dateien und Pyflakes ohne Befund. Eine Mutation
nach y=3 erzeugte exakt zwei FAILs (Geometrie und Plakat-Hoehe), 818/820; der
Restore war byteidentisch und danach wieder 820/820 gruen. Vierzehn
Generatorlaeufe ueber 379 Dateien ohne Hash-Diff liessen Karten und Minimaps
unveraendert. Coverage: 304/304 Funktionen und 5134/5174 Zeilen (99 %), Nodes
244/244, Mapgen 1135/1139. Die native Bestaetigung der neuen unteren Position
steht noch aus.

## Klare Schaufenster und ladengenaue Plakate

Follow-up zu PR #114 nach der nativen Rückmeldung, dass Rahmen und Kreuz der
Fenstertexturen wie kein Schaufenster wirkten und die Plakate zu den passenden
Läden gehören sollen. Beide 64×64-Glassorten sind jetzt vollständig einfarbige
Transparentscheiben: normales Glas `(165,225,235,45)`, beleuchtetes Glas
`(255,244,196,28)`. Es gibt keine deckenden Pixel, Rahmen, Kreuze oder
Reflexionsstreifen mehr. `derive_glass()` verwendet den Original-Wrapper nur
noch zur Größenprüfung; Lichtstufen 3/10, Kollision, Unzerstörbarkeit und
`shop_window = 1` bleiben unverändert. Die finale Bildprüfung über dem
Raben-Plakat fand keine konkreten Probleme.

Die Schilder-Spezifikation besitzt jetzt validierte `poster`-Zuordnungen. Der
Mapgen sucht je Schild die glasseitige Zelle mit dem geringsten Abstand zum
Schildzentrum und ersetzt den Produkt-Node direkt dahinter ausschliesslich auf
y=2. Die fünf festen Ziele sind Rabe→L03 `(58,2,43)`, Drogerie→L04
`(58,2,62)`, Bäckerei→L06 `(58,2,103)`, Lampen→R03 `(133,2,43)` und
Lotterie→R09 `(133,2,163)`. Für die Drogerie gibt es kein gleichnamiges Schild;
L04 `WACHS & WESEN` ist die dokumentierte thematische Annäherung und braucht
native Bestätigung. Die alten koordinatenbasierten Zufallsformeln für 65
Plakate sind entfernt.

Von den weiterhin 6.576 Auslagenpositionen bleiben 1.104 Bücher-Nodes, 5.467
Nodes der fünf neuen Produktsorten und genau fünf Plakate. Die Plakatseiten
xp/xn/zp/zn zählen 3/2/0/0. Karten, TXT-Dateien und Minimaps bleiben
unverändert; Schilder-PNGs wurden nicht neu erzeugt, nur `mall_schilder.lua`
erhält die fünf Zuordnungsfelder.

Verifikation dieser Revision: 820/820 Behavior-Checks mit fünf unabhängig
gepinnten Zielzellen, 90/90 Unittests in 270,723 s, 12/12 Detection-Tests,
Luacheck mit 26 Dateien und Pyflakes ohne Befund. Drei neue Mutationsproben
hatten exakte Attribution und byteidentische Restores: deckender Glaspixel ein
fokussierter Unittest-FAIL; falsches Plakatmotiv und verschobene Zielzelle je
zwei FAILs (818/820). Vierzehn Generatorläufe reproduzieren 379 Dateien ohne
Hash-Diff. Coverage: 303/303 Funktionen und 5149/5189 Zeilen (99 %), Nodes
244/244, Mapgen 1150/1154. Offen bleiben die native Wirkung der klaren
Glasscheiben und die fünf Laden-Zuordnungen, besonders Drogerie→L04.

## L04 ohne Drogerie-Plakat

Der User hat die vier anderen Laden-Zuordnungen bestätigt und die zuvor
thematisch begründete Drogerie-Zuordnung zu L04 ausdrücklich verworfen. Die
vorherige Fünfer-Zuordnung in der letzten Revision ist damit überholt. In
`tools/gen_mall_schilder.py` besitzt L04 kein `poster`-Feld mehr; der Validator
erlaubt exakt noch L03/Rabe, L06/Bäckerei, R03/Lampen und R09/Lotterie. Die
generierte `mall_schilder.lua` enthält entsprechend nur noch vier
Zuordnungsfelder. Der generische Mapgen-Code musste nicht geändert werden:
Er überspringt Schilder ohne `poster` bereits und besitzt keine zweite
Plakat-Platzierungsstelle.

Die vier Ziele bleiben `(58,2,43)`, `(58,2,103)`, `(133,2,43)` und
`(133,2,163)`, alle auf y=2. An der ehemaligen L04-Zelle `(58,2,62)` steht nach
der deterministischen Produktformel wieder Spielzeug. Damit lauten die Zahlen
1.104 Bücher-Nodes, 1.088 Kleidung, 1.094 Spielzeug, 1.104 Flaschen, 1.088
Schuhe und 1.094 Hüte: 6.572 Produkt-Nodes plus vier Plakate ergeben weiterhin
6.576 Positionen. Die neuen Produktsorten umfassen 5.468 Nodes, die Plakatseiten
xp/xn/zp/zn zählen 2/2/0/0. Alle fünf hochgeladenen Plakatgrafiken und ihre
Node-Varianten bleiben als Vorlagen registriert; die Drogerie wird nirgends
platziert.

Die Doku-Prüfung hat außer den Fünfer-Werten auch zwei veraltete
Glasbeschreibungen in `mods/agitator_nodes/README.md` und `tools/README.md`
korrigiert: Der Generator leitet die klaren Scheiben nicht mehr farblich aus
den Originalen ab, sondern prüft nur deren Größe und erzeugt einfarbige
Transparentscheiben. Die aktuellen Mall-Dokumente nennen übereinstimmend vier
Platzierungen, L04 ohne Plakat und die unplatzierte Drogerie-Vorlage; ältere
WISSEN-Abschnitte bleiben als Historie erkennbar.

Verifikation dieser Revision: 820/820 Behavior-Checks mit vier gepinnten
Zielzellen und ausdrücklich null Drogerie-Plakaten, 90/90 Unittests in 265,537 s,
12/12 Detection-Tests, Luacheck mit 26 Dateien und Pyflakes ohne Befund. Die
Mutation mit künstlich wiedereingeführtem L04-Plakat erzeugte exakt zwei FAILs
(Geometrie und Auslagen, 818/820); der Restore war byteidentisch auf SHA-256
`b93e7e01b06bd6aef2b03395224e20bab829c8a7cca1bc7ef59c36119e856065`.
Vierzehn Generatorläufe reproduzieren 379 Dateien ohne Hash-Diff, Karten und
Minimaps bleiben unverändert. 46 dokumentierte Material-, Originalglas-, R11-
und Auslagen-Hashes wurden gegen die Dateien verifiziert. Coverage: 303/303
Funktionen und 5149/5189 Zeilen (99 %), Nodes 244/244, Mapgen 1150/1154.
Offen bleibt die native Sichtprüfung des finalen Standes mit klaren
Glasscheiben, vier Plakaten und ohne L04-Plakat; die früher genannten nativen
Checks zu Helligkeit, Kollision und Performance bleiben ebenfalls offen.

## Review-Fix: Schaufensteralarm nur mit freien Patrouillen

Der P2-Review zu PR #114 hatte zwei Fehler in `shop_alarm_at()` nachgewiesen:
Der bisherige Filter ließ `SUSPICIOUS`-Cops und bereits positionsuchende
`CHASE`-Cops ohne `target` zu. Ein zweiter Fensteralarm konnte deshalb den
ersten Alarm überschreiben. Bei einem verdächtigten Cop wurde außerdem dessen
Spielerziel gelöscht, ohne dass die Verdachtsanzeige über den normalen
`enter_patrol()`-Pfad zurückgesetzt werden konnte.

Die Auswahl in `mods/agitator_tag/src/police.lua` akzeptiert jetzt
ausdrücklich nur noch `ent.state == STATE.PATROL`. `SUSPICIOUS`, `CHASE` und
`RETURN` werden nicht umgeleitet; die übrige Alarm-, Anfahrts- und Suchlogik
ist unverändert. Damit bleibt auch die HUD-Buchhaltung eines nicht
ausgewählten Verdachtsfalls intakt. README, Tag-Agitator-README und die
technische Spezifikation definieren „verfügbar“ entsprechend eindeutig.

Zwei neue Behavior-Regressionen decken den Review ab: Nach der ursprünglichen
Fenstersuche muss ein zweiter Alarm den anderen freien Cop wählen, während
der erste Cop Zustand, Suchflag und `last_known` behält. Im zweiten Fall wird
ein Verdacht tatsächlich über die produktive `on_step`-Logik aus `PATROL`
erreicht. Der Alarm muss den anderen freien Cop nehmen; Spielerziel,
`last_known` und „Verdacht“ bleiben beim ersten Cop erhalten. Nach Verlust des
Sichtkontakts und einem weiteren produktiven `on_step` kehrt dieser Cop zu
`PATROL` zurück und das HUD zeigt wieder „Sicher“.

Verifikation: 822/822 Behavior-Checks, 90/90 Unittests in 272,865 s, 12/12
Detection-Tests, Luacheck mit 26 Dateien und Pyflakes ohne Befund. Die
Mutationsprobe mit dem alten Filter erzeugte exakt diese zwei neuen FAILs
(820/822), ohne den vorherigen Suchtest mitreißen zu lassen. Der Restore war
byteidentisch auf SHA-256
`6bc98a8e9eb94b9ab3e1d492082d6109a6f04fbe896275f40caed28179344b50`.
Coverage: 303/303 Funktionen und 5149/5189 Zeilen (99 %),
Nodes 244/244, Mapgen 1150/1154. Die Prüfungen nutzen Lupa und Projekt-Stubs;
eine native Luanti-Bestätigung wird nicht behauptet.

## Level 10 Regierungsviertel (Issue #89)

Die abgestimmte Grundlage ist 256×256 Nodes, 30 schnelle Cops, ein höheres
Kanzleramt im Norden mit vier wuchtigen eckigen Betonsäulen, zunächst nicht
begehbare Gebäude, ein umzäunter Brunnen, Warnschilder am südlichen Rasenbeginn
und ein Spielerstart davor. Die finale Abstimmung legte 720 s, zwölf Symbole,
40 Passanten, fünf bis zwölf Spieler, `abstand: 25`, Seed 10, `tageszeit: 0.75`
und `polizei_tempo: 3.4` fest. Der Warntext wurde ausdrücklich von „stregstens“
zu „strengstens“ korrigiert. #92 „Showdown“ bleibt separat; diese
Implementierung ändert die bestehende Symbol-Siegbedingung nicht.

Der native Follow-up-Screenshot mit SHA-256
`a40ba948f0866750f4fd698a936815a5077602f54c7f3365394afe4d23f349ff` zeigte
zerrissene Warnschildhälften. `src/client/content_mapblock.cpp` bestätigt, dass
die U-Achse der +Z-Seite entgegen der Welt-X-Achse läuft. Die Mapgen-Spalten
wurden deshalb umgekehrt; `[sheet:2x2:x,y]` und die Kachelgrößen blieben
unverändert. Der User wählte danach ausdrücklich den mittleren Längsrasen zum
Entfernen aus. Sein Warnschildpaar entfällt, die vier übrigen Längsrasen
behalten je ein korrigiertes Schild. Kreuzende Straßen unterbrechen die sieben
verbleibenden Rasenrechtecke in elf Bereiche. Acht große Bäume, eine geschlossene
Doppelglastür sowie eine schwarze Fahne links und eine blaue Fahne rechts von
der Südseite aus gesehen wurden ergänzt. Bei der nächsten Korrektur wählte der
User ausdrücklich nur die Außenhülle aus Level-Wand statt einer massiven
Gebäudefüllung. Die Fahnen wurden auf vier Nodes verlängert, die Tür auf y=1..7
halbiert und der Raum dahinter geöffnet; zehn vereinzelte Wandlampen kamen
dazu. Nach der User-Rückmeldung zur dunkleren Kanzleramtsoptik wurden diese
Lampen wieder entfernt und zunächst nur der Kubus auf seine früheren hellen
Regierungsmaterialien zurückgestellt. In der folgenden Revision wurden auch
alle H-Gebäude ausdrücklich auf helle Regierungsmaterialien umgestellt.

`tools/gen_regierung.py` erzeugt `level10.txt` deterministisch. Die
Außenhüllen des Kubus `(104..153,8..46)` und aller sechs H-Regionen verwenden
`government_wall`, `government_stone`, `government_window`,
`government_window_lit` und `government_roof`; nur die eigentliche
Levelbegrenzung bleibt aus `perimeter`. Die K-Hülle reicht auf y=1..24 mit
Dach auf y=25, H-Wände auf y=1..12 mit durchgehendem Dach auf y=13 und zweitem
Dachrand auf y=14. Alle Innenräume bleiben hohl und versiegelt. An jeder
Straßenseite der sechs H-Regionen sitzt nahe der Regionsmitte ein geschlossenes,
unzerstörbares Paar aus `government_door_lower` und `government_door_upper`,
insgesamt 22 Türen. Vier 4×4-Säulen erreichen y=16 plus Kappe auf y=17. Nur Level 10 emergiert bis y=32, Bestandslevel behalten y=21.
An z=46 bauen Glas auf x=123..127 und 130..134 sowie Rahmen auf
x=122,128,129,135 eine Doppeltür auf y=1..7 mit Sturz auf y=8. `government_glass`
ist kollisionsaktiv, unzerstörbar und unbesprühbar; direkt dahinter ist Luft.
Die 2×4-Fahnenatlanten sitzen auf y=7..10 mit Blau auf x=120..121 und Schwarz
auf x=136..137. Die zehn zwischenzeitlichen `lantern_on`-Lampen auf y=4 sind
entfernt. Der Brunnen um `(128,88)` hat 613
Wasser-, 184 Steinrand- und 212 Zaunzellen; `fence_height = 2` gilt nur im
Skin `regierung`.

Der mittlere Längsrasen `(120..132,144..232)` ist entfernt und bildet einen
freien Zentralweg. Die übrigen Rasenflächen umfassen 6.231 `G`-Zellen in elf
zusammenhängenden Bereichen. Acht `T`-Marker stehen auf ebenfalls geschütztem
Rasen und bauen je einen Stamm auf y=1..10 sowie eine sieben Nodes breite
Krone auf y=7..13. Vier
Warnschilder bei z=233 sind je zwei Nodes breit und hoch und zeigen nach Süden
auf y=1..2. Ihr Text lautet exakt `RASEN BETRETEN, STRENGSTENS VERBOTEN`.
Der Spawn `(128,244)` liegt südlich davor. 24 S-Ziele haben paarweise strikt
mehr als 25 Nodes Abstand.

`agitator.check_grass_alarms()` und der Core-Wrapper um `on_use_spray` rufen
bei Betreten beziehungsweise einem tatsächlich neu angelegten Sprühjob auf
`protected_lawn = 1` gemeinsam `agitator.grass_alarm_at()` auf. Die Funktion
wählt über `nearest_patrol_alarm_at()` ausschließlich die nächste aktive
Patrouille im Zustand `PATROL`, ohne Sound; `shop_alarm_at()` bleibt als Alias
für die Mall erhalten. Stehen bleiben und abgelehnte oder doppelte Sprühstarts
lösen nichts erneut aus. Betreten und Sprühen teilen einen achtsekündigen
Cooldown pro Spieler. Gefangene und gewöhnliches Gras sind ausgenommen. `npc_blocked = 1` hält Passanten-Spawns, Wanderziele und
Bewegungen vom Rasen fern, ohne Spieler zu sperren. Levelstart, -ende und
Spielerverlassen setzen den Alarmzustand zurück.

Der Python-Validator bestätigt 46.402 zusammenhängende Wegzellen und 52.633
Spielerzellen inklusive freier Rasenzellen. Der Post-Build-BFS erreicht exakt
diese 52.633 Zellen; Baumstämme sowie freie H- und Kanzleramtsinnenräume
bleiben versiegelt. Alle 30 Cop-Routen sind positiv und auf Straßen/Plätzen,
alle 40 NPC-Spawns und 800 Wanderziele bleiben auf Nicht-Rasen-Wegen. Ein
zusätzlicher Test integriert die reale NPC-`on_step`-Velocity über 200
Schritte von `(147,172)` zum validierten Ziel `(161,172)` und prüft jeden
betretenen Bodennode einschließlich Ausweichen und Zielwechseln; vor der
Korrektur erfolgte der erste Raseneintritt bei Schritt 5.
Behavior-Tests prüfen zusätzlich die Voxelgeometrie der Regierungsmaterialien
an Kubus und H-Häusern, 22 geschlossene Türen an den Straßenseiten, die Hüllen
und Lampenfreiheit, die Nische hinter der Tür, Glas, Fahnen, Bäume, Säulen,
Brunnen und Schilder, Warnschildkacheln und Direktplatzierung, stummen
Ersteintritt und Sprühstart, gemeinsamen Cooldown, zweiten freien Cop, Suche,
gewöhnliches Gras, Gefangene, 256er-HUD-Grenzen, Menü, Symbolabstand,
Auto-Advance aus Level 9 und finalen Sieg mit Cleanup bis `(255,255)`.
Der Sprühstart läuft dabei über den registrierten Craftitem-`on_use`-Callback,
nicht nur über einen Direktaufruf der Lua-Funktion. Level 10 beginnt bei
x=2700 und endet bei x=2955. Der Ladezeit-Assert
verhindert überlappende Origins; bis zum nächsten 300er-Raster bleiben 44
Nodes frei.

`tools/gen_regierung_texturen.py` erzeugt elf originale PNG-/SVG-Paare ohne
externe Bildpixel oder Systemfont. Acht Materialien einschließlich Glas sind
64×64, das Warnschild 128×128 und beide Fahnenatlanten 128×256 (2×4); alle
Bilder sind auf höchstens 16 Farben reduziert. Die Bildprüfung bestätigte die
alten und neuen Schildhälften, alle vier Warnzeilen, helle Glasreflexe über
Beton sowie die schematische Südansicht mit halb hoher Doppeltür und vier Nodes
langen Fahnen, schwarz links und blau rechts. Der Tür-Querschnitt bestätigte
die offene Nische. Ein späterer schematischer Südvergleich zeigte die helle
Regierungsfassade statt der dunklen Level-Mauer, unveränderte Tür und Sturz
sowie schwarz links und blau rechts. Ein weiterer Südvergleich zeigt den
H-Flügel mit heller Fassade, Sockel, Gesims, Fensterreihen und eigenem Dach;
beide sind keine nativen Luanti-Nachweise.
Die Materialkorrekturen änderten keine PNG-Dateien, sondern nur die Zuweisungen
an Kubus und H-Häusern. Die 22 Haustüren verwenden unverändert die vorhandenen
Altstadt-Türtexturen in neuen unzerstörbaren Regierungs-Nodes. Hashes und
Lizenzabgrenzung stehen in `docs/textur-beispiele/regierung/QUELLE.md`.
Das CC0-Kanzleramtspanorama und
das CC-BY-SA-Brunnenfoto wurden nur als Referenzen geprüft, nicht heruntergeladen
oder abgeleitet.

Der zeilenweise PNG-Writer rendert die 768×768-Minimap weiter in etwa 0,1 s.
Achtzehn Generatorläufe erzeugten über alle 406 erfassten Projektdateien einen
Hash-Diff von 0; TXT und Minimaps der Level 1–9 haben null Diff gegen
`origin/main`. Das ist eine Generator-Messung, keine native Performanceaussage.

Issue #128 reduzierte die Unit-Suite im isolierten Vergleich von 252,770 s auf
20,789 s; nach den Review-Nachträgen zu PR #129 sind es 19,652 s. Alle fünf
Generatoren nutzen jetzt `generator_sampling.select_farthest` mit inkrementellen
Mindestabständen und einheitlichem Guard für leeres `initial`. `SamplingTests`
vergleicht 55 feste und deterministische Zufallsfälle je Generator mit einer
naïven Referenz. Fünf Testklassen teilen ein Basisgitter über
`CachedGeneratorTestCase` und mutieren tiefe Kopien. `make_map(grid)` existiert
nur bei diesen fünf teuren Generatoren; Stadtpark und Industriebrache behalten
ihre parameterlose Variante. Standardaufrufe und alle committed Karten bleiben
byteidentisch.

Issues #116 und #118 sind ebenfalls konsistenzgesichert: Die Chatcommand-Hilfe
bildet ihren Wertebereich aus `#agitator_mapgen.LEVELS`, `game.conf` nennt nur
"Mehrere Level", die Spec verwendet wie `STUCK_SKIP_TIME` 1,0 s und die
Mapgen-Legende erklärt `! tageszeit`. Ein Behavior-Check prüft die tatsächliche
Command-Ausgabe; `DocumentationConsistencyTests` pinnen Beschreibung,
Spec-Konstante und Legende gegen den Code.

Verifiziert: 851/851 Behavior-Checks, 103/103 Unittests in 19,958 s, 12/12
Detection-Tests, Luacheck 1.2.0 mit 0 Warnungen/0 Fehlern in 26 Dateien,
Pyflakes ohne Befund und saubere Whitespace-Checks. Der Coverage-Lauf endete
nach 781 s mit Exit 0 bei 309/309 Funktionen (100 %) und 5489/5531 Zeilen
(99 %); `players.lua` 224/225, Core 353/354, Nodes 348/348, Mapgen 1310/1315,
Wander 215/215 und Police 567/580 Zeilen.

Die ursprünglichen fünf Mutationsproben waren exakt attribuiert und
byteidentisch restauriert: Rasenalarm deaktiviert 839/842 mit drei FAILs,
Cooldown deaktiviert 841/842 mit einem FAIL, Kubushöhe reduziert 841/842 mit
einem FAIL, Warnschildspalten getauscht 841/842 mit einem FAIL und NPC-
Rasensperre deaktiviert 839/842 mit drei FAILs. Die vier Follow-up-Proben
erreichten ebenfalls ihre exakte Attribution: alte Schild-UV 843/844 mit einem
FAIL, Stamm um einen Node reduziert 843/844 mit einem FAIL, Glas-Kollision
deaktiviert 842/844 mit zwei FAILs und Fahnenseiten vertauscht 843/844 mit
einem FAIL. Der abschließende Restore-Lauf erreichte wieder 844/844.

Die damaligen fünf Shell-Mutationsproben wurden ebenfalls exakt atribuiert und
byteidentisch restauriert: Türhöhe auf y=1..14 zurückgedreht 844/845 mit einem
FAIL, Wand hinter der Glastür 843/845 mit zwei FAILs, H-Hülle auf
Regierungsmaterial zurückgestellt 844/845 mit einem FAIL, Fahnen auf zwei
Nodes verkürzt 844/845 mit einem FAIL und Lampen entfernt 844/845 mit einem
FAIL. Der finale Restore-Lauf erreichte wieder 845/845.

Die damaligen drei Material-Mutationsproben sind ebenfalls exakt
attribuiert und byteidentisch restauriert: Kubus wieder auf `perimeter`,
H-Wand auf Regierungsmaterial und eine einzelne wieder eingefügte Lampe
erzeugten je 844/845 mit genau einem passenden FAIL. Der Restore-Hash des
Mapgen ist `97b85bc88b7d7cf951b3c0c5ad65f10a84ab1274a0efe9c30103d3090f859bc7`;
danach lagen wieder 845/845 Checks vor.

Der Review zu PR #115 reproduzierte den NPC-Raseneintritt bei Schritt 5. Der
neue Bewegungstest maß vor dem Fix 103 blockierte Bodenkontakte und 845/846
Checks; mit der Front-Bodenprobe sind es 846/846 ohne Raseneintritt. Auf
User-Wunsch verwenden jetzt auch alle H-Häuser helle Regierungsmaterialien.
Drei neue Mutationsproben für entfernte Bodenprobe, H-Wände aus `perimeter`
und H-Innendach aus `perimeter` erzeugten je genau einen passenden FAIL bei
845/846. Restore-Hashes sind Mapgen
`c5e36c4f7cb09986c6c7b83429ba11232fdfaa8cfcef024b8d2597449ccfd12e` und Wander
`b5dba422f0fbe5d50e41ebfa4d8ce726fe73181402995860233b32c0380f43fa`; danach
lagen wieder 846/846 Checks vor.

Die vier aktuellen Mutationsproben sind ebenfalls exakt attribuiert und
byteidentisch restauriert: Sprühhook deaktiviert 848/850 mit zwei FAILs,
Türplatzierung deaktiviert 848/850 mit zwei FAILs sowie Türkollision und
Unzerstörbarkeit einzeln entfernt je 849/850 mit genau einem passenden FAIL.
Restore-Hashes sind Core `128101906578629ea182e7702312f40fe658f451f74e783ec1ac8814f26ed03b`,
Mapgen `6b75463156ff96bc9d82f28f7d36846a95c1ea1e536ecfdf46a16679d37cbff9` und
Nodes `4a8d14ecea0d344cfbe264a75d0d31cf6fa5afbdc067c4a11f4c296ab2d35c13`;
danach lagen wieder 850/850 Checks vor.

Native Kanzleramts- und H-Haus-Optik, Lesbarkeit der Schilder und Fahnen im
Spiel, tatsächliche NPC-Bewegung, Sprühalarm, Polizei-Anfahrt und Rasensuche,
Türkollision, Helligkeit und ABM-Performance mit 30 Cops auf 65.536
Karten-Zellen bleiben für den User-Playtest offen. #89 ist der fachliche
Issue-Bezug. #87 wird nicht vor dem Merge und ohne ausdrückliche Freigabe
geschlossen; #92 und #112 bleiben ebenfalls offen.

Issue #122 korrigiert den Minimap-Fenster-Clamp: `clamp_axis()` zentriert
Achsen mit `size <= 2 * RANGE` und klemmt nur größere Achsen. `setting_int()`
begrenzt `RANGE` auf 8–64 und `PPN` auf 1–8; die vorhandenen Grenzen in
`settingtypes.txt` wurden nicht doppelt eingeführt, sondern durch einen
Konsistenztest gegen Code und Generatorauflösung gepinnt. Die Basis-PNGs
bleiben bei 3 px/Node. Nur abweichendes `PPN` erzeugt einen escaped
`[resize]`-Modifikator; der Default-Pfad und die exakten Edge-Texturerwartungen
für Level 7–10 bleiben unverändert.

Fünf Behavior-Checks prüfen 175 Texturkombinationen aus sieben Kartenformen
(16×16, 17×17, 16×64, 64×16, 48×48, 128×128 und 256×256), Mittelposition und
allen Ecken sowie Default, Minimum, Maximum und überschrittenen Settings. Geprüft
werden Canvasgröße, achsenweise Basis-Offsets, der vollständige 9×9-Eigenpunkt
und das escaped Resize. Verifiziert sind 856/856 Behavior-Checks, 104/104
Unittests in 20,582 s, 12/12 Detection-Tests, Luacheck mit 0 Warnungen/0
Fehlern in 26 Dateien, Pyflakes ohne Befund und saubere Whitespace-Checks.
Coverage: 311/311 Funktionen (100 %), 5502/5544 Zeilen (99 %); `minimap.lua`
8/8 Funktionen und 118/120 Zeilen. Die zwei Restzeilen sind die älteren
defensiven Marker-Guards in Z82 und Z91.

Drei Mutationsproben waren exakt attribuiert und byteidentisch restauriert:
alter Clamp 853/856 mit drei FAILs, fehlende Setting-Grenzen 854/856 mit zwei
FAILs und fehlendes Basis-Resize 852/856 mit vier FAILs. Der Restore-Lauf
erreichte wieder 856/856. Die tatsächliche Client-Darstellung und das Fehlen
der Engine-Warnung in einer nativen Luanti-Sitzung bleiben für den User-
Playtest offen; es gab keine native Ausführung durch den Agenten.

Issue #124 bereinigt sechs Metadaten- und Robustheitskanten ohne Änderung am
Gameplay der Node-Gruppen: Der `agitator_nodes`-Header beschreibt die
Standardgruppe jetzt als mit Spitzhacken abbaubar und verweist auf
überschreibende Spezial-Nodes. `agitator_tag/mod.conf` nutzt wie `game.conf`
Luanti 5.17 und entfernt die ungenutzte `default`-Dependency; die Mod-Doku
beschreibt nur noch die gepflegte Spielmod-Fassung. Das FOV-Setting ist auf
10–180 Grad begrenzt. Ein leeres Level-Menü liefert einen erklaerenden
Fehlertext an Funktion und Chatcommand. Levelstart und Menü formatieren
Bruchsekunden mit `math.floor`, ohne `time_left` zu veraendern. Die historische
`minor-changes.md` ist aus WISSEN verlinkt.

Drei Behavior-Checks decken leeren Menuefall, Menue-Zeit und Levelstart-Zeit
mit `300.5` ab; vier Konsistenztests pinnen Node-Header, Mod-Metadaten,
FOV-Grenzen und den Minor-Changes-Link. Verifiziert sind 859/859
Behavior-Checks, 108/108 Unittests in 21,588 s, 12/12 Detection-Tests,
Luacheck 1.2.0 mit 0 Warnungen/0 Fehlern in 26 Dateien, Pyflakes ohne Befund
und saubere Whitespace-Checks. Coverage nach 13:43 min: 311/311 Funktionen
(100 %) und 5502/5544 Zeilen (99 %); `menu.lua` 73/73 Zeilen.

Sieben Mutationsproben waren exakt attribuiert und byteidentisch restauriert:
alte leere Menue-Rueckgabe 858/860 mit zwei FAILs (Issue-Check und i18n),
fehlendes Floor im Menue 858/859 und im Levelstart 858/859 mit je einem FAIL;
alter Node-Header, alte Mod-Metadaten, FOV 360 und fehlender Minor-Changes-Link
erzeugten je genau einen passenden Unittest-FAIL. Der Restore-Lauf erreichte
wieder 859/859.

Issue #121 räumt fünf interne Altlasten auf, ohne die beabsichtigte Spiellogik
zu ändern: `chase_end` löscht den Registry-Eintrag nach der letzten
Verfolgung statt eine Null zu behalten. Der Graffiti-Leave-Handler löscht
den Cooldown auch ohne aktiven Spruehjob. Der wirkungslose `respawn_all()`-
Aufruf beim Script-Init ist entfernt; der 2-s-Globalstep für geladene
Mapblöcke bleibt. Die ungenutzten Exporte `speed_for` und `perceived_dist`
sind gestrichen. `count_graffiti_near` heißt jetzt `has_graffiti_near` und
liefert entsprechend seines Namens echte Boolesche Werte.

Zwei Behavior-Checks prüfen die Chase-Registry direkt über ihren Upvalue und
den Logout ohne aktiven Job; zwei Konsistenztests pinnen Init-/Export-
Cleanup und das boolesche Näherungsprädikat. Verifiziert sind 861/861
Behavior-Checks, 110/110 Unittests in 21,161 s, 12/12 Detection-Tests,
Luacheck 1.2.0 mit 0 Warnungen/0 Fehlern in 26 Dateien, Pyflakes ohne Befund
und saubere Whitespace-Checks. Der einmalige Abschluss-Coverage-Lauf nach
14:08 min erreichte 311/311 Funktionen (100 %) und 5501/5543 Zeilen (99 %);
alle neuen Cleanup-Pfade wurden ausgeführt.

Issue #123 teilt die Testinfrastruktur ohne Änderung an produktivem Spielcode:
`behavior_test.py` ist nur noch der Lupa-Einstieg. Der Engine-Stub liegt in
`tools/ltest/stub.lua`, Coverage-Hook und -Dump sind ebenfalls separat. 51
fachlich benannte Domänen unter `tools/ltest/domains/` ersetzen die beiden
großen Inline-Chunks; keine Lua-Datei überschreitet 400 Zeilen. `loader.lua`
und `loader.py` erhalten die ursprüngliche Lade- und Side-Effect-Reihenfolge.
Sechs Scope-Umgebungen bilden die früheren Chunk- und Level-`do`-Locals ab;
`manifest.py` pinnt ihre Elternbeziehung und die Domänenreihenfolge.

`tools/ltest/mod_files.py` ist jetzt die gemeinsame Quelle für die direkten
Behavior-Mods und die zusätzlichen indirekten Coverage-Dateien. Die CI
installiert `lupa==2.9`, `pillow==13.0.0` und `pyflakes==4.1.0` ausschließlich
aus `tools/requirements-test.txt`. `tools/README.md` dokumentiert die
Lua-Abweichung: produktiv LuaJIT/Lua 5.1, CI/Detection Lua 5.4 mit `lua54c`,
Behavior über Lupa 2.9 (bisherige Laufzeit Lua 5.5) mit `math.atan2`-Shim.
Ein LuaJIT-Lauf wird nicht behauptet.

Sechs neue Strukturtests pinnen Dateigrößen, Manifest und Scopes, Loader- und
Random-Seed-Reihenfolge, Mod-Katalog, Dependency-Pins und Versionsdoku. Der
Split-Lauf erreichte 861/861 Behavior-Checks; alle 861 PASS-Namen stimmten exakt
in ihrer Reihenfolge mit der Issue-#121-Baseline überein. Verifiziert sind
861/861 Behavior-Checks, 116/116 Unittests, 12/12 Detection-Tests, Luacheck
1.2.0 mit 0 Warnungen/0 Fehlern in 82 Dateien, Pyflakes ohne Befund und
saubere Whitespace-Checks. Auf ausdrücklichen User-Wunsch wurde für #123
kein Coverage-Lauf ausgeführt.

Review PR #134 (P2) bemängelte, dass die Strukturtests die Domänen nur als
Mengen verglichen und eine Vertauschung trotz grüner Checks akzeptierten.
`tools/ltest/expected_steps.txt` pinnt jetzt alle 51 Umgebung-/Domänenpaare in
exakter Reihenfolge. `tools/ltest/expected_checks.txt` enthält die 861
PASS-Namen aus der Base; `BehaviorLoader.verify_check_sequence()` vergleicht
sie nach jedem Lauf eintragsweise und meldet die erste Abweichung. Die
Review-Mutation `late_026` ↔ `late_027` ließ weiterhin alle 861 Einzel-Checks
bestehen, scheiterte aber jetzt sowohl im Strukturtest als auch im
Behavior-Lauf mit Exitcode 1 (PASS-Eintrag 698, erwarteter und tatsaechlicher
Name im Fehler). Das Manifest wurde bytegenau restauriert. Eine zusaetzliche
nicht-invasive Random-Call-Hook-Probe bestaetigte die 4.304 Aufrufe aus dem
Review, wurde wegen ihrer gemessenen 105-s-Laufzeit aber nicht in den
Standardlauf uebernommen; die Domänen- und PASS-Sequenz bleibt dadurch ohne
nennenswerte zusaetzliche Laufzeit gepinnt.

Issue #112 wird nur im Teilbereich LEVEL_SIZE bereinigt; die uebrigen Punkte
bleiben offen. Der Perimeter-Test in `early_001_start_level_1_ok.lua` nutzt
jetzt `agitator_mapgen.level_size(1)` statt der festen Legacy-Konstante. Die
ungenutzte Konstante `agitator_mapgen.LEVEL_SIZE = 128` ist entfernt; zwei
aktive Kommentare und die Core-Doku beschreiben die Kartenmasse nur noch als
Alternative zu einer festen 128er-Groesse. Ein neuer Konsistenztest prueft alle
produktiven Mods und Behavior-Domaenen auf verbleibende `LEVEL_SIZE`-Verweise
und pinnt den `level_size(1)`-Zugriff. Vor dem Fix scheiterte er an genau den
vier alten Verweisen und am Perimeter-Zugriff, danach ist er gruen.

Der bereits vorhandene Load-Zeit-Assert gegen Level-Ueberlappung und die
Origin-Tests bleiben unveraendert. Die Parametrisierung der fest auf 192 oder
256 ausgelegten Generatoren sowie die native Menue-Lesbarkeit sind weiterhin
offene, groessere Restpunkte aus #112; der zugehoerige PR referenziert das Issue
deshalb nur und schliesst es nicht. Verifiziert sind 861/861 Behavior-Checks,
117/117 Unittests in 20,230 s, 12/12 Detection-Tests, Luacheck mit 0
Warnungen/0 Fehlern in 82 Dateien, Pyflakes ohne Befund und saubere
Whitespace-Checks. Der einmalige Abschluss-Coverage-Lauf nach 15:20 min
erreichte 311/311 Funktionen (100 %) und 5500/5542 Zeilen (99 %);
`agitator_mapgen/init.lua` kommt auf 40/40 Funktionen und 1309/1314 Zeilen,
`agitator_core/init.lua` auf 24/24 Funktionen und 355/356 Zeilen.

Issue #126 bündelt den statischen Doku-Drift-Schutz in `tools/test_docs.py`.
Fünf Tests prüfen jetzt: Leveldateien gegen die README-Tabelle und die
zahlfreie `game.conf`-Beschreibung; alle 33 Setting-Aufrufe gegen Typ und
Default in `settingtypes.txt` und `mods/agitator_tag/README.md`; neun explizit
gelistete Polizei-/Suchkonstanten gegen `TECHNISCHES_SPEC.md`; sämtliche von
`load_levels()` gelesenen Meta-Schlüssel gegen die Lua-Kartenlegende; sowie
Skins-Schlüssel und jeden Lua-`ground`-Buchstaben gegen die Python-Minimap-
Paletten. Die drei älteren Einzeltests für Levelanzahl, Stuck-Timer und
`tageszeit` wurden dorthin migriert, damit eine Drift nicht doppelt gemeldet
wird. Der neue Legendencheck fand zusätzlich das bisher fehlende
`! house_doors`; der Eintrag ist jetzt im Mapgen-Kopf ergänzt.

Fünf Mutationsläufe gegen die komplette Unit-Suite bestaetigen die
Definition of Done: veraenderte README-Levelnummer, Setting-Default,
`SUSPICION_TIME`, entfernte `house_doors`-Legende und ein fehlender
Mall-Palettenbuchstabe erzeugten bei jeweils 119 Tests genau einen Failure im
jeweils zustaendigen neuen Test. Alle Mutationen wurden bytegenau restauriert.
Verifiziert sind 861/861 Behavior-Checks mit unveraenderter PASS-Sequenz,
119/119 Unittests, 12/12 Detection-Tests, Luacheck mit 0 Warnungen/0 Fehlern
in 82 Dateien, Pyflakes ohne Befund und saubere Whitespace-Checks. Auf
ausdruecklichen User-Wunsch wurde fuer #126 kein Coverage-Lauf ausgefuehrt.

Issue #125 extrahiert die bisher mehrfach kopierten SVG-Helfer nach
`tools/svg_ableitung.py`: Pfad-Tokenizer und Parser inklusive kubischer
Flattening-Funktion, generischer ET-Rasterizer, Farbparser, Offset-/Plateau-
Blend, Crop-Ableitung, Download sowie PNG-/Base64-/Wrapper-Schreiber. Das Modul
hat beim Import keine Datei- oder Netzwerk-Seiteneffekte. Die vier
`ableiten.py`-Dateien sind jetzt schlanke Rezepte mit ihren spezifischen
Quellen, Crops, Blend-Parametern, Torelementen und Wrapper-Texten; die
`importlib`-Ladevorgänge und doppelten Helferdefinitionen sind entfernt.

Vor dem Refactoring reproduzierten alle vier alten Skripte ihre committed
Ausgaben byteidentisch. Danach reproduzierten alle vier neuen Rezepte jeweils
PNG und SVG-Wrapper mit exakt denselben acht SHA256-Hashes. Beim Schotter wurde
das offizielle Original mit 13.258.915 Bytes verwendet; es bleibt wie bisher
nicht committed. Die vier `QUELLE.md`-Dateien verweisen weiterhin auf die
Openclipart-Quellen und jetzt auf das gemeinsame Helfermodul.

Drei neue Tests in `tools/test_svg_ableitung.py` pinnen die fehlenden
Helferdefinitionen in den Rezepten, die Import-Seiteneffektfreiheit und eine
offline byteidentische Sheddach-Reproduktion. Verifiziert sind 861/861
Behavior-Checks mit unveraenderter PASS-Sequenz, 122/122 Unittests, 12/12
Detection-Tests, Luacheck mit 0 Warnungen/0 Fehlern in 82 Dateien, Pyflakes
ohne Befund und saubere Whitespace-Checks. Auf ausdruecklichen User-Wunsch
wurde fuer #125 kein Coverage-Lauf ausgefuehrt.

Issue #119 zentralisiert alle lesenden Zugriffe auf `TagAgitator.config` ueber
`config.get`: `nil` und negative Zahlen verwenden den Default, `0` nur mit
explizitem `allow_zero = true`; `min` ergaenzt eine Untergrenze. Die sechs
bisherigen lokalen Fallback-Helper delegieren jetzt dorthin. Direkte
Feld-Lesezugriffe sind durch einen Architekturtest verboten; direkte
Zuweisungen bleiben nur fuer Level-Overrides, `reload` und den Debug-Schalter.
Die acht Settings mit erlaubtem `0` und ihrer Bedeutung sind in
`settingtypes.txt` und im Mod-README dokumentiert.

Sieben neue Behavior-Checks in jetzt 52 Domaenen decken die Zentralregel,
Sicht-Defaults, NPC-Tempo, Patrouillen-Rechteck sowie die 0-Ausnahmen bei
Verstaerkung und Spruehen ab. Drei neue Unittests in `tools/test_config.py`
pinnen zentrale Lesezugriffe, dokumentierte 0-Bedeutungen und exakt passende
`allow_zero`-Opt-ins. Der eigenstaendige Detection-Test laedt dazu die echte
`config.lua` statt einen zweiten Helper zu stubben.

Verifiziert sind 868/868 Behavior-Checks, 125/125 Unittests, 12/12
Detection-Tests, Luacheck mit 0 Warnungen/0 Fehlern in 83 Dateien, Pyflakes
ohne Befund und saubere Whitespace-Checks. Der einmalige Abschluss-Coverage-
Lauf nach 14:27 min erreichte 312/312 Funktionen (100 %) und 5499/5541
Zeilen (99 %); `config.lua` liegt bei 9/9 Funktionen und 102/102 Zeilen
(jeweils 100 %).

Issue #120 exportiert `play_state_sound` als
`TagAgitator.police.play_state_sound`. `cop_ai.lua` verwendet den Helper fuer
Verdacht, Verfolgung, Verhaftung und Verstaerkung mit den jeweiligen Settings,
den bisherigen Default-Sounds und `agitator.player_gender(player)`. Der eigene
`cop_sound`-Pfad mit `COP_SOUND_DIR`, wiederholtem `io.open`, festem Gain und
ohne `_w`-Auswahl ist entfernt.

Vier neue Behavior-Checks in jetzt 53 Domaenen belegen weibliche und
maennliche Spieler-Cop-Stimmen, konfigurierte Sound-Listen, Gain 0,35 sowie
Chase- und Call-Setting. Zwei Unittests in `tools/test_cop_sound.py` pinnen
die gemeinsame API ohne eigenen Soundpfad und die vier unveraenderten
Default-Namen. Mod-README und technische Spec beschreiben die gemeinsame
Maschinerie.

Verifiziert sind 872/872 Behavior-Checks, 127/127 Unittests, 12/12
Detection-Tests, Luacheck mit 0 Warnungen/0 Fehlern in 84 Dateien, Pyflakes
ohne Befund und saubere Whitespace-Checks. Der einmalige Abschluss-Coverage-
Lauf nach 14:27 min erreichte 311/311 Funktionen (100 %) und 5498/5539
Zeilen (99 %); `cop_ai.lua` liegt bei 15/15 Funktionen und 224/224 Zeilen
(jeweils 100 %).

Issue #127 macht nach ausdruecklicher User-Praezisierung nur das Kartenzeichen
`#` scorefrei; `H` bleibt bespruehbar und zaehlt weiter. Der neue Helper
`agitator_mapgen.is_exterior_wall(level,pos)` wertet das Zeichen am
levelbezogenen Kartenraster aus, unabhaengig vom Node-Namen. Der Core-Wrapper
bestimmt vor dem Platzieren den tatsaechlichen Zählkandidaten aus Levellauf,
Levelgebiet, `#`-Regel und Mindestabstand. Erst ein erfolgreiches Decal
aendert Score und `counted_symbols`; Fehlversuche bleiben ohne Score und ohne
Abstandswarnung. `#`-Decals bleiben in Storage und Welt erhalten, loesen aber
weder Score noch Sieg aus und koennen beim Uebermalen keinen Scoreverlust
verursachen.

`graffiti.place_graffiti` nimmt den Zählstatus als vierten Parameter entgegen
und persistiert ihn als `counted = true/false`. Alte Storage-Eintraege ohne
Flag bleiben unverändert und werden beim Laden nicht nachtraeglich gecountet.
Levelkarten, Node-Definitionen, Texturen und Minimaps bleiben unveraendert.

Zwoelf neue Behavior-Checks in jetzt 54 Domaenen decken `#` und `H` bei
identischem Node-Namen, Decal/Storage, HUD 0/4 -> 1/4, Mindestabstand,
Persistenz und Legacy-Eintraege, Maler-Entfernung sowie Sieg nur mit `#` und
anschliessend mit `H` ab. Verifiziert sind 884/884 Behavior-Checks, 127/127
Unittests in 22,014 s, 12/12 Detection-Tests, Luacheck mit 0 Warnungen/0
Fehlern in 85 Dateien, Pyflakes ohne Befund und saubere Whitespace-Checks.
Der genau einmalige Abschluss-Coverage-Lauf nach 864 s (14:24 min) erreichte
312/312 Funktionen (100 %) und 5516/5557 Zeilen (99 %). Die neuen Funktionen
sind vollstaendig aufgerufen: `graffiti.lua` 27/27, `agitator_mapgen/init.lua`
41/41 und `agitator_core/init.lua` 24/24. Deren Zeilenwerte sind 332/336,
1316/1321 und 365/366; saemtliche gemeldeten Missing-Zeilen gehoeren zu
älteren Lade-, Fallback- oder defensiven Pfaden, nicht zum neuen `#`-Code.
Das ist ein gestubbter Lupa-/Lua-Lauf, keine native Luanti-Spielerfahrung.

Issue #99 ergaenzt die Schuettelphase um eine sichtbare Wield-Animation. Nach
User-Feedback wurde das zuerst gebaute HUD-Overlay vollstaendig verworfen:
Die Dose soll wie das normale Held-item aussehen und sich bewegen. Das
Craftitem besitzt deshalb eine animierte `wield_image` mit acht 128×128-Frames
und 0,4 s Loopdauer. `tools/gen_spray_viewmodel.py` erzeugt dafuer den
128×1024-Strip `spray_can_shake.png`; die bestehende relative
`Arm_Right`-Animation bleibt fuer die Drittperson erhalten.

Nur der ausgewaehlte Itemstack erhaelt waehrend der Phase per Metadatum den
abweichenden Texturnamen `spray_can_shake.png`. Die Engine uebernimmt dabei
nur den Namen und behaelt die Animationsdefinition des Craftitems. Die Frames
laufen dadurch client-seitig ohne frameweise Stack-Updates oder wiederholte
Item-Wechselanimationen. Start und Stopp schreiben jeweils genau einmal ueber
Wield-Liste und -Index. Vorheriger Stack und Wield-Metadaten werden bei
Phasenende, Abbruch, Slot-Wechsel, Drehen und Logout restauriert.

Sieben Behavior-Checks in 55 Domaenen decken Start/Doppelstart, fehlende
HUD-/Frame-Updates, Phasenwechsel, Loslassen, Slot-Wechsel, Drehen und Logout
ab. Zwei Generator-Tests pruefen byteidentische Strip-Reproduktion,
Transparenz, Symmetrie und unbeschnittene Frames. Verifiziert sind 891/891
Behavior-Checks, 129/129 Unittests in 21,831 s, 12/12 Detection-Tests,
Luacheck mit 0 Warnungen/0 Fehlern in 86 Dateien, Pyflakes ohne Befund und
saubere Whitespace-Checks. Auf ausdruecklichen User-Wunsch wurde kein
Coverage-Lauf ausgefuehrt. Strip und Restore-Logik sind im Stub geprueft;
native Client-Darstellung und tatsaechliche Bewegungsfluessigkeit bleiben
ein offener Playtest.

Issue #101 ergaenzt die Spruehphase um einen dezenten Wand-Nebel; die Dose
bleibt durch die statische Basis-Wield-Textur aus #99 ruhig. Nach mehreren
nativ sichtbaren, aber weiterhin diskreten Partikelvarianten verwendet die
Fassung keine Hauptpartikel mehr. Die Einzelwolke aus Commit 4ec34f2 war in
den nativen Frames bei 40, 55 und 85 % deutlich sichtbar; Position und Wachstum
waren damit bestaetigt, aber sie wirkte wie eine zentrierte, dunkler werdende
Scheibe. Die erste Vier-Wolken-Fassung aus 9e4353e zeigte im nativen GIF
versetzte Wolken und ihr Ausblenden, wurde gegen Ende aber zu schwach. Die
aktuelle Fassung verlaengert deshalb die Lebensdauer der vier Entities
`agitator_tag:spray_cloud` und erhoeht ihre Deckkraft leicht.

Die Wolken erscheinen bei 0, 18, 36 und 54 % der Spruehdauer und leben jeweils
85 % davon. Deterministische Offsets in den Tangentialachsen verteilen sie um
`node_pos + face_dir * DECAL_OFFSET`; der gemeinsame `decal_rotation`-Helper
gilt fuer Wand, Boden und Decke. Alle 0,05 s waechst jede Wolke waehrend der
ersten 65 % ihrer Lebensdauer von 0,10 auf individuell 0,30–0,38 Nodes. Die
Opacity blendet in den ersten 18 % ein und in den letzten 42 % aus, mit Maxima
von 115–130/255; die ersten beiden Wolken werden per `^[brighten` heller, die
letzten beiden per `^[multiply:#808080` dunkler gerechnet.
`visual = "upright_sprite"`, `use_texture_alpha = true`,
`glow = 2`, `shaded = false`, leere Collisionboxen und `static_save = false`
gehoeren zur Definition. `spray_effect_stop` entfernt alle Wolken beim
Symbolende und bei jedem Abbruch sofort. Bei Spruehdauer 0 entstehen weder
Entities noch Effekt-Timer.

`tools/gen_spray_mist.py` erzeugt die deterministische 32×32-Wolken-Textur mit
neutralgrauem RGB und wurzelbasiertem radialem Alpha-Falloff. Die Entities
setzen `spray_mist.png^[opacity:<wert>]` bei jedem Update. Acht Behavior-Checks
in 56 Domaenen decken ruhiges Wield, vier Startzeitpunkte und Offsets,
Wachstum und Ausblenden ueber 40 Schritte, Rotation, Symbolende, Loslassen,
Slot-Wechsel, Drehen, Schaden, Logout, Debug-Kontrollen und Zero-Duration ab.
Die Abbruchtests pruefen auch mehrere gleichzeitig aktive Wolken und das
Ausbleiben neuer Entities nach dem Cleanup. Zwei Generator-Tests pruefen
Reproduktion, Symmetrie, Transparenz, Alpha-Abfall und mittlere Deckkraft.

Zur nativen Fehlersuche aktiviert `/agitator_tag debug` weiterhin einen gelben
Einzelpunkt bei `dir * 1.0` und einen gelben Kontroll-Spawner bei `dir * 1.5`.
Die `Spray-Debug`-Chat-/Logzeile meldet `main=cloud` oder `main=off`,
Kontroll-ID, Position und Duration. Diese Kontrollpartikel dienen nur der
Diagnose; `spray_effect_stop` entfernt alle Wolken und den Kontroll-Spawner.

Verifiziert sind 899/899 Behavior-Checks, 131/131 Unittests in 20,429 s,
12/12 Detection-Tests, Luacheck mit 0 Warnungen/0 Fehlern in 87 Dateien,
Pyflakes ohne Befund und saubere Whitespace-Checks. Kein Coverage-Lauf auf
User-Wunsch. Einzel- und erste Mehrfachwolke sind nativ bestaetigt; die
verlaengerte, leicht deckendere Fassung ist im Stub geprueft und braucht noch
einen nativen optischen Playtest.
