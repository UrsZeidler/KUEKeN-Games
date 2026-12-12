# TagAgitator – Technisches Spec & Fallstricke

Dieses Dokument bündelt die technischen Grundlagen und die Fallstricke, die bei der
Entwicklung der Mod `tag_agitator` (Minetest/Luanti 5.17+) aufgetreten sind. Ziel:
Bugs wie „leeres Mesh", „Illegal frame number" oder „attempt to call global (a nil
value)" nicht ein zweites Mal debuggen zu müssen.

## 1. Architektur im Überblick

```
init.lua          – Ladeorder: config -> detection -> hud -> graffiti -> police -> commands
src/config.lua    – Alle Settings (minetest.settings) in TagAgitator.config
src/detection.lua – Sichtkegel: in_fov, distance, has_line_of_sight, can_see
src/graffiti.lua  – Sprühdose (Schüttel-Phase + Sprüh-Phase), Decal-Entities, Persistenz
src/police.lua    – Patrouillen-Entity: PATROL -> SUSPICIOUS -> CHASE -> ARREST -> RETURN
src/hud.lua       – Alarm-Level + Sprüh-Fortschritt (Generations-Zähler gegen Doppelanzeigen)
src/commands.lua  – Chatcommand /tag_agitator (spawn, cleargraffiti, ...)
tools/generate_police_b3d.py – Erzeugt models/police.b3d aus models/police.obj
tests/detection.lua – 12 Unit-Tests für die Detection (lauffähig über Lupa)
```

Globaler Namespace: `TagAgitator` (nicht mehr `Lunati` – siehe Abschnitt 8).

---

## 2. B3D-Pipeline (Polizist-Modell)

Das Modell wird aus `models/police.obj` generiert. Die B3D-Semantik wurde gegen die
Engine-Quellen (B3D-Loader von Luanti 5.17/5.18/master) verifiziert – **nicht** gegen
allgemeine Blitz3D-Dokumentation, die in Details abweicht.

### 2.1 Chunk-Grundlagen

- `BB3D` ist **selbst ein Chunk**: `BB3D | len(4) | version(4) | subchunks`. Die
  Version steht **nicht** im Längenfeld. `len = Dateigröße - 8`. Falscher Header
  führt zu einem leeren, unsichtbaren Mesh (Symptom: „no predefined animations",
  existiert erst ab 5.17 als Warnung).
- `NODE` = Name + pos(3f) + scale(3f) + rot(4f, **wxyz**-Reihenfolge).
- `KEYS`:
  - **Die KEYS-Level-Flags gelten für ALLE Keys im Chunk.** Der Loader liest **kein**
    per-Key-Flag-Int. Pro Key folgt nur `frame(4) + Daten`.
    - Flags: 1 = pos, 2 = scale, 4 = rot (Rotation als w,x,y,z).
    - Unser Fehler: KEYS-Flags=0 + pro Key ein Flag-Int geschrieben → der Loader
      hat die Flag-Bytes als Frame-Nummern interpretiert → frame < 1 →
      **„Irrlicht: Illegal frame number found"** in Dauerschleife + korrupte
      Animationen. Richtig: ein KEYS-Chunk pro Bone, Flags = OR aller Komponenten
      (z. B. body = 5 für Pos+Rot, Gliedmaßen = 4 für nur Rot).
  - Frames in der Datei sind **1-basiert** (1, 9, 13, 17, 25, 37, 49, 61, 73);
    `frame < 1` löst die Illegal-frame-Fehlermeldung aus. Engine-Frame =
    Datei-Frame − 1. `set_animation(range, fps, ...)` arbeitet mit Engine-Frames.
  - Keys **ersetzen** die jeweilige Komponente der Bind-Pose-Transform des Node
    (keine Addition).
- `BONE` = `(u32 vertex_id rel. VerticesStart, f32 weight)`-Paare und **muss nach
  MESH/TRIS im Stream kommen** – die Vertices müssen bereits gelinkt sein.
- `TEXS`-Eintrag = Name + 2 ints + **5 floats** (Xpos, Ypos, Xscale, Yscale, Angle;
  Xscale multipliziert U).
