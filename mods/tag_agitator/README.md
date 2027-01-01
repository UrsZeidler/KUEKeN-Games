# tag_agitator

Luanti-Spielmod (5.17+) und Kern des Spiels **K-Agitator**: Du bist ein
Untergrund-Agitator. Sprühe regimekritische Symbole an Wände – während
Polizei-Patrouillen mit Sichtkegeln durch das Gebiet streifen und dich bei
Entdeckung jagen.

Die Mod läuft als Spielmod unter `mods/tag_agitator/` im Spiel K-Agitator
(dort ist sie die einzige gepflegte Fassung); eine eigenständige Kopie wird
nicht mehr angeboten. Fehlt `textures/symbol_100mm.png`, stürzt der Mod nicht
ab: Warnung im Log und einfarbige Fallback-Textur.

Technische Details und gesammelte Fallstricke (B3D-Format, Rotationen, Sounds,
Formspecs, i18n): [../../docs/TECHNISCHES_SPEC.md](../../docs/TECHNISCHES_SPEC.md).

## Spielweise

- **Sprühdose** auf Wand, Boden oder Decke anwenden: Zuerst wird die Dose
  geschüttelt (`shake_can.ogg`, Standard 3 s – sprühen ist vorher nicht bereit,
  die Hand wackelt mit und das animierte Wield-Item schwenkt in der üblichen
  Held-Darstellung hin und her), dann steht der Spieler 3 Sekunden (Standard)
  still und sprüht (`spray_hiss.ogg`) – Aufenthaltsdauer ist Risiko. Schaden,
  Waffenwechsel, Drehen um mehr als 30°, losgelassene Maustaste, Ausloggen,
  Verhaftung sowie Levelstart, -neustart und -ende brechen den Sprühvorgang ab.
- **Sprühschutz:** Nodes mit `not_sprayable = 1` können weder beim Start noch
  durch `place_graffiti()` besprüht werden. Der gemeinsame Stadion- und
  Mall-Zaun verwendet diese Sperre und meldet „Diese Fläche kann nicht besprüht
  werden.“; es entstehen weder Sprühjob, Cooldown, Sound noch Symbol.
- **Stiller Ladenalarm:** Ein gültiger Sprühstart auf einem Node mit
  `shop_window = 1` – in der Mall beide Schaufenstervarianten – reicht für den
  Alarm; das fertige Symbol ist nicht nötig. `nearest_patrol_alarm_at()` wählt
  aus den aktiven Patrouillen ausschließlich die nächste im Zustand `PATROL`, ohne
  Telefon- oder Alarmsound. Sie erhält die Gangzelle vor dem Fenster in
  Spielerfußhöhe als `last_known`, läuft dorthin und nutzt danach die vorhandene
  Suche im Umkreis. Cops in `SUSPICIOUS`, `CHASE` oder `RETURN` werden nicht
  umgeleitet. Auch ein Cop, der bereits einem früheren Fensteralarm folgt,
  behält dessen Ziel und Suche; ein weiterer Alarm nimmt den nächsten freien
  Cop. Ein nicht ausgewählter Verdachtsfall behält Spielerziel und HUD, sodass
  seine normale Rückkehr zu `PATROL` die Anzeige wieder auf „Sicher“ setzt.
  `shop_alarm_at()` bleibt als Alias erhalten. Denselben Auswahlpunkt nutzt
  `agitator.grass_alarm_at()` in Level 10 für das Betreten und gültige
  Sprühstarts auf geschütztem Rasen; ein Core-Wrapper berücksichtigt dabei nur
  neu angelegte Sprühjobs und denselben Cooldown wie beim Betreten.