- `BRUS` = n_texs + Name + rgba(5f) + blend + fx + Tex-IDs.
- `ANIM` = flags/frames/fps – wird vom Loader ignoriert (kann weggelassen werden).
- Skinning: `vertex' = GlobalAnimatedMatrix × GlobalInversedMatrix × v_base`.

### 2.2 Generator-Konventionen

- Maßstab **1 px = 0.625 Einheiten, 10 Einheiten = 1 Node (BS = 10)**; Modell blickt
  **+Z** (yaw 0 = +Z). visual_size 0.9 → 1.8 Nodes.
- Obj-Loader von Luanti flippt V (`1 − v`), B3D nicht → der Generator muss
  konvertieren.
- Bone-Zuordnung über v-Index: `BOX_BONES = ['head','body','arm_l','arm_r',
  'leg_l','leg_r'][vi // 8]` (216 Verts, 72 Tris, 6 Bones à 36 Verts).
- Pivots (Einheiten): body (0, 7.5, 0); head rel. body (0, 7.5, 0);
  arm_l/r (∓3.75, 6.25, 0); leg_l/r (±1.25, 7.5, 0).
- Animationen: Idle = Engine-Frames 0–24 (Datei 1–25), Walk = 24–72.
  Speeds: STAND 15, WALK_PATROL 20, WALK_CHASE 32.

### 2.3 Checks nach jeder Modelländerung

1. `python3 tools/generate_police_b3d.py models/police.obj models/police.b3d`
2. Struktur-Validierung (Chunk-Struktur, alle Frames ≥ 1, Knoten/Verts/Tris/
   Bindings zählen).
3. Runtime-Stub (lupa): on_activate → Idle@15, PATROL → walk@20,
   SUSPICIOUS → stand@15.
4. Im Spiel: Client **und** Server neu starten; Log auf
   „Illegal frame number"/„no predefined animations" prüfen.

---

## 3. Rendering: Decal-Rotation (Boden/Decke/Wand)

Graffiti-Decals sind `upright_sprite`-Entities. Fallstricke:

- **upright_sprite rotiert mit dem Objekt** (Pitch/Yaw/Roll) – im Gegensatz zum
  Billboard-`sprite`, dem jede Rotation verweigert wird. Bedingung im Client
  (`GenericCAO::updateNodePos`): Rotation wird nur angewandt, wenn der Node *kein*
  Billboard ist.
- **`set_rotation` nimmt Radiant** (x = pitch, y = yaw, z = roll). Die Engine
  **invertiert alle drei Winkel** vor der Anwendung über `setPitchYawRoll`
  (extrinsische Z-X-Y-Reihenfolge). Wer Vorzeichen „zu Fuß" ableitet, muss genau
  diese Kette nachbilden; wer nur Yaw setzt, bleibt bei der Luanti-Konvention
  `look = (−sin yaw, 0, cos yaw)`.
- Irrlicht `transformVect`: das Bild eines lokalen Basisvektors ist eine **Spalte**
  der abgelegten Matrix, nicht die Zeile. (Klassische Verwechslung beim
  Nachrechnen – hat hier zu falschen Vorzeichen-Diagnosen geführt.)
- Decal-Rotation je Flächennormale (`decal_rotation`):
  - Boden (`dir.y > 0.5`): `{ x = π/2, y = 0, z = 0 }`
  - Decke (`dir.y < −0.5`): `{ x = −π/2, y = 0, z = 0 }`
  - Wand: `{ x = 0, y = atan2(−dir.x, dir.z), z = 0 }`
- upright_sprite rendert **ohne Backface-Culling** mit identischer Textur auf
  Vorder- und Rückseite → die „Normale" ist für die Sichtbarkeit egal; nur die
  Ebenenausrichtung zählt. Boden-Symbol: Textur-Oberkante zeigt nach +Z (lesbar,
  wenn man von Süden an es herantritt) – abhängig von der Blickrichtung des
  Sprühers wäre eine Verbesserung, wurde aber bewusst zurückgestellt.
- Platzierung: `pos + dir * 0.51` (halber Node + Epsilon gegen Z-Fighting).

---

## 4. Sounds

- Luanti lädt **nur Ogg Vorbis** aus `sounds/`. MP3s werden stillschweigend
  ignoriert – im Zweifel konvertieren: mono, `q`-VBR ~4 (`ffmpeg -i in.mp3
  -ac 1 -q:a 4 out.ogg`). Alte MP3-Quellen liegen bewusst noch im Ordner; sie
  sind im Spiel wirkungslos.
- Positionale Sounds: `minetest.sound_play(name, { pos = ..., gain = ...,
  max_hear_distance = 25 }, false)`; beim Schütteln der Dose wird stattdessen
  `object = user` genutzt.
- **Sound-Listen statt Einzelsounds**: Settings sind kommagetrennt
  (`was-ist-da,sie_da_stehen_bleiben`); `play_state_sound` wählt zufällig einen
  verlässlichen Kandidaten (nur Einträge, deren `.ogg` per `io.open` geprüft
  wurde), damit nicht immer derselbe Satz abgespielt wird. Fehlende Dateien
  erzeugen eine Start-Warnung, sind aber kein Fehler.
- Zuordnung (Stand aktuell):
  - SUSPICIOUS: `was-ist-da`, `sie_da_stehen_bleiben`
  - CHASE: `halt-stehenbleiben`, `wir_kriegen_dich`, `ich_rufe_meine_kollegen`
  - Punch durch Spieler: `wiederstand_staatsgewalt` (Dateiname mit „ie" – nicht
    „widerstand" umbenennen, das Setting hat denselben Namen)
  - Sprühdose: `shake_can` (~10 s lang, Schütteln) und `spray_hiss`
    (~3,4 s synthetisiertes Sprüh-Zischen, Phase 2), Settings
    `spray_shake_sound`/`spray_sound` (`spray_shake_duration` steuert die
    Schütteldauer, Default 10,0 s = Soundlänge).
- **Hand-Wackeln beim Schütteln**: Server-seitige relative
  Bone-Overrides (`set_bone_override("Arm_Right", { rotation = { vec = ...,
  absolute = false } })`, per `minetest.after`-Kette alle 0,1 s neu gesetzt,
  Ende: `set_bone_override(bone, nil)`). Fallstricke:
  - **Nicht** `Arm_Right_Pitch_Control` verwenden – diesen Bone setzt
    mcl_player in jedem Globalstep selbst (Bogen/Punch/Item-Haltung) und würde
    das Override sofort überschreiben. Der übergeordnete `Arm_Right` bleibt
    frei; `absolute = false` legt unser Wackeln komponierend über die Pose.
  - Bone-Overrides greifen laut Engine-Quelle (content_cao.cpp,
    onAnimateCallback) auch am lokalen Spieler – die erste-Person-Hand ist der
    Arm des Spielermodells.
  - Lifecycle: Wackeln hängt am Spray-Job; `cancel_spray`, Phasenwechsel und
    Ausloggen beenden die after-Kette und löschen den Override (sonst wackelt
    der Arm ewig weiter).
  - **Hörendes Verhalten**: `TagAgitator.police.hear_sound(pos)` (aufgerufen beim
    Dosenschütteln) lässt Patrouillen im `police_hearing_radius` (Default 12, 0 =
    aus) sich zur Quelle drehen. Falle: Ein instant `set_yaw` reicht **nicht** –
    `on_step` dreht bei PATROL/RETURN jeden Tick zurück zum Wegpunkt. Stattdessen
    setzt `hear_sound` nur `look_target`/`look_timer`; `on_step` gibt der
    Blickrichtung für `HEAR_TURN_TIME` (3 s) Vorrang. CHASE/ARREST werden nicht
    abgelenkt (die folgen bereits einem Spieler).

---

## 5. Lua-Scope-Falle (Fix 1)

`set_animation`, `has_model` und die Anim-Konstanten waren ursprünglich **nach**
den State-Funktionen definiert → beim ersten Aufruf
`attempt to call global 'set_animation' (a nil value)`.

- In Lua gibt es kein Hoisting: Ein `local function` existiert erst ab der Zeile
  ihrer Definition.
- Regel: Helper, Konstanten und Entity-Callbacks, die State-Funktionen nutzen,
  **vor** diese definieren; die Datei-Struktur in police.lua (Definitionen oben,
  `register_entity` unten) beibehalten.
- Syntax-Checks fangen das nicht – nur ein Runtime-Stub (on_activate/on_step
  aufrufen) findet es.

---

## 6. Sprühdose: Phasen-Logik

- Zwei Phasen über `minetest.after`: Schütteln (Sound, Sprühen nicht bereit) →
  Sprühen (Risikofenster, danach erscheint das Decal).
- Ein gemeinsames `job`-Objekt mit `finished`-Flag; **jeder** Timer-Callback
  prüft `job.finished`, bevor er weiterläuft (Abbruch durch Schaden oder
  Ausloggen während einer Phase darf die Folgephase nicht mehr starten).
- `hud.show_progress` arbeitet mit einem Generations-Zähler: Ein zweiter Aufruf
  (Beginn der Sprüh-Phase) invalidiert die Rest-Schritte des ersten Laufs. Bei
  Erweiterungen daran denken – doppelte HUD-Elemente entstehen genau dann, wenn
  man den Zähler umgeht. Der zweite Aufruf entfernt zusätzlich die Elemente des
  ersten Laufs (sonst bleibt der alte Balken eingefroren auf dem Schirm).
- **HUD-Fallstrick Fortschrittsbalken**: Bei HUD-Elementen vom Typ `image`
  skaliert `scale` die **Texturgröße** (`{x=1,y=1}` = Original in Pixeln, negativ
  = Prozent der Bildschirmkante) – ein Balken lässt sich damit nicht füllen
  (alter Code: 8-px-Textur mit `scale {x = fraction, y = 0.02}` → max. 8 px
  breit, 0,16 px hoch → unsichtbar). Bewährtes Muster (wie Mineclonias
  XP-Leiste, `mcl_experience`): `image`-Paar mit fester Größe, Füllstand über
  `hud_change(id, "scale", {x = breite * fraction, y = hoehe})`; `alignment.x =
  1` verankert die linke Kante an `position + offset`, der Balken wächst also
  nach rechts. Label mit Prozentanzeige als `text`-Element darüber; Farbe pro
  Phase über `[colorize` auf der Balken-Textur. Ein `statbar`-Ansatz
  (Segmentleiste, number zählt Halb-Texturen) zeigte in der Praxis nicht
  zuverlässig etwas an – bei Problemen zuerst das Bild-Muster verwenden.
- Cooldown wird beim **Start** gesetzt: `now + ceil(shake + spray + cooldown)`.
- Schaden-Abbruch hängt an `register_on_player_hpchange(..., false)`; die Speed-
  Sperre (`set_physics_override { speed = 0 }`) wird in jedem Abbruchweg
  (cancel_spray, Timer-Ende, Logout) zurückgesetzt.

---

## 7. Bewegungslogik der Patrouille (Weg-Prüfung)

`move_towards` prüft vor jedem Bewegungsschritt den Weg (`check_path`):

- `"free"`: normal laufen.
- `"jump"`: 1 Node hohes Hindernis mit freiem Kopf → springen (proaktiv, mit
  `JUMP_COOLDOWN` 0,3 s und Boden-Prüfung über `vel.y`, damit keine Hüpfer-Ketten
  entstehen). Auch bei Sprung wird geprüft, dass über dem Hindernis keine
  Flüssigkeit steht.
- `"blocked"`: Wand, Überhang oder Flüssigkeit → **immer nach rechts**
  ausweichen (Rechte-Hand-Regel): bis zu drei 90-Grad-Drehungen pro Tick, erste
  freie Richtung wird genommen, sonst stehenbleiben.

Fallstricke:

- **Rechts-Drehung der Blickrichtung**: In Luanti ist `look = (−sin yaw, 0,
  cos yaw)`. Eine Drehung nach rechts (aus Sicht der Laufrichtung) ist
  `yaw − 90°`, als Vektorform `(x, z) → (z, −x)`. Vorzeichen hier sind leicht
  verdreht – mit den zwei Beispielen +Z→+X und +X→−Z gegenprüfen.
- **`on_step` und `move_towards` haben beide `face_towards` aufgerufen** (Wegpunkt
  vs. Laufrichtung) – beim Ausweichen kämpfen die gegeneinander und das Yaw
  zappelt. Lösung: nur `move_towards` richtet die Laufrichtung; `on_step` kümmert
  sich nur noch um den Hör-Blick (look_target/look_timer, Vorrang über den Guard
  in `face_towards`).
- Wasser-Erkennung über `def.liquidtype ~= "none"` (deckt auch Lava ab), nicht
  über `groups.water` – Mod-Flüssigkeiten haben nicht immer die Water-Group.
  Geprüft wird die Node auf Fußhöhe **und** eine Stufe darunter (sonst läuft die
  Patrouille von der Kante direkt ins Wasser).



## 8. Naming & Umbenennungen

- Luanti-Modnamen erlauben nur `[a-z0-9_]` – deshalb `lunati` → `tag_agitator`
  (Titel in mod.conf darf „Tag-Agitator" sein).
- Bei einer Umbenennung überall anfassen: Ordner, Node/Item-Präfixe
  (`tag_agitator:`), Global (`TagAgitator`), Settings (`tag_agitator.*`),
  Chatcommand (`/tag_agitator`), Textdomain, Weltspezifische
  Einstellungen + Inventar-Gegenstände in bestehenden Welten müssen manuell
  migriert werden.
- Dateinamen der Sounds werden 1:1 als Settings-Wert genutzt – Tippfehler in
  Dateinamen (z. B. `wiederstand_…` statt `widerstand_…`) nur zusammen mit dem
  Setting ändern.

---

## 9. Persistenz & Kern-API-Fallstricke

- Persistenz über `minetest.serialize`/`deserialize` (Mod-Storage), **nicht** JSON:
  Tabellen mit String-Keys und Zahlen überleben nur so einen Neustart.
  Deserialize immer in `pcall` fassen (korrupte Daten → leer starten, Warnung).
- `remove_nearby` nutzt den **Tatort** als Bezugspunkt (Radius 30) – nicht den
  Polizisten-Standort.
- Entity-Positionen beim Respawn (`respawn_all`) neu aus dem Storage ableiten;
  Decal-Entities sind `static_save = false` und überleben Neustarts nur über
  den eigenen Storage.
- `pointed_thing.under/above` → Flächennormale via `vector.direction(under,
  above)`; Länge < 0.01 (exakt gleiche Position) abfangen.

---

## 10. Werkzeuge & Teststrategie (Sandbox)

- Kein `lua`-Binary in der Sandbox → Lua-Syntax **und** Runtime-Checks über
  **lupa** (Python-Bindings). Achtung beim Stub-Bau:
  - `TagAgitator` als **Lua-Tabelle** anlegen (`lua.execute('TagAgitator =
    {config = {}}')`) – ein Python-dict produziert kryptische Attribut-Fehler.
  - Stubs für `minetest.register_entity/craftitem` überschreiben sich gegenseitig
    wenn sie in dieselbe globale Variable schreiben (`police_def`) – das ist ein
    Stub-Artefakt, kein Mod-Bug.
  - Lupa `unpack_returned_tuples=True` und Tabellen-Zugriffe (`t[1][1]`) am
    besten **in Lua** auswerten, nicht von Python aus.
- Engine-Verhalten verifiziert man **gegen die Quellen**, nicht gegen Threads:
  `gh api repos/luanti-org/luanti/contents/<pfad>?ref=<ref> --jq '.content' |
  base64 -d`. Interessant: `src/client/content_cao.cpp` (Rendering/Rotation),
  `src/client/mesh_generator.cpp`/B3D-Loader (Chunk-Semantik),
  `src/script/lua_api/l_object.cpp` (Konventionen von set_rotation/set_yaw),
  `src/util/numeric.cpp` (setPitchYawRollRad).
- Die „no predefined animations"-Warnung existiert erst ab **5.17** – ältere
  Threads dazu fehlen; daher immer mit der Ziel-Engine-Version testen.
- Rotations-/Matrixfragen zuerst numerisch nachrechnen (kleines Python-Skript,
  das die Engine-Formel nachbildet), dann im Spiel verifizieren.

---

## 11. Checkliste für künftige Änderungen

1. **Vor dem Push:** `git fetch origin <branch>`; falls der User eigene Commits
   gepusht hat, rebase (kein Force-Push); lokale Commits nur behalten, wenn ihr
   Inhalt nicht schon im Remote-History steckt (Squash-Fall: Inhalt vergleichen,
   ggf. `git reset --hard FETCH_HEAD`).
2. B3D geändert? → Generator + Validator + Runtime-Stub + Neustart-Test (2.3).
3. Neues Setting? → `config.lua` **und** `settingtypes.txt` **und** README-Tabelle.
4. Neuer Sound? → `.ogg` in `sounds/`, Eintrag im passenden Sound-Setting,
   Namens-Schreibweise doppelt prüfen.
5. Neue Entity-Eigenschaft? → an `static_save`, Persistenz-Storage und
   `respawn_all` denken.
6. Tests: detection.lua (lupa) grün; für neue Logik einen Minimal-Stub-Test
   ergänzen statt „sieht ok aus".

---

## 12. Agitator-Spiel (eigenständiges Game)

Das Verzeichnis `agitator/` ist ein eigenständiges Luanti-**Game** (kein Mod),
angelehnt an das Amenaza-Game-Jam-Beispiel. Es baut auf dieser Mod auf; der Mod
liegt als Kopie in `agitator/mods/tag_agitator/`.

### 12.1 Aufbau und Verantwortlichkeiten

```
game.conf                     – name = Agitator, min_minetest_version 5.8
minetest.conf                 – mg_name = singlenode, enable_damage = true
mods/agitator_nodes/          – Stadt-Nodes (Gruppe unbreakable für Perimeter)
mods/agitator_mapgen/         – build_level() via VoxelManip, LEVELS-Tabelle
mods/agitator_npcs/           – Passant-Entity (sad -> happy nahe Graffiti)
mods/agitator_core/           – Level-Zustandsmaschine, Timer, HUD, /agitator
mods/tag_agitator/            – Kopie dieses Mods (bitte synchron halten!)
```

Mod-Load-Reihenfolge über `depends` in den mod.conf-Dateien:
`tag_agitator -> agitator_nodes -> agitator_mapgen -> agitator_npcs -> agitator_core`.

### 12.2 Fallstricke

- **`emerge_area` ruft den Callback EINMAL PRO MAP-BLOCK auf:** Der Callback
  von `minetest.emerge_area(min, max, cb)` hat die Signatur
  `cb(blockpos, action, calls_remaining)` und wird für **jeden** 16×16×16-
  Map-Block der Area aufgerufen, nicht einmal für die ganze Area. Der
  Levelbau (VoxelManip + Spawnen) lief dadurch pro Block ein weiteres Mal:
  Dutzende Level, 84 Cops statt 2, 210 Passanten statt 5, Log-Spam. Fix:
  im Callback nur bei `calls_remaining == 0` (letzter Aufruf) bauen und
  spawnen; die behavior_test-Stubs rufen den Callback jetzt pro Block
  auf, damit die bestehenden Anzahl-Checks diesen Fehler abdecken.
- **singlenode + VoxelManip:** Das Game nutzt `mg_name = singlenode`. Level
  werden erst bei `/agitator start` gebaut: `minetest.emerge_area(min, max,
  cb)` und **in** `cb` erst `get_voxel_manip` holen. Die echten Grenzen liefert
  `vm:get_emerged_area()` – nie die angefragten Koordinaten für den
  Daten-Index benutzen (die Engine kann erweitern, Index-Verrechnung mit den
  falschen Grenzen = korrupte Karte).
- **VoxelArea-Index:** Daten-Layout ist x schnellstens, dann y, dann z, und
  **1-basiert** (wie `VoxelArea:index`): `idx = (z-emin.z)*H*W + (y-emin.y)*W
  + (x-emin.x) + 1`. Ohne das `+1` landet jeder Node 1 Node nach links – die
  Karte war im Spiel gegenueber Spawn, `street_points` und Levelgrenzen um
  1 Node in x verschoben (im Stub nicht aufgefallen, weil Stub-`node_at`
  dieselbe Formel benutzte). Vertauscht man y/z, stehen die Blöcke versetzt.
- **Graffiti-Zählung per Wrapper:** `agitator_core` wrappt
  `TagAgitator.graffiti.place_graffiti` (Aufruf über die Tabelle, deshalb
  greift der Wrapper auch für den Dosen-Use in `src/graffiti.lua`). Ein
  direkter lokaler Referenz-Aufruf (`local place = TagAgitator.graffiti.
  place_graffiti` in anderem Code) würde den Wrapper umgehen – wie in Abschnitt
  5, nur als API-Variante.
- **Mod-Kopie:** `agitator/mods/tag_agitator/` ist eine Kopie. Änderungen am
  Mod immer in beide Kopien (`tag_agitator/` und `agitator/mods/tag_agitator/`)
  übernehmen; die detection-Tests existieren in beiden Kopien.
- **Prozedurale Level müssen deterministisch sein:** eigener LCG
  (`rng_for(level, a, b)`) statt `math.random` für die Mapgen-Entscheidungen;
  `math.randomseed` wird nur fürs Spawnen von Entities benutzt.
- **Entity-Aufräumen beim Levelwechsel:** Entities mit `static_save = false`
  (Passanten) und die Polizei werden über
  `get_objects_inside_radius(Levelmitte, LEVEL_SIZE)` gesucht und entfernt –
  Radius groß genug wählen, sonst überleben Rand-Entities den Reset.
- **Sneak-Verstecken:** `detection.can_see` nimmt seit dieser Änderung einen
  optionalen vierten Parameter `target_player`; bei `sneak` wird die
  Sichtweite mit `tag_agitator.police_sneak_range_factor` (Default 0.4)
  multipliziert. Rückwärtskompatibel – alte Aufrufe mit 3 Argumenten bleiben
  gültig.
- **Game-Struktur:** Ein Luanti-Game braucht zwingend `game.conf` (mit `name`)
  und seine Mods unter `mods/`; `minetest.conf` des Games setzt die Welt-
  Defaults. Textur-Pfade in Entities sind mod-relativ ohne Mod-Präfix
  (`person_sad.png` im npcs-Mod), Node-Texturen ebenfalls.
- **Charaktere rendern (Passanten):** Fuer die Passanten wird dieselbe
  verifizierte Modell-Pipeline wie beim Polizisten benutzt:
  `agitator_npcs/models/person.b3d` ist eine Kopie von `police.b3d`, nur die
  Skin-Textur unterscheidet sich (zivile Farben, `tools/gen_textures.py`).
  Animationframes dieses Modells: Idle/Stand 0–24, Walk 24–72. `set_animation`
  nur bei Animationswechsel aufrufen (jeden Step = Flackern/Performance).
- **UV-Fallstrick person.b3d:** Das Modell sampelt per UV nur die **obere
  Bildhaelfte** der Textur (OBJ-v in [0.5, 1] → B3D-v in [0, 0.5]). Skins
  muessen daher 64×64 sein mit dem klassischen 64×32-MC-Layout in den Zeilen
  0..31, unten transparent – eine echte 64×32-Textur wuerde nur den
  Kopf-Bereich zeigen. Vor Verwendung fremder Skins den UV-Bereich des
  Modells pruefen (vt-Werte im OBJ auswerten).
- **Fremde B3D-Modelle:** Das `character.b3d` aus dem Amenaza-Beispiel wurde
  im Client nicht gerendert (unsichtbare Entities, keine Fehlermeldung).
  Lieber die eigene Generator-Pipeline nutzen; bei Fremdmodellen zuerst
  Chunk-Struktur (BB3D-Header, KEYS-Layout, Bones) und UV-Bereich mit einem
  Parser-Skript pruefen, bevor man sie einbaut.

### 12.3 Tests

- `agitator/tools/behavior_test.py` (Lupa-Stub, siehe Abschnitt 10): lädt alle 5 Mods,
  startet Level 1, prüft Levelbau (vm_written, Perimeter-Mauer, Spawnpunkt auf
  Platte), Cop-/Passanten-Spawns, Graffiti-Zählung in/außerhalb des Levels,
  Passanten-happy-Wechsel, Timer (Abbau, Sieg mit Auto-Next auf Level 2,
  Niederlage) und die Sneak-Sichtweite.
- detection-Tests: 12/12 in beiden Mod-Kopien (`cd <mod>/tests && lua/Lupa`).