- **Sicht:** Patrouillen sehen im 140°-Sichtkegel bis 15 Nodes weit (Sichtlinie
  auf Augenhöhe). Erst Verdacht (Alarm „Verdacht", gelb), nach 1,5 s
  Verfolgung (Alarm „Verfolgung!", rot, pulsierend). Geduckte
  (Sneak) Spieler werden nur mit 40 % der Sichtweite erkannt. Das Dosenschütteln
  ist zu hören: Patrouillen im Umkreis von 12 Nodes (Standard) drehen sich in
  die Richtung des Sprühers.
- **Verstärkung:** verliert die Patrouille den Sichtkontakt zum Flüchtigen,
  ruft sie „Ich rufe meine Kollegen!" – Patrouillen im Umkreis von 30 Nodes
  (Standard) brechen Richtung letzter bekannter Position auf; jeder gerufene
  Polizist bekommt einen eigenen Suchpunkt im Umkreis von 10 Nodes, damit sie
  sich nicht an einem Punkt sammeln. Ein Ruf ist 15 s gesperrt.
- **Maler:** entdeckt die Patrouille ein Graffiti in ihrer Nähe, ruft sie den
  Maler (`ich_ruf_den_maler`); er läuft hin und übermalt das Symbol in 20 s –
  das senkt den gemeinsamen Score nur bei tatsächlich gezählten Symbolen.
  Symbole auf `#` bleiben scorefrei, `H` zählt weiter. Bei der Spawn-Suche in
  18–22 Blöcken Entfernung bevorzugt er innerhalb von bis zu 96 Versuchen
  freie Punkte mit lokaler BFS-Route; hat keiner eine Route, bleibt der erste freie Punkt mit
  Direktlauf und Timeout-Fallback erhalten.
- **Bewegung:** Der Weg vor der Patrouille wird geprüft. Eine 1-Node-Stufe
  mit freiem Kopf überwindet sie per `stepheight`, ohne zu springen. Bei
  einer Wand weicht sie seitlich aus (zunächst nach rechts), Wasser (und
  andere Flüssigkeiten) meidet sie.
- **Polizist:** animiertes B3D-Modell (`models/police.b3d`,
  Minecraft-Skin-Layout): Idle-Animation wenn er steht und sucht, Gehzyklus
  beim Patrouillieren (schneller bei Verfolgung). Polizistinnen tragen
  `police_skin_f.png` (50/50 beim Spawn).
- **Sprint:** `E` gedrückt halten – 1,6× Tempo, aber nur 50 Blöcke Ausdauer am
  Stück (danach 15 s Erholung, Anzeige als Balken im HUD).
- **Festnahme:** Teleport zum Spawn (`spawn_pos`), HP auf 5, Alarm "Getarnt"
  (Key `npc`) im HUD.
  Der Spieler wird für `captured_time` (Standard 180 s) zum **Passanten**:
  die Tarn-KI führt ihn durch die Straßen (Passantentempo 1,2, eigene
  Bewegung gesperrt). **Befreiung:** ein Mitspieler sprüht ein Symbol
  im Umkreis von 3 Nodes neben ihn – dann ist er sofort frei.
- **Cop-Modus (Schlag auf eine Patrouille):** statt einer Festnahme wird der
  Schläger selbst zum Polizisten (`police.b3d`-Optik, HUD-Alarm
  „Cop-Modus" (Icon + Kurzztext unten links, Issue #86), Countdown
  „Dienst M:SS", Dauer `captured_time` + 60 s, Sound
  `wiederstand_staatsgewalt`). **Issue #84:** dasselbe gilt beim Schlag
  auf einen **Spieler**-Polizisten (`register_on_punchplayer` in
  `police.lua`, Opfer-Prüfung über `captured.is_cop`) — Schläger, die
  selbst schon gefangen/Cop sind, sind wie beim NPC-Pendant
  ausgeschlossen. Eine Cop-KI führt den Charakter:
  Patrouille, Verdacht (Alarm „Verdacht", gelb) → Verfolgung
  (Alarm „Verfolgung!", rot, pulsierend) → Verhaftung
  bei Kontakt; entkommt das Opfer, gibt die KI auf und ruft Verstärkung.
  Eigene Bewegung ist gesperrt, die KI dreht den Charakter inkl. Blick,
  Springen bleibt möglich. Ende nur nach Zeit oder Level-Reset
  (keine Symbol-Befreiung).
- Graffiti bleiben über Serverneustarts erhalten (`mod_storage`).

Die Schüttel-Animation (Issue #99) verwendet das echte Wield-Item statt eines
HUD-Overlays. `tools/gen_spray_viewmodel.py` erzeugt acht Frames als vertikalen
Strip `spray_can_shake.png`; die Client-Animation läuft mit 0,05 s pro Frame.
Nur während der Phase überschreibt der ausgewählte Itemstack den Texturnamen
per `wield_image`-Metadatum. Position, Skalierung und Rendering entsprechen
damit dem normalen Held-item; die Drittperson-Animation auf `Arm_Right` bleibt
zusätzlich aktiv. Phasenende und jeder Abbruch – einschließlich Slot-Wechsel,
Drehen und Logout – stellen das vorherige Wield-Bild und den Stack wieder her.
Die tatsächliche Darstellung und Bewegungsflüssigkeit im Client bleibt ein
nativer Playtest.

Während der anschließenden Sprühphase (Issue #101) bleibt die Dose ohne
Schüttel-Animation ruhig in der normalen Held-Darstellung. Vier weiche,
neutralgraue Entities `tag_agitator:spray_cloud` erscheinen zeitversetzt mit
leicht versetzten Positionen an der Zielfläche. Jede lebt 85 % der Sprühdauer.
Alle 0,05 s wachsen sie von 0,10 auf individuell 0,30–0,38 Nodes und blenden
danach wieder aus. Die ersten beiden Wolken werden per `^[brighten` heller,
die letzten beiden per `^[multiply:#808080` dunkler gerechnet. Ihre
Opacity bleibt mit höchstens 115–130/255 unter der früheren Einzelwolke. Die
Rotation entspricht der des Decal für Wand, Boden oder Decke. Symbolende und
jeder Abbruch entfernen alle Wolken sofort und ohne Nachlauf. Bei
`spray_duration = 0` wird keine Entity erzeugt.

## Settings

Alle Lesezugriffe auf geladene Werte laufen über
`TagAgitator.config.get(key, default, opts)`. Fehlt ein Wert, gilt der Default.
Negative Zahlen fallen ebenfalls auf den Default; `0` wird nur bei den unten
ausdrücklich dokumentierten Ausnahmen mit `{ allow_zero = true }` akzeptiert
und sonst durch den Default ersetzt. `{ min = ... }` erzwingt eine zusätzliche
Untergrenze, etwa `1.0` beim Sprint-Faktor. `false` und leere Strings bleiben
gültige Werte. Direkte Zuweisungen bleiben für Level-Overrides, `reload` und
den Debug-Schalter reserviert.

| Setting | Typ | Default | Bedeutung |
|---|---|---|---|
| `tag_agitator.police_sight_range` | int | 15 | Max. Sichtweite in Nodes |
| `tag_agitator.police_sneak_range_factor` | float | 0.4 | Sichtweite gegen geduckte Spieler (Faktor) |
| `tag_agitator.police_fov_deg` | int | 140 | Voller Sichtkegel-Winkel in Grad (10–180) |
| `tag_agitator.police_patrol_speed` | float | 2.0 | Nodes/s beim Patrouillieren; pro Level via `! polizei_tempo` in der Level-Datei ueberschreibbar (Issue #91) |
| `tag_agitator.police_chase_speed` | float | 3.5 | Nodes/s beim Verfolgen |
| `tag_agitator.spray_duration` | float | 3.0 | Sekunden Sprühzeit (Risiko), 0 = keine Sprühzeit |
| `tag_agitator.spray_shake_duration` | float | 3.0 | Sekunden Schütteln vor dem Sprühen, 0 = keine Wartezeit |
| `tag_agitator.spray_shake_sound` | string | "shake_can" | Sound beim Schütteln (Name ohne `.ogg`, leer = aus) |
| `tag_agitator.spray_sound` | string | "spray_hiss" | Sound beim Sprühen (Name ohne `.ogg`, leer = aus) |
| `tag_agitator.spray_cooldown` | float | 1.0 | Abklingzeit zwischen Sprühvorgängen, 0 = keine zusätzliche Wartezeit |
| `tag_agitator.enable_hud` | bool | true | HUD-Anzeige (Alarm-Level, Fortschritt) |
| `tag_agitator.debug` | bool | false | Zeichnet Sichtkegel- und Sprüh-Kontrollpartikel und schaltet die Diagnose-Logs ein |
| `tag_agitator.spawn_pos` | string | "0,10,0" | Teleport-Ziel nach Verhaftung, `"x,y,z"` |
| `tag_agitator.police_suspicion_sound` | string | "was_ist_da,sie_da_stehen_bleiben" | Sounds bei SUSPICIOUS, kommagetrennt – einer wird zufällig gespielt |
| `tag_agitator.police_chase_sound` | string | "halt_stehen_bleiben,wir_kriegen_dich,ich_rufe_meine_kollegen" | Sounds bei CHASE, kommagetrennt |
| `tag_agitator.police_punch_sound` | string | "wiederstand_staatsgewalt" | Sounds wenn ein Spieler eine Patrouille oder einen Spieler-Polizisten schlägt (Issue #84) |
| `tag_agitator.police_painter_sound` | string | "ich_ruf_den_maler" | Sound beim Maler-Ruf |
| `tag_agitator.police_hearing_radius` | int | 12 | Radius, in dem Patrouillen das Dosenschütteln hören (0 = aus) |
| `tag_agitator.police_sound_gain` | float | 1.0 | Lautstärke der Patrouillen-Sounds, 0 = stumm |
| `tag_agitator.police_reinforce_radius` | float | 30 | Radius, in dem Patrouillen auf den Verstärkungsruf aufbrechen (0 = aus) |
| `tag_agitator.police_reinforce_spread` | float | 10 | Verteilung der Suchpunkte um die letzte bekannte Position (0 = alle zum selben Punkt) |
| `tag_agitator.police_call_cooldown` | float | 15 | Wartezeit (s), bevor erneut Verstärkung gerufen werden kann, 0 = keine Wartezeit |
| `tag_agitator.police_call_sound` | string | "ich_rufe_meine_kollegen" | Sound beim Verstärkungsruf (Name ohne `.ogg`, leer = aus) |
| `tag_agitator.patrol_rect_size` | int | 10 | Kantenlänge des Wegpunkte-Rechtecks bei `/tag_agitator spawn` |
| `tag_agitator.sprint_speed` | float | 1.6 | Sprint-Faktor (Taste `E`) |
| `tag_agitator.sprint_stamina` | float | 50 | Sprint-Ausdauer in Blöcken |
| `tag_agitator.sprint_recover_time` | float | 15 | Sekunden Erholung nach leerer Ausdauer |
| `tag_agitator.captured_time` | float | 180 | Sekunden Passanten-Modus nach Verhaftung |
| `tag_agitator.captured_symbol_radius` | float | 3.0 | Radius, in dem ein Befreiungs-Symbol neben dem Gefangenen zählt |
| `tag_agitator.captured_speed` | float | 1.2 | Tempo im Passanten-Modus |
| `tag_agitator.painter_call_radius` | float | 3.0 | Abstand, aus dem die Patrouille den Maler für ein Graffiti ruft |
| `tag_agitator.painter_paint_time` | float | 20.0 | Sekunden, bis der Maler ein Symbol übermalt hat |
| `tag_agitator.painter_speed` | float | 1.6 | Tempo des Malers auf dem Weg zum Symbol |

## Sounds

Patrouillen spielen bei Zustandswechseln einen Spruch; die Varianten mit `_w`
sind die weiblichen Stimmen. Spieler-Cops verwenden seit Issue #120 dieselbe
`play_state_sound`-Maschinerie: Die Sound-Listen und `police_sound_gain` gelten
auch dort, und das Geschlecht kommt aus `agitator.player_gender(player)`.
Luanti unterstützt **nur Ogg Vorbis**
(`sounds/*.ogg`), MP3 wird ignoriert – Fehlt die `.ogg`-Datei, schreibt der
Mod beim Start eine Warnung und überspringt den Sound. Umwandlung:

```
ffmpeg -i sound/name.mp3 -ac 1 -c:a libvorbis -q:a 4 sounds/name.ogg
```

## Commands

| Command | Privileg | Wirkung |
|---|---|---|
| `/tag_agitator spawn <x> <y> <z>` | server | Spawnt Patrouille mit Wegpunkt-Rechteck um `<pos>` |
| `/tag_agitator cleargraffiti` | server | Entfernt alle Graffiti weltweit |
| `/tag_agitator reload` | server | Lädt die Settings neu |
| `/tag_agitator debug` | server | Schaltet den Debug-Partikelmodus um |

(Level-Steuerung gehört zum Spiel: `/agitator` bzw. das Level-Menü, siehe
`mods/agitator_core/`.)

## Fehlersuche

Der Mod schreibt Diagnose-Ausgaben in die Logdatei (`debug.txt`):

- `[tag_agitator] Patrouille gespawnt bei ... (visual=...)` – wurde die Patrouille erzeugt?
  `visual=mesh` heißt, `models/police.b3d` wurde gefunden (sonst `visual=sprite`).
- `[tag_agitator] Patrouille aktiviert bei ... (visual=..., modell=..., texturen=...)` –
  die Entity wurde auf dem Server aktiviert.
- Nur mit aktiviertem Debug-Modus (`/tag_agitator debug`): Zustandsübergänge
  `[tag_agitator] Patrouille <pos>: A -> B`
  (PATROL → SUSPICIOUS → CHASE → RETURN), Passanten-Blockaden
  (`Passant blockiert bei ...`) und Feststecker (`Passant bewegt sich nicht
  bei ...`). Im Normalbetrieb bleiben die Ereignis-Logs (Spawn, Verhaftung,
  Maler) und Warnungen – die Bewegungs-Diagnose ist abgeschaltet.
- Mit aktiviertem Debug-Modus (`/tag_agitator debug`) zusätzlich alle 5 Sekunden:
  `[tag_agitator] Status: state=... pos=... ziel=... distanz=...`.

### Sprüh-Effekt diagnostizieren

1. `/tag_agitator debug` ausführen und danach eine Wand besprühen. Alternativ
   `tag_agitator.debug = true` in der `minetest.conf` setzen und den Mod neu
   laden. Der Debug-Modus verändert den normalen Nebel nicht.
2. Direkt beim Beginn der Sprühphase erscheint die Chat-Meldung
   `Spray-Debug: main=cloud control=<id> pos=<x,y,z> duration=<sekunden>`;
   ohne Wolken-Entities steht dort `main=off`. Außerdem erscheinen für eine
   Sekunde ein gelber Einzelpunkt bei `dir * 1.0` und ein gelber
   Kontroll-Spawner bei `dir * 1.5` mit 20 Partikeln.
3. Meldung und Sichtbarkeit gemeinsam beurteilen:
   - **Keine Chat-Meldung:** Sprühphase nicht erreicht, Debug nicht aktiv oder
     eine ältere Mod-Fassung geladen.
   - **`main=off` bei Duration über 0:** Die Wolken-Entities wurden nicht
     gestartet; Position und Duration im Log prüfen.
   - **Gelber Einzelpunkt nicht sichtbar:** Grundlegendes Partikel-Rendering,
     Client oder Position prüfen.
   - **Einzelpunkt sichtbar, Kontroll-Spawner nicht:** Übertragung oder
     Verarbeitung von ParticleSpawnern auf dem Client prüfen.
   - **Beide gelben Kontrollen sichtbar, graue Wolken nicht:** Textur und
     Properties der Wolken-Entities sowie die native Client-Darstellung prüfen.

Für die weitere Diagnose werden die vollständige `Spray-Debug`-Zeile, die
sichtbaren Kontrollen und die dazugehörigen Zeilen aus `debug.txt` benötigt.

Bleibt der Polizist unsichtbar, obwohl der Server ihn aktiviert hat, im
Client-Log nach `Could not load mesh` oder `Invalid vertex index` suchen –
das Laden von Modellen passiert clientseitig und wird dort geloggt.

## Übersetzungen

Alle Spieler-Texte sind zweisprachig: deutsche Quellstrings (`S("...")`) plus
`locale/tag_agitator.en.tr` (Englisch) und `locale/tag_agitator.de.tr`.
Der i18n-Konsistenzcheck im Behavior-Test vergleicht `S()`-Literale und
`.tr`-Keys in beide Richtungen.

## Tests

```bash
lua tests/detection.lua   # Exit-Code 0 bei Erfolg
```

Das Skript ist eigenständig ausführbar und stubbt die Minetest-Umgebung;
geprüft werden `in_fov` (0°/45°-Rand/89°/90°/180°), `distance`,
`has_line_of_sight` (freie Sicht, Wand, identische Position) und `can_see`.
Die spielübergreifenden Verhaltenstests laufen über `tools/behavior_test.py`
(Repo-Root).

## Architektur

- `init.lua` – Einstiegspunkt, Lade-Reihenfolge, Persistenz-Hooks
- `src/config.lua` – Settings nach `TagAgitator.config`, zentraler Lesezugriff
  über `get` (inkl. `reload`)
- `src/detection.lua` – FOV, Sichtlinie, `can_see`
- `src/police.lua` – Entity `tag_agitator:police`, Zustandsmaschine, Festnahme,
  Verstärkungsruf, Maler-Ruf, geteilte Chase-Buchhaltung
  (`chase_begin`/`chase_end`/`is_chased`, auch für Spieler-Cops)
- `src/graffiti.lua` – Sprühdose, Decal-Entity, Storage mit `counted`-Flag,
  Anti-Spam, Abbruch bei Waffenwechsel/Drehen
- `src/captured.lua` – Passanten-Modus nach Verhaftung (Look, Tempo, HUD-Balken,
  Befreiung durch Symbol) sowie Cop-Modus mit Cop-KI (Issue #16)
- `src/painter_path.lua` – freie Spawn-Suche, optionale Routenprüfung und BFS
- `src/painter.lua` – Entity `tag_agitator:painter`, läuft zum Graffiti und
  übermalt es
- `src/sprint.lua` – Sprint mit Ausdauer (`E`), HUD-Balken
- `src/hud.lua` – Alarm-Anzeige als Icon + Kurzztext unten links (Keys
  sicher/verdacht/verfolgung/cop/npc, Issue #86) und Sprüh-/Absitz-Balken
- `src/commands.lua` – `/tag_agitator`-Subcommands

## Textures & Modell

`symbol_100mm.png` ist ein Platzhalter (die SVG-Vorlage lag nicht vor) und
soll vor dem Einsatz durch die konvertierte Original-Grafik ersetzt werden.

Der Polizist ist ein Humanoid-Mesh (`models/police.obj`, Blickrichtung +Z,
1 px = 0.625 Einheiten – Mesh-Koordinaten laufen in internen Einheiten mit
10 Einheiten = 1 Node, das Modell ist also 2.0 Nodes hoch) mit einer
Skin-Textur im klassischen 64×64-Skin-Layout (`textures/police_skin.png`).
Fehlt das Modell, greift automatisch der Fallback-Sprite
(`police_front.png`).

SVG-Quelldateien für eigene Anpassungen liegen in `textures/`
(`spray_can.svg` 128×128, `police_skin.svg` 64×64) – daraus lässt sich das
jeweilige PNG erzeugen und die Platzhalter ersetzen. Die `_f`-Skin-Varianten
leitet `python3 tools/gen_textures.py` per Pixel-Operation ab.
