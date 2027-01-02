# Agitator – Technisches Spec & Fallstricke

Dieses Dokument bündelt die technischen Grundlagen und die Fallstricke, die bei der
Entwicklung der Mod `agitator_tag` und des Spiels `agitator` (Minetest/Luanti 5.17+)
aufgetreten sind. Ziel: Bugs wie „leeres Mesh", „Illegal frame number",
„attempt to call global (a nil value)" oder „Could not load image" nicht ein
zweites Mal debuggen zu müssen.

## 1. Architektur im Überblick

```
init.lua          – Ladeorder: config -> detection -> police_move ->
                    police_perception -> police -> graffiti -> painter_path ->
                    painter -> hud -> sprint -> captured -> commands
src/config.lua    – Settings in TagAgitator.config plus zentralem get() mit Default-/0-Regel (#119)
src/detection.lua – Sichtkegel: in_fov, distance, has_line_of_sight, can_see
src/police_move.lua – Bewegung/Pfadpruefung der Patrouille (aus police.lua ausgelagert, PR #69)
src/police_perception.lua – Sicht/Gehoer der Patrouille (aus police.lua ausgelagert, PR #70)
src/police.lua    – Patrouillen-Entity: Zustandsmaschine PATROL -> SUSPICIOUS -> CHASE -> RETURN
src/graffiti.lua  – Sprühdose (Schüttel-Phase + Sprüh-Phase), Decal-Entities, Persistenz
src/painter_path.lua – Maler-Wegfindung: free_spot, find_path (BFS), find_spawn_pos (PR #72)
src/painter.lua   – Maler-Entity: Anfahrt, Übertünchen und Rückweg
src/hud.lua       – Alarm-, Sprüh-, Sprint- und Captured-HUD
src/sprint.lua    – Sprint-Geschwindigkeit, Ausdauer und Erholung
src/cop_ai.lua    – Spieler-Cop-KI (#16) + Bewegungs-Helper, aus captured.lua ausgelagert
src/captured.lua  – Passanten-Tarnung, Cop-Modus (#16), Wandern und Freilassung
src/commands.lua  – Chatcommand /agitator_tag (spawn, cleargraffiti, ...)
mods/agitator_tag/tools/generate_police_b3d.py – Erzeugt models/police.b3d aus models/police.obj
mods/agitator_npcs/wander.lua – Passanten-Bewegung/Wandern (aus agitator_npcs/init.lua ausgelagert)
tools/behavior_test.py – Lupa-Verhaltenstests (Mechaniken + Asset-/Meta-Checks; Stand siehe WISSEN.md)
tools/coverage.py – Coverage-Messung (Funktionen + Zeilen je Moduldatei)
tools/test_*.py   – Unittests (Generatoren, PNG-Decoder, Coverage-Metrik; Stand siehe WISSEN.md)
```

Globaler Namespace: `TagAgitator` (nicht mehr `Lunati` – siehe Abschnitt 8).

Config-Lesezugriffe laufen seit Issue #119 zentral über
`TagAgitator.config.get(key, default, opts)`: `nil` und negative Zahlen
verwenden den Default. `0` gilt nur mit ausdrücklichem
`{ allow_zero = true }`; sonst wird ebenfalls der Default verwendet.
`{ min = ... }` ergänzt eine Untergrenze. `false` und leere Strings bleiben
gültig. Die acht Settings mit erlaubtem `0` und ihrer jeweiligen Bedeutung
sind in `mods/agitator_tag/settingtypes.txt` und im Mod-README dokumentiert.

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

1. Aus dem Repo-Root:
   `python3 mods/agitator_tag/tools/generate_police_b3d.py mods/agitator_tag/models/police.obj mods/agitator_tag/models/police.b3d`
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
  -ac 1 -q:a 4 out.ogg`).
- Positionale Sounds: `minetest.sound_play(name, { pos = ..., gain = ...,
  max_hear_distance = 25 }, false)`; beim Schütteln der Dose wird stattdessen
  `object = user` genutzt.
- **Sound-Listen statt Einzelsounds**: Settings sind kommagetrennt
  (`was_ist_da,sie_da_stehen_bleiben`); `play_state_sound` wählt zufällig einen
  verlässlichen Kandidaten (nur Einträge, deren `.ogg` per `io.open` geprüft
  wurde), damit nicht immer derselbe Satz abgespielt wird. Fehlende Dateien
  erzeugen eine Start-Warnung, sind aber kein Fehler.
- Zuordnung (Stand aktuell):
  - SUSPICIOUS: `was_ist_da`, `sie_da_stehen_bleiben`
  - CHASE: `halt_stehen_bleiben`, `wir_kriegen_dich`, `ich_rufe_meine_kollegen`
  - Punch durch Spieler: `wiederstand_staatsgewalt` (Dateiname mit „ie" – nicht
    „widerstand" umbenennen, das Setting hat denselben Namen)
  - Sprühdose: `shake_can` (~3 s lang, gekürzte Fassung, Schütteln) und `spray_hiss`
    (~3,4 s synthetisiertes Sprüh-Zischen, Phase 2), Settings
    `spray_shake_sound`/`spray_sound` (`spray_shake_duration` steuert die
    Schütteldauer, Default 3,0 s = Soundlänge der gekürzten Fassung).
- **Weibliche Polizisten-Stimmen**: Fuer jede Polizei-Stimme existiert eine
  weibliche Variante `<name>_w.ogg` (`was_ist_da_w`, `sie_da_stehen_bleiben_w`,
  `halt_stehen_bleiben_w`, `wir_kriegen_dich_w`, `ich_rufe_meine_kollegen_w`,
  `wiederstand_staatsgewalt_w`, `ich_ruf_den_maler_w`). Namensschema:
  Bindestriche im Basenamen werden zu Unterstrichen, angehaengtes `_w`; der
  maennliche CHASE-Sound heisst deshalb `halt_stehen_bleiben.ogg` (alter Name
  `halt-stehenbleiben.ogg` wurde vereinheitlicht). `register_sound_list`
  prueft den Namen per `io.open` und fuellt
  `sound_available_female[key]`; `play_state_sound(..., female)` nutzt bei
  weiblichen Entities (`luaentity.female`, Spawn 50/50) diese Liste, sonst die
  normale. Fehlt eine weibliche Variante, faellt der Sound auf die normale
  Stimme zurueck. `alarm_at` spielt die weibliche Variante, wenn eine der
  gerufenen Patrouillen weiblich ist. Bei **Spieler**-Polizisten (Cop-
  Modus) kommt das Geschlecht nicht aus `luaentity.female`, sondern aus
  `agitator.player_gender(player)` (Meta `agitator_gender`). `cop_ai.lua`
  nutzt seit Issue #120 fuer Verdacht, Verfolgung, Verhaftung und
  Verstaerkung denselben exportierten `play_state_sound` wie NPC-Cops;
  Sound-Listen, Gain und `_w`-Varianten gelten damit ueberall gleich. Beim
  Widerstands-Sound nach einem Schlag auf einen Spieler-Cop wird weiterhin
  das Geschlecht des Opfers ueber `agitator.player_gender(victim)` gelesen
  (Issue #84, Review PR #96 P3). Der Fallback auf die Basis-Stimme bei
  fehlender `_w`-Variante gilt in beiden Faellen.
- **Sieg-Jingle**: `agitator.win_level()` spielt einen zufaelligen Theme-Song
  (`win_theme`, `win_theme_1`, `win_theme_2`, Kopien der `menu/theme*.ogg` in
  `mods/agitator_core/sounds/` – Luanti laedt Mod-Sounds nur aus `sounds/`,
  die Menu-Musik im Hauptmenue bleibt unberuehrt). Kandidaten werden per
  `io.open` geprueft, `gain = 0.7`, ohne Position (global hoerbar).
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
    Blickrichtung für `HEAR_TURN_TIME` (3 s) Vorrang. CHASE wird nicht
    abgelenkt (er folgt bereits einem Spieler).
- **Animiertes Wield-Item statt HUD (Issue #99):** Nach User-Feedback wurde das
  erste HUD-Overlay verworfen. Die Dose wird jetzt über denselben
  `WieldMeshSceneNode` wie das normale Held-item gerendert; Position,
  Skalierung und Engine-Bewegung bleiben daher erhalten. Das Craftitem besitzt
  eine `wield_image` mit `vertical_frames`, `aspect_w = 128`,
  `aspect_h = 128` und `length = 0.4`. `tools/gen_spray_viewmodel.py` erzeugt
  aus `spray_can.png` den 128×1024-Strip
  `spray_can_shake.png` mit acht Frames zu je 0,05 s.
- Nur während der Schüttelphase überschreibt der ausgewählte Itemstack per
  `ItemStack:get_meta()` den Namen auf `wield_image = "spray_can_shake.png"`.
  Die Engine übernimmt bei diesem Metadaten-Override nur den Bildnamen und
  behält die Animationsdefinition des Craftitems (`inventory.cpp`,
  `ItemStack::getWieldImage`; `itemdef.h`, `ItemImageDef::operator=`). Die
  Frames laufen deshalb client-seitig, ohne wiederholte Metadaten- oder
  Inventory-Updates und ohne daraus ausgelöste Item-Wechselanimationen. Start
  und Stopp schreiben den Stack über `get_wield_list()`/`get_wield_index()`
  jeweils genau einmal; andere Stacks und Spieler bleiben unverändert.
- `viewmodel_stop` restauriert Bild und Stack bei Phasenwechsel, Loslassen,
  Schaden, Slot-Wechsel, Drehen, Verhaftung, Level-Wechsel und Logout.
  `cancel_spray_name` nimmt dafür optional das Spielerobjekt entgegen. Sieben
  Behavior-Checks decken Start/Doppelstart, fehlende HUD-/Frame-Updates,
  Phasenwechsel, Abbruch, Slot-Wechsel, Drehen und Logout ab. Zwei
  Generator-Tests prüfen byteidentische Reproduktion des Strips, Transparenz,
  Symmetrie und unbeschnittene Frames. Das ist ein gestubbter Test, kein
  Nachweis der nativen Client-Darstellung oder Bewegungsflüssigkeit.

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
- **Ruhige Dose und Sprüh-Nebel (Issue #101):** Der Phasenwechsel ruft
  weiterhin `wobble_stop` auf und restauriert dadurch die statische
  Basis-`wield_image` aus #99; nur die Schüttelphase animiert. `spray_effect_start`
  plant für `duration > 0` vier Entities `agitator_tag:spray_cloud` um
  `node_pos + face_dir * DECAL_OFFSET`. Deterministische Offsets in den
  Tangentialachsen und der gemeinsame `decal_rotation`-Helper verhindern eine
  einzelne zentrierte Scheibe und orientieren Wand, Boden und Decke wie das Decal.
- Die Wolken starten bei 0, 18, 36 und 54 % der Sprühdauer und leben jeweils
  85 % davon. Alle 0,05 s wächst `visual_size` während der ersten 65 % jeder
  Lebensdauer von 0,10 auf individuell 0,30–0,38 Nodes. Die Opacity blendet in
  den ersten 18 % ein und in den letzten 42 % aus; ihr Maximum liegt bei
  115–130/255. Die erste Hälfte der Wolken wird per `^[brighten` heller,
  die zweite per `^[multiply:#808080` dunkler gerechnet. Dadurch überlappen
  mehrere kleine, unterschiedlich helle Wolken statt einer Einzelwolke.
- Die Entities sind nicht physisch, haben leere Collisionboxen und
  `static_save = false`. `visual = "upright_sprite"`, `use_texture_alpha = true`,
  `glow = 2` und `shaded = false` halten die Darstellung weich und sichtbar.
  `tools/gen_spray_mist.py` erzeugt die symmetrische 32×32-Textur mit
  wurzelbasiertem Alpha-Falloff; die Entities setzen ihre
  `spray_mist.png^[opacity:<wert>]`-Textur bei jedem Update. `spray_effect_stop`
  entfernt alle Wolken beim Symbolende und in `cancel_spray_name` sofort. Bei
  Sprühdauer 0 entstehen weder Entities noch Effekt-Timer.
- **Native Partikel-Diagnose:** Mit `agitator_tag.debug` erzeugt
  `spray_effect_debug` ausschließlich für die Diagnose einen eine Sekunde
  lebenden gelben Einzelpunkt bei `dir * 1.0` über `add_particle` und einen
  gelben Kontroll-Spawner bei `dir * 1.5` mit 20 Partikeln. Eine Chat- und
  Log-Zeile enthält `main=cloud` oder `main=off`, die Kontroll-ID, das Zentrum
  und die Duration. `spray_effect_stop` entfernt alle Wolken-Entities und
  Kontroll-Spawner; ohne Debug-Setting läuft keiner der Kontrollpfade.
- **Halten zum Sprühen:** `on_use` (linke Maustaste) bzw. `on_place` (rechte)
  merken sich die Start-Taste am `job.button`; ein Globalstep bricht den
  Vorgang ab, sobald die Taste losgelassen wird – ohne Symbol. Der
  Cooldown wird beim Abbruch freigegeben (nur der erfolgreiche Sprühvorgang
  sperrt die Dose). Wiederholt feuernnde `on_use`/`on_place` bei gehaltener
  Taste überschreiben einen laufenden Job nicht.
- Ein gemeinsames `job`-Objekt mit `finished`-Flag; **jeder** Timer-Callback
  prüft `job.finished`, bevor er weiterläuft (Abbruch durch Schaden, Ausloggen,
  Verhaftung oder Levelstart, -neustart bzw. -ende während einer Phase darf die
  Folgephase nicht mehr starten).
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
- Cooldown wird beim **Start** gesetzt: `now = minetest.get_us_time() / 1000000`
  und `now + shake_duration + duration + cooldown`, ohne Runden.
- Schaden-Abbruch hängt an `register_on_player_hpchange(..., false)`; die Speed-
  Sperre (`set_physics_override { speed = 0 }`) wird bei `cancel_spray` und
  Timer-Ende auf `job.old_speed` zurückgesetzt. Ist der Spieler inzwischen
  gefangen, unterbleibt das Restore bewusst, damit dessen `speed = 0`
  erhalten bleibt. Der Logout bricht den Job anhand des Spielernamens ab;
  ein Restore setzt ein vorhandenes Spielerobjekt voraus. Der Leave-Handler
  löscht den Cooldown-Eintrag zusätzlich auch dann, wenn kein Job läuft.

---

## 7. Bewegungslogik der Patrouille (Weg-Prüfung)

`move_towards` prüft vor jedem Bewegungsschritt den Weg (`check_path`):

- `"free"`: normal laufen. Auch eine 1 Node hohe Stufe mit freiem Kopf gilt
  als frei; die Patrouille steigt über `stepheight = 1.1` hinauf und springt
  nicht.
- `"blocked"`: Wand, Überhang oder Flüssigkeit → seitlich ausweichen,
  zunächst nach rechts (Rechte-Hand-Regel): bis zu drei 90-Grad-Drehungen
  pro Tick, erste freie Richtung wird genommen, sonst stehenbleiben. Bei
  wiederholter Blockade kann die Ausweichseite wechseln.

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

- Luanti-Modnamen erlauben nur `[a-z0-9_]` – deshalb `lunati` → `agitator_tag`
  (Titel in mod.conf darf „Tag-Agitator" sein).
- Bei einer Umbenennung überall anfassen: Ordner, Node/Item-Präfixe
  (`agitator_tag:`), Global (`TagAgitator`), Settings (`agitator_tag.*`),
  Chatcommand (`/agitator_tag`), Textdomain, Weltspezifische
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
- Entity-Positionen beim Respawn (`respawn_all`) neu aus dem Storage ableiten;
  Decal-Entities sind `static_save = false` und überleben Neustarts nur über
  den eigenen Storage. Beim Script-Init sind die Mapblöcke noch nicht geladen;
  der Aufruf unterbleibt dort bewusst, der 2-s-Globalstep spawnt nach, sobald
  die Blöcke verfügbar sind.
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
6. Tests: `python3 tools/behavior_test.py` und
   `python3 -m unittest discover -s tools -p "test_*.py"` grün
   (aktueller Check-Stand siehe WISSEN.md); für neue Logik Checks in
   behavior_test.py ergänzen statt „sieht ok aus".

---

## 12. Fallstricke aus dem Spielbau (Repo-Root)

Ergebnisse aus dem Bau des eigentlichen Spiels im Repo-Root (Level aus
Textkarten, HUD-Übersichtskarte, Spieler-Figur, Hauptmenü-Assets). Alle
Punkte sind im Spiel aufgetreten und repariert worden.

### 12.1 PNG-Generierung ohne PIL (tools/gen_textures.py, tools/gen_minimap.py, tools/make_hud_icons.py)

Die Sandbox hat kein PIL bzw. das Spiel will keinen Build-Schritt – die Texturen
werden mit einem Hand-Writer (struct + zlib) erzeugt. Zwei Stolperfallen, die sich
als identisches Client-Symptom zeigten:

- **IHDR-Farbtyp muss zur Bytelänge pro Pixel passen:** 3 Byte (RGB) = Farbtyp 2,
  4 Byte (RGBA) = Farbtyp 6. Ein RGBA-Header über RGB-Daten ist ein **korruptes
  PNG**, das jede Betrachtungsapp stillschweigend falsch (oder gar nicht) anzeigt,
  und in Luanti genau diesen Fehler wirft:
  `generateImagePart(): Could not load image "..." while building texture;
  Creating a dummy image`.
- **Pixelreihen dürfen nicht doppelt geschrieben werden** (verschachtelte
  Skalierungs-Schleife schrieb jede Zeile 3× – Header sagte 384 px, Daten gaben
  1152 „Pixel" pro Zeile).

Regeln daraus:
- `write_png` nimmt den Farbtyp **explizit** entgegen (nicht aus dem ersten
  Element raten – die Zeilen sind flache Int-Listen, da ist nichts abzuleiten).
- Generierte PNGs immer gegenprüfen: `python3 -c "from PIL import Image;
  Image.open(f).load()"` plus Farbtyp-Byte (`data[25]`) und Strohmann-Check der
  Rohdatenlänge (`(1 + w*bpp) * h`).
- Reine Flächen komprimieren extrem gut: eine 384×384-Karte ist als PNG nur
  ~3,6 KB groß – **Dateigröße ist kein Korruptionsindikator**.

Seit Level 10 baut `write_png()` die Rohdaten mit `b"".join()` zeilenweise auf,
statt für jedes Pixel an einen immutable Bytes-String anzühängen. Das vermeidet
quadratisches Kopierverhalten und liefert byteidentische PNGs. Die 768×768-
Minimap von Level 10 wurde in der Sandbox in 0,099 s bei etwa 26 MiB maximalem
RSS gerendert; alle Minimaps der Level 1–9 blieben byteidentisch. Die Messung
ist eine Generator-Messung, keine native Luanti-Performanceaussage.

### 12.1a Stadt-Texturen 64x64 (SharpNet Photo-Realism)

Die 64x64-Stadt-Texturen in `mods/agitator_nodes/textures/` stammen
überwiegend aus dem Public-Domain-Pack **SharpNet Photo-Realism** – direkt
kopiert oder als Tints/Rahmen/Gluhen daraus abgeleitet. Eigens generierte
Werbetafel-Poster sind 256x256 und nicht Teil des Packs. Herkunftstabelle
und Regeneration:
`docs/TEXTURE_SOURCES.md`, Generator `tools/upgrade_city_textures.py`.
`tools/gen_textures.py` skaliert das 64x32-Logikraster für `person.b3d`
mit Faktor 4 in die obere 256x128-Hälfte einer 256x256-PNG; die untere
Hälfte bleibt transparent, weil das Modell nur `v` in `[0, 0.5]` sampelt.
Hi-Res-Details kommen hinzu; die Polizei-Skins rendert
`tools/render_police_hires.py` aus den SVG-Quellen. Credits-Pflicht
(externe Quellen wie SharpNet) steht im README unter "Grafiken & Credits".

### 12.2 Texturname == Dateiname (Media-Index)

- Der Media-Index registriert Dateien aus `mods/*/textures|sounds|media|models|
  locale|fonts` unter ihrem **nackten Dateinamen**. Der Mod-Präfix in Namen wie
  `agitator_mapgen_minimap_level1.png` ist **Konvention, kein Suchpfad**:
  Der Code muss den Namen verwenden, den die Datei wirklich trägt. Ein
  `agitator_core_minimap_dot_self.png`-Verweis auf eine Datei `minimap_dot_self.png`
  findet nichts – Symptom: `SourceImageCache::getOrLoad(): No path found for "..."`
  im Verbose-Log (nur mit `debug_log_level = verbose` sichtbar).
- Server (`Server::fillMediaCache`) scannt die Mod-Ordner ohne Namensfilter,
  kündigt alles an (`no_announce`/Sprachdateien ausgenommen); der Client
  (Einzelspieler inklusive) lädt über die Media-Übertragung bzw. den
  Disk-Cache (`client/media/`, Schlüssel SHA-1). Ein alter Cache ist
  harmlos – neuer Inhalt, neuer Hash.
- Diagnose-Werkzeug der Wahl: **Verbose-Log**. Die Kette lässt sich damit
  Schritt für Schritt verifizieren (Server-Scan → „Loaded cached media" →
  getOrLoad). Engine-Quelle für Details:
  `src/server/server.cpp` (fillMediaCache/sendMediaAnnouncement),
  `src/client/imagesource.cpp`, `src/client/texturepaths.cpp` – `getTexturePath`
  prüft nur `texture_path` + Base-Pack, **nie** Mod-Ordner direkt.

### 12.3 Hauptmenü-Assets (engine-seitig, kein Mod-Code)

- Musik: `menu/theme.ogg` (Ogg Vorbis; Luanti spielt kein MP3/WAV) im
  **Spielordner** (neben `game.conf`), wird abgespielt, sobald das Spiel
  im Hauptmenü ausgewählt ist. Varianten: `theme.1.ogg`, `theme.2.ogg` (Zufall).
- Bilder: `menu/background.*`, `menu/overlay.*`, `menu/header.*`,
  `menu/footer.*`, `menu/icon.*`; Endungen `.png`/`.jpg`/`.jpeg`, mehrere
  Varianten als `$name.1.<ext>` usw. (die Engine zählt pro Endung lückenlos
  und wählt zufällig). Vorschau-Kachel: `screenshot.png`/`.jpg`/`.jpeg`
  im Spielordner. Aktuell: Hintergründe und Screenshot als JPG
  (`background.jpg`, `.1`–`.3.jpg`, `screenshot.jpg` — kleinere Dateien,
  das PNG- Pendant wurde entfernt).
- Doku: https://api.luanti.org/games/ (Abschnitte „Menu images"/„Menu music").

### 12.4 Entity-Physik (Passanten, Patrouille)

- Entities haben **keine Schwerkraft von selbst**: ohne
  `set_acceleration(0, -9.81, 0)` in `on_activate` schweben sie auf Spawnhöhe.
- Kanten (Bordsteine) nicht überspringen: `stepheight = 1.1` in
  `initial_properties` und **keine** Sprung-Logik im on_step – der alte
  Quadrat-Patrouillierende sprang ständig.
- Festhaengen an Moebeln/Laternen: schmale Kollisionsbox statt Vollblock
  (Laternenmast: `node_box` 0.24 breit, `walkable = true` – der Spieler
  kollidiert, Entities umgehen den Pfosten ueber ihre Sonden bzw. die
  Stuck-Erkennung; `walkable = false` funktioniert nicht, sonst laufen
  Spieler durch) und/oder Stuck-Erkennung einbauen (Position gegen Anker
  vergleichen, nach 1,5 s Wegpunkt ueberspringen).
- `initial_properties` nutzen: direktes Lesen von Entity-Definitionen
  (z. B. `static_save`) erzeugt Deprecated-Warnungen ab 5.x.
- **Ruhehoehe nicht annehmen:** Entities (Passant wie Polizist) ruhen im
  Spiel bei `y = 0.5`, nicht auf der Node-Oberkante `y = 1.0`. Eine
  Fuss-Sonde mit `floor(pos.y + 0.1)` zeigt damit auf die Strassenplatte
  selbst – jede Richtung wirkt wie eine Wand, alle Entities stehen.
  Sonden immer mit `floor(pos.y + 0.6)` (plus 1 fuer den Kopf) bauen,
  das funktioniert fuer 0.5 und 1.0. Diagnose: Log-Zeilen
  `blockiert ... (fuss=asphalt)` und `kein freies Wanderziel`.
- **NPC-Spawns und Wanderziele (Review PR #110):** `wander.is_reachable_spot`
  prueft zusaetzlich zur Fuss-/Kopf-Sonde den tragenden Node, die Kartengrenzen
  und eine einheitliche Koerperhoehe. Eine pro Level gecachte Voxel-BFS startet
  am `P`-Spielerspawn; Heimat und Ziel muessen in ihrer Komponente liegen.
  `spawn_civilians` invalidiert den Cache und speichert den Level-Index am
  Entity. Auch das Ausweichziel nach einer 90-Grad-Drehung verwendet diese
  Pruefung. Damit sind versiegelte H-Innenraeume und Zellen ausserhalb der
  128x128-Karte keine zulaessigen Spawns oder Wanderziele mehr.
- **NPC-Bewegung (Review PR #115):** `move_step()` prueft vor dem Setzen der
  Velocity zusaetzlich den tragenden Node unter der Frontzelle auf
  `npc_blocked`. Dieselbe Sperre wirkt nach 90-Grad-Ausweichungen und
  Zielwechseln. Ein Regressionstest integriert die reale `on_step`-Velocity
  ueber 200 Schritte ab `(147,172)` zum jenseits des Rasens liegenden Ziel
  `(161,172)` und ueberwacht jeden betretenen Bodennode; vor dem Fix erfolgte
  der erste Raseneintritt bei Schritt 5.

### 12.5 HUD-Übersichtskarte

- Fenster-Ausschnitt einer großen Karte: `[combine:WxH:dx,dy=bild.png` mit
  **negativen** Offsets croppt zuverlässig; die Karte folgt dem Spieler.
  `clamp_axis()` klemmt nur Achsen mit `size > 2 * RANGE`; kürzere Achsen
  werden auf `origin + size / 2` zentriert. So deckt die Basis bei großen
  Achsen das Fenster vollständig ab und liegt bei kleinen Achsen zentriert
  im Canvas. Der weiße Eigen-Punkt wird als letzter Combine zum Fensterrand
  verschoben.
- Die Basis-PNGs aus `tools/gen_minimap.py` haben fest 3 px/Node. Nur bei
  abweichendem `agitator_minimap_ppn` skaliert ein escaped
  `\^[resize\:<Breite>x<Hoehe>]` die Basis auf `map.w * PPN` beziehungsweise
  `map.h * PPN`; der Default-Pfad bleibt ohne zusätzlichen Resize-Modifikator.
- `RANGE` und `PPN` werden beim Lesen als Ganzzahlen auf 8–64 beziehungsweise
  1–8 begrenzt. `DocumentationConsistencyTests` spiegelt diese Werte gegen
  `settingtypes.txt` und die Basisauflösung gegen `gen_minimap.py`.
- Issue #122: Fünf Behavior-Checks kombinieren sieben Kartenformen von 16×16
  bis 256×256, Mittelposition und alle Ecken mit Default, Minimum, Maximum
  und manuell überschrittenen Settings. Sie prüfen Canvas, achsenweise
  Basis-Offsets, vollständig sichtbaren Eigen-Punkt und escaped Resize.
- Eingebaute Minimap ausblenden: `player:hud_set_flags({ minimap = false })`.
- Bild-HUDs: `size` (neuere Engine) plus `scale` (ältere) beide setzen ist
  harmlos und kompatibel.
- Update-Takt über `minetest.register_globalstep` mit Akkumulator (Default
  0,4 s); Settings: `agitator_minimap_range/ppn/update`.

### 12.6 Test-Stub (tools/behavior_test.py)

- Der Spieler-Stub muss in `players_list` stehen, sonst laufen
  globalstep-getriebene HUD-Updates ins Leere – Klassiker: „HUD bleibt leer,
  obwohl die Logik stimmt".
- Registrierte Handler (globalstep/join/leave) feuern in Registrierungs-Reihen-
  folge; Tests, die Join simulieren, müssen nach dem Anlegen des Spielers
  feuern, nicht vorher.
- Lupa ist Lua **5.5**: For-Schleifenvariablen sind konstant (umbenennen statt
  zuweisen), `loadstring` heißt `load`.
- Der Test muss aus dem Repo-Root laufen (`get_modpath` löst zu
  `mods/<mod>` auf).
- Datei-Existenz-Checks (`io.open`) in Stubs wie im echten Spiel: Der
  Hauptmenü-Musik-Check prüft z. B. `menu/theme.ogg` real, Mod-Texturen über
  `minetest.get_modpath(...)`.

### 12.7 Level aus Textkarten (agitator_mapgen)

- 1 Zeichen = 1 Node, Draufsicht; Meta-Zeilen als `! schluessel: wert`
  (zeit, symbole, cops, passanten, abstand, spieler_min, spieler_max,
  seed, tageszeit, polizei_tempo, skin, house_doors, house_floors).
  Neue Level = neue Datei `levels/level<N>.txt`; die reproduzierbare
  Erzeugung liegt in `tools/gen_industriebrache.py` (Level 1),
  `tools/gen_level_maps.py` (Level 2/4), `tools/gen_level3.py` (Level 3),
  `tools/gen_stadtpark.py` (Level 5), `tools/gen_altstadt.py` (Level 6),
  `tools/gen_plattenbau.py` (Level 7), `tools/gen_stadion.py` (Level 8),
  `tools/gen_mall.py` (Level 9) und `tools/gen_regierung.py` (Level 10).
- `spieler_min` (Default 1) / `spieler_max` (Default 0 = keine
  Obergrenze): Notiz, fuer wie viele Spieler die Karte ausgelegt ist.
  Beim Levelstart Info-Zeile; liegt die anwesende Spielerzahl
  daneben, zusaetzlich eine Warnung (kein Abbruch).
- `seed` (Default numerischer Level-Index): stabiler prozeduraler Seed pro
  Karte. H-Bau, Baeume und Patrouillenrouten verwenden `cfg.seed`;
  Karten ohne das Feld fallen auf den Index zurueck. Beim damaligen Shift auf
  vier Level trugen Stadtviertel/Marktviertel/Nachtlevel die Original-Seeds
  1/2/3, die Industriebrache 1; der Stadtpark als Level 5 verwendet Seed 5,
  die Altstadt als Level 6 Seed 6, die Plattenbau-Siedlung als Level 7
  Seed 7, das Stadion als Level 8 Seed 8, die Shopping Mall als Level 9
  Seed 9 und das Regierungsviertel als Level 10 Seed 10.
  Normalisierte Node-Namen- und Routenvergleiche gegen
  `main` sind in `tools/behavior_test.py` gepinnt (Review PR #106 P2).
- `polizei_tempo` (Issue #91, ohne Angabe kein Override): Patrouillen-
  Tempo der Polizei in Nodes/s fuer dieses Level. `agitator_core.
  spawn_cops` reicht den Wert als drittes Argument an
  `TagAgitator.police.spawn` durch, das ihn als `luaentity.patrol_speed`
  am Cop setzt; `patrol_step`/`search_step`/`return_step` lesen ueber
  `current_patrol_speed(self)` — Feld schlaegt die globale Config
  `police_patrol_speed`, diese schlaegt den Default 2,0. Level 4
  (Nachtlevel) setzt `! polizei_tempo: 2.6` (Generator:
  `tools/gen_level_maps.py` META-Tabelle), Level 1 (Industriebrache)
  `! polizei_tempo: 1.8` (`tools/gen_industriebrache.py`), Level 5
  (Stadtpark) explizit `! polizei_tempo: 2.0` (`tools/gen_stadtpark.py`),
  Level 6 (Altstadt) `! polizei_tempo: 3.0` (`tools/gen_altstadt.py`) und
  Level 10 (Regierungsviertel) `! polizei_tempo: 3.4`
  (`tools/gen_regierung.py`), schneller als alle Bestandslevel.
- `house_doors` (Default `open`): `open` schneidet die bisherigen zwei Nodes
  hohen Haustür-Öffnungen samt Pflasterweg frei. `closed` lässt die Wand
  geschlossen und setzt erst nach den Werbetafeln die soliden Nodes
  `door_lower` und `door_upper` mit eigener zweiteiliger Textur. Level 6
  verwendet `closed`; Level 10 ebenfalls, setzt im Skin `regierung` aber
  `government_door_lower` und `government_door_upper` einmal pro Straßenseite
  ein und unterdrückt Werbetafeln. Level 8 enthält keine H-Regionen und
  daher keine Türen. Level 7 setzt zusätzlich die
  Palette-Option `keep_doors_clear`: Werbetafeln dürfen die
  freien Türzellen auf y=2 nicht wieder verschließen. Andere Skins behalten
  ihre bisherige Poster-Auswahl und damit ihre Bestandsgeometrie.
- `house_floors` (ohne Angabe `nil`): feste Stockwerkszahl zu je vier Nodes.
  Der Zufallswert für zwei bis vier Standardgeschosse wird trotzdem gelesen,
  damit Wandfarben, Werbetafeln und Folge-Zufall stabil bleiben. Level 6 setzt
  `2`: Außenwände enden auf y=8 mit dem Gesims, y=9/10 tragen das Dach und
  y=11 ist Luft. Level 10 setzt `3` für zwölf Nodes hohe H-Flügel und
  Nebengebäude; sein separater K-Kubus ist 24 Nodes hoch. Übrige
  H-Bebauungen behalten die Zufallshöhe. Level 8 verwendet statt Hausgeschossen
  die ausdrücklich codierten Stadionstufen.
- `skin` (Issue #104, ohne Angabe `default`): Material-Skin des Levels.
  Die Karten-Zeichen behalten ihre Funktion, nur die Node-Auswahl kommt
  aus einer Palette (`resolve_skin`/`skin_palette` in `agitator_mapgen`):
  Boden je Zeichen, H-/F-Wandmaterial, Sockel/Gesims, Spruehwand
  (`spray_base`/`spray_wall`), Dach, Perimeter (`perimeter`) und
  Schornstein (`chimney`/`chimney_cap`). Default-Skin = bisheriges
  Mapping (Bestandslevel unveraendert). Nicht skin-gesteuert bleiben
  Bordsteine, Tuer-Pflasterweg, Innenhof-Gras und Werbetafeln. Das klassische
  Fensterraster bleibt Default-logik; eine Palette kann mit `windows` und
  `window_lit` eigene Fenster-Nodes liefern. Bekannte Skins: `default`,
  `industrie` (Betonplatten/Schotter/Klinker/Hallentor/Sheddach/
  Backstein-Perimeter, Texturen via `tools/gen_industrie_texturen.py`),
  `altstadt` (Fachwerk sowie vier Fensterarten via
  `tools/gen_altstadt_texturen.py`), `plattenbau` (reduzierte 64×64-Fassade
  mit 16 Farben via `tools/gen_plattenbau_texturen.py`), `stadion` (Beton,
  Plattenbau-Material und transparenter Zaun via
  `tools/gen_stadion_texturen.py`) und `mall` (eigene Boden-, Wand-, Decken-,
  Glas-, Bank-, Produkt-, Brücken-, Wasser- und Lichttexturen via
  `tools/gen_mall_texturen.py`) und `regierung` (sichtbeton-, fenster-, glas-,
  fahnen-, säulen-, dach-, wasser- und warnschildtexturen via
  `tools/gen_regierung_texturen.py`).
  Level 1 verwendet `industrie`, Level 6 `altstadt`, Level 7 `plattenbau`,
  Level 8 `stadion`, Level 9 `mall` und Level 10 `regierung`. Die Altstadt-Minimap
  nutzt die Default-Farben, Level 7 bis 10 jeweils eine eigene Palette.
  Minimap-Farben pro Skin: `tools/gen_minimap.py` (`read_skin`/
  `palette_for`). Freie Material-Zuordnung pro Kartenzeichen bleibt außerhalb
  des Skins. Funktionale Neu-Zeichen sind ebenfalls Skin-gebunden: Die
  Regierungszeichen `K`, `I`, `W`, `B`, `A` und `T` sowie `fence_height = 2`
  verändern keine Bestandslevel; `G` und `T` erhalten nur im Regierungsskin
  den geschützten Rasenboden.
- `H`-Regionen werden zu Gebäuden (Sockel/Fenster/Gesims/Mansard-Dach/Hof),
  Bordsteine setzt der Generator automatisch an Straßenkanten; Mall und
  Regierungsviertel sind ausgenommen, damit Wasser beziehungsweise geschützte
  Rasenkanten nicht übermalt werden. Level 5
  „Stadtpark“ nutzt drei solche Regionen für Café, Pavillon und Gartenhaus,
  27 Bäume, 14 Laternen und acht separate `S`-Sprühwände. Sein fester
  Kapazitätszeuge belegt neun erreichbare Wandpositionen mit paarweise mehr
  als 24 Nodes Abstand für acht erforderliche Symbole, also eine Reserve.
  Die Café-/Pavillon-Zugänge laufen von z=29 bis z=33 und erzeugen Türen bei
  (44,28) und (84,28). Der Post-Build-BFS in `tools/behavior_test.py` prüft
  die gebaute Geometrie mit solidem Boden auf y=0 und Luft auf y=1/y=2:
  15.527 freie Voxelzellen sind vollständig vom Spawn erreichbar. Davon zu
  unterscheiden sind die 15.450 zusammenhängenden Zellen des Python-
  Zeichenrasters, das Bäume und H-Innenräume nicht als Voxelgeometrie abbildet.
- Level 6 „Altstadt“ nutzt sechs versetzte, fünf Nodes breite `-`-Gassenzüge,
  16 H-Regionen mit 10.060 H-Zellen, 28 `S`-Fassaden, 14 Laternen, acht C-
  und 25 N-Markern sowie den zentralen Spawn `(66,64)`. Der Generator
  schließt 320 Ein-Zellen-Lücken in beiden Richtungen; nur vier der 16
  Regionen bleiben rechteckig. `house_doors: closed` verhindert echte
  Eingänge und setzt 16 Türpaare aus `door_lower`/`door_upper` erst nach den
  Postern, sodass die Textur sichtbar bleibt. `X`-Türanflüge entfallen.
  `house_floors: 2` und `skin: altstadt` erzeugen genau zwei Fachwerk-Geschosse:
  1.828 Außenwandzellen haben Fachwerk auf y=5, Gesims auf y=8, Dach auf y=9
  und Luft auf y=11. Klare, Vorhang-, Dunkel- und Warmlichtfenster sitzen auf
  y=3 und y=7; alle vier Arten kommen in beiden Geschossen vor. Auch die 28
  S-Sprühwände verwenden auf y=2..4 Fachwerk über dem rustizierten Sockel.
  Elf Hofbäume bleiben nur in Regionen mit Stamm und vollständiger 3×3-Krone
  innerhalb der H-Region. Der Validator bestätigt 5.774 zusammenhängende
  Zeichenraster-Zellen und 24 Kapazitätszeugen mit paarweise strikt mehr als
  20 Nodes Abstand für sieben Symbole. Der Post-Build-BFS zählt 13.953 freie
  Voxelzellen: 5.774 erreicht er vom Spawn, 8.179 bleiben absichtlich in
  geschlossenen H-Innenräumen; keine Außenzelle ist unerreichbar.
- Level 7 „Plattenbau-Siedlung“ ist 192×192 Nodes groß und verwendet
  `seed: 7`, `skin: plattenbau`, 540 Sekunden, neun Symbole, zwölf Cops,
  35 Passanten, vier bis zehn Spieler und `abstand: 15`. Zwölf Straßenachsen
  (sechs je Richtung) mit Zentren bei `(4,42,80,118,156,188)` umschließen
  25 rechteckige H-Regionen mit 12.009 H-Zellen; dazwischen liegen 13.539
  `,`-Platzzellen. Spawn ist `(80,80)`, hinzu kommen 32 S-Ziele, 20 Laternen
  sowie zwölf C- und 35 N-Marker. Der Kapazitätszeuge umfasst alle 32
  S-Positionen mit paarweise strikt mehr als 15 Nodes Abstand und damit
  Reserve für neun Symbole.
  Der Validator bestätigt 24.039 zusammenhängende Zeichenraster-Zellen.
  Alle 25 Häuser haben offene zwei Nodes hohe Türen; die Palette-Option
  `keep_doors_clear` schließt genau diese Zellen von den Werbetafel-
  Kandidaten aus. Der Post-Build-BFS zählt 2.088 H-Außenwandzellen, 25
  offene Türen und 33.800 freie Voxelzellen, die vollständig vom Spawn
  erreichbar sind. Level 7 beginnt bei Origin x=1800; `level_size()` und
  der Entity-Cleanup verwenden die tatsächliche Kartengröße, sodass auch
  `(191,191)` erfasst wird. Das Menü skaliert die 576×576-Minimap auf
  6,5×6,5; der HUD-Basisausschnitt an der 192er-Ecke ist ebenfalls gepinnt.
  Level 1–6 bleiben bei 128×128 und ihre TXT-
  Dateien, Minimaps sowie die gepinnte Shift-Geometrie unverändert.
- Level 8 „Stadion“ ist 192×192 Nodes groß und verwendet `seed: 8`,
  `skin: stadion`, 600 Sekunden, zehn Symbole, 15 Cops, **50 Passanten**,
  fünf bis zwölf Spieler und `abstand: 25`. Der Spawn `(96,12)` liegt außerhalb
  der äußeren Rangellipse 88/70 und ist über einen Betonweg mit dem äußeren
  Straßennetz verbunden.
  Um das Zentrum `(95.5,95.5)` liegen zwei durch einen begehbaren Tunnel
  getrennte Ränge mit je sechs Treppenstufen. Der innere Rang verwendet die
  Höhen 1–6; seine Ringe bilden sich aus `60+2h/42+2h` minus `58+2h/40+2h`.
  Der äußere Rang setzt mit Höhen 7–12 fort und nutzt `64+2h/46+2h` minus
  `62+2h/44+2h`. Der Tunnelweg folgt 76/58 minus 72/54, der äußere Straßenring
  92/74 minus 88/70.
  Die Kartenzeichen `1`–`9`, `a`–`c` und `Q` kodieren die massiven Stufen;
  insgesamt entstehen 9.384 Stufen-Zellen. Der Rangkörper besteht aus
  `plattenbau`, jede oberste Trittfläche aus `concrete`. Wege und S-Sprühwände
  verwenden ebenfalls Beton; die S-Sockel bestehen wie die Rangkörper aus
  `plattenbau`. Der Stadion-Skin enthält keine `gravel`-Zuordnung mehr. Da keine H-/F-Regionen vorhanden sind, baut der
  Mapgen keine Fenster, Türen oder Werbetafeln.
  Der Tunnel zwischen den Rängen umfasst 1.640 Zellen: 1.612 `U`, 16 `l` und
  12 `n`. `U` und `n` bieten fünf Nodes Luft auf y=1..5 und eine Betondecke
  auf y=6; `n` ist ein Passanten-Spawn. `l` erhält dieselbe Decke und setzt
  `lantern_on` ohne Mast auf y=4 direkt an eine massive Rangwand; y=1..3 und
  y=5 bleiben frei. Alle 16 Laternen haben aktuell Kontakt zur inneren
  Rangwand `6` (26 Wandkontakte insgesamt).
  Acht radiale Zugänge führen unter dem äußeren Rang hindurch: 200 Zellen mit den Zeichen
  `d`, `e`, `f`, `g`, `i`, `j` und `q` halten dort die Stufen 7–12 oberhalb
  von Decke und Gehweg aufrecht. Der BFS erreicht den Tunnel vom Außen-Spawn;
  Decke, Luft, Laternen und darüberliegender Rang werden zellgenau geprüft.
  Der Rasen folgt der Ellipse 58/40 und umfasst 7.300 Zellen. Ein
  durchgehender Zaun aus 624 `Z`-Zellen umschließt ihn als Ellipse 60/42 minus
  58/40. Der transparente Metallgitter-Zaun ist 12 Nodes hoch, voll
  kollisionsaktiv und nicht kletterbar; auch Tunnel und radiale Wege öffnen
  ihn nicht. Die vollständige äußere Höhen-12-Kante ist zusätzlich durch 628
  `Q`/`q`-Zellen abgesichert: 608 `Q` auf massiven Stufen und 20 `q` über
  Tunnelzellen tragen zwei Nodes `fence` auf y=13–14, y=15 bleibt Luft. Die
  Menge entspricht exakt der 8-Nachbar-Außenkante von 88/70 und ist auch mit
  strikten 4-Nachbarn eine zusammenhängende Kette.
  Neben 32 außen liegenden S-Zielen gibt es 24 äußere `L`- und 16 Tunnel-`l`-
  Laternen sowie 1 P-, 15 C- und 50 Passanten-Marker (38 `N`, 12 `n`). 30
  Marker liegen außen, 20 auf inneren Radial-/Tunnelwegen; zwölf `n` liegen
  im Tunnel, acht weitere `N` auf inneren Radialwegen. Die Cops liegen
  außerhalb mit mehr als 50 Nodes Abstand zum Spawn und mehr als 20 Nodes
  zueinander. Das produktive Patrouillennetz nimmt im Stadion neben `-`, `C`
  und `N` auch `,`-Platzzellen auf; alle 15 Routen sind mit den produktiven
  Seeds `i * 131 + 7` auf mindestens zwei eindeutige Wegpunkte und positive
  Länge geprüft. 16 S-Positionen bilden einen Kapazitätszeugen mit paarweise
  strikt mehr als 25 Nodes Abstand und damit Reserve für zehn Symbole.
  Der Validator bestätigt 18.736 zusammenhängende begehbare Außen- und
  Tunnel-Zellen. Der Post-Build-BFS zählt 26.036 freie Voxelzellen: 18.736
  erreicht er vom Außen-Spawn, genau die 7.300 Rasen-Zellen bleiben
  unerreichbar; keine andere Zelle ist versiegelt. Alle 50 NPC-Spawns und
  1.000 Wanderziele bleiben auf diesen Wegen. Level 8 beginnt bei Origin
  x=2100 und endet bei x=2291, nach Level 7 bei x=1800 bis 1991. Menü und HUD
  verwenden die 192er-Grenzen und die 576×576-Minimap mit eigener
  Stadion-Palette einschließlich `Q`/`q`, `l` und `n`; der Entity-Cleanup
  erreicht `(191,191)` und alle 50 Passanten. Nach Level 7 folgt automatisch
  Level 8 und nach Level 8 die Shopping Mall als Level 9. Die TXT-Dateien,
  Minimaps, Seeds und Shift-Geometrie der Level 1–7 bleiben unverändert.
- Level 9 „Shopping Mall“ ist 192×192 Nodes groß und verwendet `seed: 9`,
  `skin: mall`, 480 Sekunden, acht Symbole, zehn Cops, 60 Passanten, vier bis
  zehn Spieler und `abstand: 25`. Der Spawn `(75,1)` liegt am oberen Ende des
  linken Längsgangs. Zwei 30 Nodes breite Längsgänge auf x=60..89 und x=102..131
  erstrecken sich über z=1..190. Der Mittelstreifen x=90..101 besteht aus 2.100
  `A`/`E`-Wasserzellen; drei fünf Nodes breite Querwege auf z=30..34, z=90..94
  und z=150..154 enthalten 180 Brückenstrukturzellen und verbinden beide
  Wasserseiten. Davon sind 108 `u`-Zellen begehbar; 72 `G`-Zellen an den
  Brückenrändern und 350 `E`-Zellen an den Wasserlängskanten verwenden denselben
  voll kollisionsaktiven, nicht kletterbaren `fence`-Node wie das Stadion,
  jedoch nur auf y=1..2. y=3..10 ist über allen 422 Zaunzellen Luft.
  Shopblöcke auf x=1..59 und x=132..190 sind in 20 nicht betretbare Geschäfte
  geteilt. Die Karte enthält 18.152 M-Wandzellen, 274 W- und 548 V-Glaszellen,
  1.644 O-Produktzellen, 32 S-Sprühziele, 30 B-Bänke, 13.069 `-`-Wegzellen und
  108 `u`-Brückenzellen. Glas liegt auf y=2..4, ist transparent und `glasslike`,
  aber voll kollisionsaktiv und unzerstörbar; direkt dahinter stehen Produkte.
  Beide Glasscheiben sind einfarbig transparent und ohne Rahmen, Kreuz oder
  Reflexionen. Normales Glas emittiert mit 3, beleuchtetes Glas mit 10. Aus den
  6.576 Produkt-Node-Positionen wählt der Mapgen deterministisch 1.104 Nodes
  mit Büchern, 5.468 Nodes mit fünf neuen Produktsorten sowie vier Plakate.
  Die Zuordnung ist Rabe→L03 `(58,2,43)`, Bäckerei→L06 `(58,2,103)`,
  Lampen→R03 `(133,2,43)` und Lotterie→R09 `(133,2,163)`. Damit liegen
  xp/xn/zp/zn bei 2/2/0/0. L04 hat bewusst kein Plakat; an `(58,2,62)`
  steht wieder Spielzeug. Die Drogerie-Grafik bleibt unplatziert.
  Jedes Plakat leuchtet mit 6 und zeigt nur zur angrenzenden Glasfront.
  Produkte und Plakate sind solide, unzerstörbar und tragen kein `shop_window`.
  Wasser ist ein nicht begehbarer Flüssigkeits-Node auf y=-1 und y=0 und
  emittiert mit `paramtype = "light"` und `light_source = 6`; Brücken sind
  begehbarer Boden auf y=0. Shopwände und Sprühwände reichen bis y=10,
  y=11 ist durchgehend Mall-Decke.
  Die Kartendatei enthält keine Lampenzeichen. Nach dem Deckenbau setzt
  `build_level()` auf jeder Zelle mit `-`, `P`, `C`, `N` oder `u` und geradem
  `x` und `z` ein Panel auf y=10. Ist `(floor(x/2)*3 + floor(z/2)*5) % 8 == 1`,
  wird `mall_light_flicker` statt `mall_light` gesetzt. Das ergibt 3.393 Lampen,
  davon 2.971 statische und 422 flackernde. `mall_light_flicker` schaltet per
  deterministischem ABM ohne `math.random` zwischen Helligkeit 14
  (Luanti-Maximum) und `mall_light_dim` (6). Jede begehbare Zelle hat
  höchstens zwei Nodes Manhattan-Abstand zur nächsten Lampe. Durch das Entfernen der früheren
  Lichtbelegung veränderten sich neun Passantenmarker bei der neutralen
  Neuverteilung; Spawn und alle zehn Cops bleiben identisch.
  Zusätzlich ersetzt `build_level()` an 20 Hauptfronten Wandzellen durch 492
  Leuchtreklamen-Basis-Nodes. 20 Schilder liegen auf y=5..6; das zusätzliche
  gelbe R11 mit `Schuster - Schustar` liegt über R06 auf y=7..8.
  `tools/gen_mall_schilder.py` erzeugt 25 Atlanten und `mods/agitator_nodes/mall_schilder.lua` als gemeinsame
  Datenquelle für Positionen, Node-Varianten und Animationsparameter. Die
  Tile-Namen nutzen `[sheet:<breite>x2:<x>,<y>]`. Entsprechend den UV-Achsen
  aus Luanti 5.18.1 läuft die Kachelfolge auf `xp` mit z und auf `xn` entgegen
  z; Bildoben liegt beim Standard-Schild auf y=6, Bildunten auf y=5, bei R11
  entsprechend auf y=8 und y=7. Siebzehn Schilder leuchten statisch mit 7,
  zwei Pulse wechseln zwischen 9 und 6, zwei Textwechsel bei jeweils 7. Sechs Namen verwenden echte Umlaute:
  `font_text()` liefert die Grundbuchstaben, `draw_sign_text()` ergänzt deren
  zwei Punkte und `mall_schilder.lua` wird als UTF-8 geschrieben. Der Validator
  akzeptiert ASCII und ÄÖÜäöü und weist andere Unicode-Zeichen zurück.
  Der gemeinsame `fence`-Node trägt `not_sprayable = 1`; `on_use_spray()` und
  `place_graffiti()` lehnen ihn dadurch ohne Job, Cooldown, Sound oder Symbol ab.
  Beide Glasvarianten tragen `shop_window = 1`. Schon ein gültiger Sprühstart
  ruft `nearest_patrol_alarm_at()` ohne Telefon- oder Alarmsound auf;
  `shop_alarm_at()` bleibt als Alias erhalten. Die Funktion wählt
  ausschließlich die nächste aktive Patrouille im Zustand `PATROL`, setzt deren
  `last_known` auf die Gangzelle vor dem Fenster in Spielerfußhöhe und lässt
  sie nach der Anfahrt mit der vorhandenen Suche um diesen Punkt arbeiten.
  `SUSPICIOUS`-, `CHASE`- und `RETURN`-Cops werden nicht umgeleitet. Ein
  früherer Fensteralarm behält deshalb Ziel und Suche; ein weiterer Alarm wählt
  den nächsten freien Cop. Verdacht und HUD eines nicht ausgewählten Cops
  bleiben unverändert und werden durch dessen normale Rückkehr zurückgesetzt.
  Der Validator und der Post-Build-BFS bestätigen 13.248 freie und vom Spawn
  erreichte Zellen sowie durchgehende zweistöckige Zäune. Der Behavior-Test
  prüft außerdem Wasser- und Restlicht mit 6, helle Panels mit maximal 14,
  jede prozedurale Lampe und jede lampenfreie Zelle auf y=10 sowie sämtliche
  6.576 Auslagen mit vier ladengenauen Plakaten unten auf y=2 und L04 ohne Plakat,
  492 Schilder-Platzierungen, UV-Eckkacheln, 582 Node-Varianten und vier
  Schilder-ABMs sowie Zaun-Sprühschutz, stummer Schaufensteralarm nur für freie
  `PATROL`-Cops, dessen Suche am Fenster, die Auswahl bei einem zweiten Alarm
  sowie unveränderter Verdacht und HUD-Rücksetzung eines anderen Cops.
  Alle 60 NPC-Spawns und 1.200 Wanderziele bleiben auf Wegen und Brücken, 16
  S-Positionen bilden den Kapazitätszeugen. Level 9 beginnt bei Origin x=2400
  und endet bei x=2591. Nach Level 8 folgt automatisch Level 9, nach Level 9
  automatisch Level 10. Menü, HUD und Entity-Cleanup
  verwenden die 192er-Grenzen und die 576×576-Minimap. Deren Renderer zeigt
  ausschließlich die Zeichenpalette und lässt die prozeduralen Deckenlampen
  und Leuchtreklamen bewusst weg. Die TXT-Dateien, Minimaps, Seeds und
  Geometrie der Level 1–8 bleiben unverändert.
- Level 10 „Regierungsviertel“ ist 256×256 Nodes groß und verwendet `seed: 10`,
  `skin: regierung`, 720 Sekunden, zwölf Symbole, 30 Cops, 40 Passanten, fünf
  bis zwölf Spieler, `abstand: 25`, `tageszeit: 0.75`, `polizei_tempo: 3.4`,
  `house_floors: 3` und `house_doors: closed`. Der Spawn `(128,244)` liegt in
  der südlichen Start-Esplanade vor den Rasenstreifen. Der nördliche Kubus
  `K=(104..153,8..46)` und alle sechs H-Regionen verwenden an ihren
  Außenhüllen helle `government_wall`-, `government_stone`-
  `government_window`-, `government_window_lit`- und `government_roof`-
  Materialien; nur die eigentliche Levelbegrenzung bleibt aus `perimeter`
  (Level-Mauer). Die K-Hülle reicht auf y=1..24 mit
  durchgehendem Dach auf y=25; H-Wände reichen auf y=1..12 mit durchgehendem
  Dach auf y=13 und zweitem Dachrand auf y=14. Alle Innenräume bleiben hohl
  und versiegelt. An jeder Straßenseite der sechs H-Regionen setzt der Mapgen
  nahe der Regionsmitte ein geschlossenes, unzerstörbares Paar aus
  `government_door_lower` und `government_door_upper`, insgesamt 22 Türen.
  Vier `I`-Regionen mit je 4×4 Zellen bauen Betonsäulen auf y=1..16 mit Kappe auf
  y=17. Nur dieses Level emergiert bis y=32; die Bestandslevel behalten ihr
  Bau-Maximum y=21.
  Die Südseite bei z=46 enthält eine doppelte Glasfront: Rahmen und
  Mittelpfosten auf x=122,128,129,135, Glas auf x=123..127 und 130..134, jeweils
  auf y=1..7, sowie ein durchgehender Steinsturz auf y=8. `government_glass`
  ist `glasslike`, kollisionsaktiv, unzerstörbar und unbesprühbar; direkt hinter
  der Front ist der hohle Innenraum ohne Wand. Zwei 2×4-Atlanten sitzen auf
  y=7..10 in der Wand: blau auf x=120..121 und schwarz auf x=136..137. Von
  Süden aus gesehen hängt damit links die schwarze und rechts die blaue Fahne.
  Die zehn zwischenzeitlichen einzelnen `lantern_on`-Lampen auf y=4 sind
  entfernt; der Mapgen platziert im Regierungsviertel keine zusätzlichen
  Wandlampen.
  Der Brunnen um `(128,88)` enthält 613 `W`-Wasserzellen auf y=-1..0 über
  Stein, 184 `B`-Steinrandzellen auf y=1 und 212 `Z`-Zaunzellen auf y=1..2.
  `fence_height = 2` gilt nur für den Regierungsskin; der gemeinsame Zaun
  bleibt voll kollisionsaktiv, nicht kletterbar und unbesprühbar. Der mittlere
  Längsrasen `(120..132,144..232)` ist entfernt und ergibt einen freien
  Zentralweg. Kreuzende Straßen schneiden die sieben verbleibenden
  Rasenrechtecke in elf `G`-Bereiche mit 6.231 Zellen. Acht `T`-Marker stehen
  auf ebenfalls geschütztem Rasen und bauen je einen Großbaum mit Stamm auf
  y=1..10 und sieben Nodes breiter Krone auf y=7..13. `government_lawn` trägt `protected_lawn = 1`
  und `npc_blocked = 1`: Spieler können auf freie Rasenzellen eintreten,
  NPC-Spawns, Wanderziele und Bewegungen nicht; Baumstämme bleiben
  kollisionsaktiv.
  Vier `A`-Paare bei z=233 setzen je zwei Nodes breite und hohe
  Warnschilder aus einem 2×2-Atlas; das Paar des entfernten Mittelrasens
  entfällt. Die +Z-Seite zeigt nach Süden und ihre U-Achse läuft entgegen der
  Welt-X-Achse, deshalb ist die Spaltenzuordnung gegenüber +X umgekehrt. Die
  Nodes leuchten mit 4 und sind unbesprühbar; der Text lautet exakt „RASEN
  BETRETEN, STRENGSTENS VERBOTEN“.
  `agitator.check_grass_alarms(dtime)` wertet den Boden unter jedem Spieler
  aus. Der Übergang auf `protected_lawn` und ein gültiger Sprühstart auf
  demselben Node rufen gemeinsam `agitator.grass_alarm_at()` auf. Ein Core-
  Wrapper um `on_use_spray` reagiert nur auf einen tatsächlich neu angelegten
  Sprühjob. Die Alarmfunktion wählt ausschließlich die nächstgelegene aktive
  Patrouille im Zustand `PATROL`, setzt `last_known` in Spielerfußhöhe und
  verwendet die vorhandene Anfahrts- und Suchlogik ohne Telefon- oder
  Alarmsound. `shop_alarm_at()` bleibt als Alias für die Mall erhalten.
  Stehen bleiben löst nichts erneut aus. Betreten und Sprühen teilen einen
  achtsekündigen Cooldown pro Spieler; ein späterer Alarm wählt gegebenenfalls
  einen anderen freien Cop. Gefangene und gewöhnliches Gras sind ausgenommen.
  Levelstart, -ende und Spielerverlassen setzen den Alarmzustand zurück.
  Die Karte enthält 1.950 K-, 8.820 H-, 64 I-, 24 S-, 30 C-, 40 N-, 6.231 G-
  und acht T-Zellen. Alle 24 S-Positionen haben paarweise strikt mehr als 25
  Nodes Abstand. Der Python-Validator bestätigt 46.402 zusammenhängende
  Wegzellen und 52.633 Spielerzellen inklusive freier Rasenzellen. Der
  Post-Build-BFS erreicht exakt diese 52.633 Zellen; Baumstämme sowie freie H-
  und Kanzleramtsinnenräume bleiben versiegelt. Alle 40 NPC-Spawns und 800
  Wanderziele bleiben auf Nicht-Rasen-Wegen. Behavior-Tests prüfen außerdem
  die Regierungsmaterialien von Kubus und H-Häusern, 22 geschlossene Türen an
  den Straßenseiten sowie Lampenfreiheit, die Nische hinter der Tür, Glas-,
  Fahnen-, Baum-, Säulen-, Brunnen- und Schildgeometrie zellgenau,
  Warnschild-Direktplatzierung, stummen Ersteintritt und Sprühstart, gemeinsamen
  Cooldown, zweiten freien Cop, Suche, gewöhnliches Gras, Gefangene,
  256er-HUD-Grenzen, Menü, Symbolabstand und Cleanup bis `(255,255)`.
  Level 10 beginnt bei Origin x=2700 und endet bei x=2955. Beim Mod-Laden
  assertet ein neuer SPACING-Check für alle Level `origin(i-1) + Breite(i-1)
  <= origin(i)`; bis zum nächsten 300er-Raster bleiben 44 Nodes frei. Nach
  Level 9 folgt automatisch Level 10 mit 30 Cops und 40 Passanten; nur Level
  10 endet mit dem finalen Sieg ohne Auto-Advance. #92 „Showdown“ ist nicht
  Bestandteil dieser Implementierung. Die 768×768-Minimap verwendet eine eigene
  Regierungspalette einschließlich der Baummarker; das Menü skaliert sie
  weiterhin auf 6,5×6,5 Formspec-Einheiten. Native Lesbarkeit, tatsächliche
  Cop-Anfahrt, Kollision und ABM-Performance mit 30 Cops auf 65.536 Karten-
  Zellen bleiben für den User-Playtest offen; die Sandbox-Tests behaupten diese
  nativen Ergebnisse nicht.
- `F`-Regionen (Issue #103) werden zu Fabrikhallen: kleine Hallen sind
  8 Nodes hoch, zusammenhängende Grundrisse ab 30×20 Nodes 10 Nodes.
  Außenwände erhalten Sockel und Cornice; Fenster sitzen nur auf
  `hh == height - 2` und `along % 6 == 0`. Auf `height + 1` liegt eine
  durchgehende Dachplatte, auf `height + 2` erhoehen Streifen mit
  `(x - minx) % 8 < 2` das Sheddach. Material kommt aus der Level-Palette.
  Nur Regionen mit einer gültigen `S`-Toröffnung werden hohl gebaut; Regionen
  ohne gültiges Tor bleiben massiv. Die Torfindung verlangt genau einen
  offenen Außen-Nachbar und sechs passende F-Zellen (drei breit, zwei tief)
  auf einer Seite. Sie schneidet drei Nodes breit und vier Nodes hoch
  (`y=1..4`) sowie zwei Nodes tief frei; `y=5` bleibt Sturz. Die `S`-Säule
  und ihre gegenüberliegende F-Rahmenzelle werden nach dem Freischnitt auf
  `y=1..4` mit `pal.spray_wall` belegt (Industrie: durchgehend `gate_metal`).
  Die `S`-Säule bleibt Sprühfläche; `y=5` wird nicht Teil des Metallrahmens.
- `R` (Issue #103) erzeugt einen voxel-runden Schornstein: Schaft mit
  Radius 3 (`dx*dx + dz*dz <= 9`) auf y=1..16, dunkles Band mit Radius 3
  auf y=17 und Kranz mit Radius 4 (`d2 <= 16`) auf y=18. Im Kranz nutzt
  das Zentrum (`d2 <= 4`) `chimney_cap`, der uebrige Ring `cornice`;
  y=19 bleibt Luft. Der Schaft nutzt `chimney`.
- `h` und `k` (Nutzer-Feedback PR #106) markieren große beziehungsweise
  kleine Schotterhügel als Sichtschutz. Der Boden kommt aus der Skin-Palette
  (`cobble` im Default, `gravel` in der Industrie). Für jede Hügelzelle wird
  die Höhe als Manhattan-Abstand zur nächsten Zelle berechnet, die weder `h`
  noch `k` ist; das zeichenabhängige Limit beträgt 6 für `h` und 4 für `k`.
  Gebaut werden `y=1..height`. Der Industrie-Generator setzt vier `h`-Kegel
  mit Radius 6 um `(14,18)`, `(114,18)`, `(14,110)` und `(114,110)` sowie
  zwei `k`-Kegel mit Radius 4 um `(46,95)` und `(82,95)`. Er wandelt dafür
  nur bisherige `.`-Zellen um; insgesamt sind es 550 Hügelzellen. Minimap
  und Preview besitzen eigene Farben für beide Zeichen.
- `street_points()` sammelt zuerst 5×5-Strassenzonen im Raster ab Offset 4.
  Nur wenn das leer bleibt, verwendet es dasselbe Raster ab Offset 0
  (Issue #103, fuer die Industriebrache). Bestandslevel mit vorhandenen
  Punkten behalten dadurch ihre bisherige Punktfolge.
- Patrouillen-Routen: Breitensuche über `-` sowie die Spawnmarker `C`/`N`,
  im Stadion zusätzlich über `,`-Platzzellen; Ecken werden als Wegpunkte
  verwendet, Hin- und Rückweg bilden eine geschlossene Route. Eine isolierte
  Startzelle ohne erreichbare Nachbarzelle liefert `nil`; der Core verwendet
  dann sein Quadrat-Fallback, statt degenerierte Doppelpunkte zu akzeptieren.
- Karten-Draufsicht fürs HUD kommt aus **derselben** Textkarte
  (`tools/gen_minimap.py`): Level und Karte können nicht auseinanderlaufen.
  `F` besitzt eigene Farben in Default- und Industrie-Palette; `draw_chimneys()`
  zeichnet zu jedem `R` den Kranz mit Radius 4 und das Zentrum `d2 <= 4`
  (Issue #103).
- Level-Menue (`agitator_core`, Formspec `agitator:levels`): `/agitator`
  bzw. `/agitator menu` oeffnet es (Privileg `server`). **Auto-Anzeige im
  Server-Betrieb:** Beim Join oeffnet es sich automatisch fuer Spieler mit
  Privileg `server`, solange kein Level laeuft; bei der Erstanmeldung
  erst nach der Charakter-Wahl (der Gender-Dialog hat Vorrang, das Menue
  verkettet im Gender-Feld-Handler). Dropdown mit
  `Level 1..n` (wahlweise Vorauswahl = laufendes Level), darunter Meta-
  Infos (Zeit, Symbole, Cops, Passanten, spieler_min/max) und als
  `image[]` die Minimap-Textur des Levels; `Starten`-Button ruft
  `start_level()` und prueft **das Privileg selbst** (`check_player_privs`
  server – das Menue kann ohne das priv-geschaetzte Kommando erscheinen,
  ein gemoddeter Client koennte sonst Level starten); ohne Privileg ist
  der Klick ein No-op. Nach erfolgreicher Auswahl schliessen beide
  Dialoge via `minetest.close_formspec`. Dropdown-Events re-showen das
  Formspec, die Auswahl liegt pro Spieler in `menu_sel` (nach Start
  zurueckgesetzt). `start <n>` startet ein vorhandenes Level; der Loader
  unterstützt zusammenhängende Level 1–64.
  Fallen (Engine-Verhalten 5.8): Dropdown-Items **ohne `S()`** bauen –
  der Client sendet den Item-Text nur escape-unescaped zurueck,
  Uebersetzungs-Markup wuerde die Auswahl unlesbar machen. Im
  Field-Handler zuerst `start` pruefen (der Start-Klick sendet den
  Dropdown-Wert mit), dann `quit` (Esc schliesst, nichts neu anzeigen),
  erst dann `level_sel` re-showen.
- Ist `#agitator_mapgen.LEVELS == 0`, liefert `show_level_menu()`
  `false, S("Keine Level verfuegbar.")`; der Chatcommand gibt diese zweite
  Rückgabe direkt als Fehlertext aus.
- `! zeit:` darf Bruchsekunden enthalten. Levelstart-Chat und Menü runden den
  Sekundenanteil mit `math.floor` für `%02d` ab; `time_left` behält den
  tatsächlichen Bruchteil, wie zuvor schon die HUD-Anzeige.
- Lichtberechnung: `calc_lighting` braucht bei non-Mapgen-VoxelManip die
  Bereichsargumente (`vm:calc_lighting(min, max)`), sonst warnt die Engine
  („calc_lighting called for a non-mapgen VoxelManip object“).

### 12.8 Sprint-Ausdauer (agitator_tag/sprint.lua)

- Ausdauer in **Blöcken** (Setting `agitator_tag.sprint_stamina`, Default 50):
  Verbrauch = tatsächlich gerannter xz-Weg pro Schritt; Stillstehen mit
  gedrückter Taste verbraucht nichts. Erholung: volle Ausdauer in
  `agitator_tag.sprint_recover_time` Sekunden (Default 15).
- Erschöpfung sperrt den Sprint bis 20 % Erholung (`RESTART_FRACTION`),
  sonst flackert der Speed an der 0-Grenze.
- **Verbrauch pro Schritt begrenzen** (`min(moved, dtime * 10)`): Teleports
  (Levelstart) und Lag-Sprünge dürfen nicht als Rennweg zählen – sonst ist
  der Spieler nach dem Teleport sofort erschöpft.
- **Zusammenspiel mit dem Sprühvorgang:** der Sprint-Globalstep setzt
  sonst jede Sekunde die Speed-Overrides zurück und würde die
  Immobilität beim Sprühen (speed = 0) aufheben – er muss Spieler mit
  aktivem Spray-Job überspringen (`TagAgitator.graffiti.active`).
- Rennbalken (`hud.show_stamina/hide_stamina`) analog zum Sprühbalken,
  eine Zeile darüber (`y = 0.82`), Farbe grün/gelb/rot je Restausdauer,
  ~10 Hz per Globalstep-Akkumulator, ausgeblendet bei voller Ausdauer.

---

## 13. Erweiterungen der Checkliste (Spiel)

Ergänzend zu Abschnitt 11:

7. Neue Map-Textur? → `python3 tools/gen_minimap.py` aus dem Repo-Root
   ausführen; PNG mit PIL validieren und **Dateiname == Texturname im Code**
   prüfen (12.2).
8. Neues Entity? → Schwerkraft in `on_activate` setzen (12.4), an
   `initial_properties` denken.
9. Hauptmenü-Asset ergänzt? → Nur Datei ablegen und committen (12.3), kein Code.
10. Textkarten-Charakter ergänzt? → Legende im Kopf von
    `agitator_mapgen/init.lua`, Palette in `tools/gen_minimap.py` und
    Renderer im jeweiligen Level-Generator pflegen.
11. Neues Deko-Node mit Text? → Poster-Textur mit PIL generieren
    (`tools/gen_billboards.py` als Muster: Amtsstil, `fit_font` gegen
    Abschneidung). Wandmontage ohne Karten-Zeichen: der Mapgen sucht pro
    Haus Wandzellen mit begehbarem Feld davor und ersetzt die
    Fassadenzelle auf ground_y + 2 zufaellig durch
    `billboard_wall_{zn,zp,xn,xp}_*` (Suffix = Strassenseite, Poster als
    voller Block in der Wand, Issue #90); Wandzellen in Fenster-Spalten
    (along % 3 == 1, Fensterband ab hh = 3 direkt ueber dem Poster)
    werden ausgeschlossen.

## 14. Gefangenenzustand (Passanten-Tarnung)

Wird ein Spieler von einer Patrouille geschnappt (`police.arrest_player`),
wird er zum Passanten (`agitator_tag/src/captured.lua`):

- **Optik/Physik:** `set_properties` auf `person.b3d` mit zufälliger
  trauriger Passant-Textur, `physics_override speed = 0` (keine eigene
  Steuerung). Restaurierung auf `agitator_player.b3d` +
  `agitator_player_hoodie.png` bei der Freilassung.
- **KI-Wandern:** Globalstep bewegt den Gefangenen mit `set_pos` in kleinen
  Schritten (`captured_speed`, Default 1.2 m/s) zu zufälligen Zielen im
  Umkreis von 8 Blöcken. Freie Stellen wie bei den Passanten prüfen
  (Fuss/Kopf in Luft, Boden begehbar); blockiert → neues Ziel.
  Spieler stehen auf der Node-Oberkante, daher `floor(pos.y + 0.5)`.
- **Spieler-Anker statt y-Pinning (#27):** `wander_step` zieht die Hoehe auf
  die Spieler-Anker-Hoehe der begehbaren Flaeche (`ground_y_at`: Oberflaeche
  - 0.5, Suchfenster 32 Nodes nach unten), statt `pos.y` zu pinnen.
  Hintergrund: Die Engine verankert Spieler-Positionen einen halben Node
  unter den visuellen Fuessen (lightdebug 2026-12-21: stehender Spieler
  auf vollem Bordstein-Node meldet Fuesse 0.50, Oberflaeche 1.00) - die
  Oberflaechen-Hoehe als set_pos-Ziel hielt die getarnte Figur 0.5 Nodes
  ueber dem Boden, sichtbar fuer andere (der eigene Client faellt nur
  fuer sich selbst); auch der Verhaftungs-Teleport (Spawn = Node-Decke)
  setzte sie direkt in die Schwebehoehe - die Verhaftung snappt deshalb
  sofort. Mesh-Seite ist nicht die Ursache: person.b3d und
  agitator_player.b3d sind byteidentisch.
- **Freilassung:** nach `agitator_tag.captured_time` (Default 180 s) oder,
  wenn er innerhalb `agitator_tag.captured_symbol_radius` (Default 3 Blöcke)
  an einem gesprühten Symbol vorbeikommt (Abgleich mit
  `TagAgitator.graffiti.storage`). Offline-Spieler mit abgelaufener
  Absitzzeit werden im Globalstep aus der `captured`-Tabelle entfernt
  (`force_release`-Vermerk raeumt beim Rejoin das Spieler-Meta auf,
  Issue #44) – sonst bliebe `is_captured` fuer nie wiederkehrende
  Spieler dauerhaft true.
- **Integrationspunkte:** Sprint-Globalstep und `on_use_spray` springen für
  Gefangene ab (sonst würden sie die Immobilität aufheben bzw. Sprühen
  erlauben); Polizei überspringt Gefangene im Sichtkegel und verhaftet sie
  nicht erneut; `agitator_core` ruft beim Levelstart `release_all()` und im
  `on_joinplayer` `reapply()` (Rejoin stellt die Tarnung über Spieler-Meta
  wieder her, **nach** der eigenen Optik, sonst überschreibt diese sie).
- **HUD:** Gefangen-Balken (`hud.show_captured/hide_captured`, y=0.74) mit
  Restzeit-Countdown; Farbe blau, Beschriftung „Gefangen M:SS".

### 14.1 Cop-Modus (Issue #16, PR #64)

Schlaegt ein Spieler eine Patrouille (`police.lua` `on_punch`), wird er
nicht festgenommen, sondern selbst zum Polizisten
(`captured.start(puncher, 60, "cop")`):

- **Ausloeser Spieler-gegen-Spieler (Issue #84):** derselbe Effekt beim
  Schlag auf einen **Spieler**-Polizisten — `minetest.register_on_
  punchplayer` in `police.lua` (direkt neben dem NPC-`on_punch`, teilt
  `PUNCH_EXTRA_TIME` + `play_state_sound`). Das Opfer muss
  `captured.is_cop(name)` sein (nur Cop-Modus, nicht Passanten-Modus),
  der Schlager darf nicht `captured.is_captured` sein (wie beim NPC-
  Pendent ausgeschlossen, kein Refresh fuer Cop-Schlager). Der
  Widerstands-Sound ertoent am Opfer (weibliche Opfer: `_w`-Variante
  via `agitator.player_gender(victim)`, siehe Sound-Abschnitt),
  Schaden/Rueckgabe und das Opfer selbst bleiben unveraendert.
  Umwandlung identisch: `captured.start(hitter, 60, "cop")` — Dauer
  `captured_time` + 60 s, Start am Schlagort.
- **Optik/HUD:** `police.b3d` + `police_skin[_f].png`, Alarm
  „Cop-Modus" (Icon + Kurzztext unten links, Issue #86), Countdown
  „Dienst M:SS" statt „Gefangen".
  Dauer `captured_time` + 60 s, Start am Schlagort (kein Teleport).
- **Ende:** nur nach Zeit oder Level-Reset (`release_all`) — keine
  Symbol-Befreiung (User-Entscheid). Rejoin ueber Meta
  `agitator_tag_captured_mode`.
- **Cop-KI** (`cop_ai_step`, Globalstep-Dispatch bei `mode == "cop"`):
  Spiegelung von `police.lua` `chase_step`, vereinfacht um Stuck-
  Erkennung/Suchschleifen. Zustaende `patrol` (Level-Route via
  `agitator_mapgen.patrol_route`, sonst Zufallsziele), `suspicious`
  (Sichtkegel via `detection.can_see`, Alarm „Verdacht" (Key "verdacht",
  gelb) + Sound, 1,5 s) -> `chase` (Alarm „Verfolgung!" (Key "verfolgung",
  rot, pulsierend), `police_chase_speed` 3,5). Verhaftung bei Kontakt
  (dist < 1,5) via `police.arrest_player`, nur bei Sichtkontakt; ohne
  Sicht laeuft die KI zur letzten bekannten Position. Nach 5 s ohne
  Sicht: Aufgabe + `call_reinforcements(letzte Position)`.
- **Zielwechsel:** `cop_set_target` meldet das alte Opfer ab (Alarm-Reset,
  Timer-Reset) und initialisiert das neue — keine verwaisten
  Verdacht-/Verfolgungs-Daueralarme.
- **Bewegung:** `set_pos`-Schritte auf begehbarem Boden; die KI haelt die
  Hoehe bei Jump-Control, positiver Vertikal-Geschwindigkeit oder
  spuerbarer Luftlage (der Absprung hebt ~0,585 Nodes/Schritt und laege
  damit unter einem reinen Hoehen-Schwellwert), sonst Snap auf die
  Oberflaeche. Bewusst Abweichung vom Tarnungs-`wander_step` (snappt
  weiter). `set_yaw` ist bei Spielern die Kamera-Yaw — die KI dreht den
  Charakter inkl. Blick (wie die Tarnung, technisch nicht trennbar;
  Chat-Text entsprechend praezisiert).
- **Alarm-Lebenszyklus:** `cop_discard_state` raeumt die KI vor JEDEM
  Verwerfen von `captured[name]` auf (Release, Offline-Expiry,
  `release_all` offline, `reapply`).
- **Geteilte Chase-Buchhaltung:** siehe Abschnitt 18.3 — Spieler-Cops
  registrieren sich wie NPCs in der gemeinsamen `chasers`-Registry;
  `police.reset_chases()` ruft zusaetzlich
  `captured.reset_cop_chases()` auf (atomarer Levelstart-Reset, Fenster
  bis `release_all` im Build-Callback).
- **Sperr-Niveau (User-Entscheid):** wie Passanten-Tarnung — eigene
  Bewegung gesperrt (speed 0), Spruehen/Sprinten/Alarm-Ausloesen
  gesperrt; Springen, Graben, Inventar offen. Maler-Hook mit
  Captured-Guard (Defence in Depth).

## 15. Skins & Geschlecht (männlich/weiblich)

Die Skins werden von zwei Generatoren erzeugt: `tools/gen_textures.py`
(ohne PIL) für Passanten, Spieler, Maler und die `_f`-Ableitungen;
`tools/render_police_hires.py` (mit Pillow) für `police_skin.png` und
`police_front.png`. `render_police_hires.py` läuft vor `gen_textures.py`,
damit die weibliche Polizei-Variante aus der aktuellen Basis abgeleitet
werden kann.
Weibliche Varianten tragen `_f` im Dateinamen:

- Passanten: `agitator_person_{sad,happy}_f_<1-5>.png` (lange Haare am
  Hinterkopf und kompletten Kopf-Seiten – Zeilen 9..15, Issue #26 –,
  schmale Haarsträhnen am Gesicht, dünne Lippen in nur einer
  Pixelreihe, Rock statt Hose – Beine oben im Rock-Farbton, darunter
  Haut), normale Varianten parallel dazu.
- Spieler: `agitator_core/textures/agitator_player_hoodie_f.png` (Petrol-
  Hoodie, Haar unter der Kapuze).
- Polizei: `agitator_tag/textures/police_skin_f.png` – wird per
  Pixel-Operation aus `police_skin.png` abgeleitet (Haarfarbe, langes Haar,
  Lippen), damit der SVG-Umweg entfällt. Neuer PNG-Reader `read_png` im
  Generator (Filter 0-4, 8-bit RGBA).

**Spielcode:**

- Passant (`agitator_npcs`): Geschlecht 50/50 in `on_activate`
  (`self.female`), Texturliste je nach Geschlecht und Stimmung über
  `texture_list(self, happy)`; fehlen f-Texturen, greift Fallback auf die
  männlichen Listen. Muster-Reihenfolge beim Einsammeln beachten:
  `^agitator_person_sad_f_` **vor** `^agitator_person_sad_` prüfen.
- Polizei: Geschlecht 50/50 in `police.spawn()`, f-Textur per
  `set_properties`.
- Spieler (`agitator_core`): beim ersten Join (Meta `agitator_gender`
  leer) Formspec `agitator:gender` mit Männlich/Weiblich; Wahl landet in
  der Spieler-Meta, Join setzt den Skin je Geschlecht. Helfer
  `agitator.player_gender(player)`. Gefangene behalten ihre
  Passanten-Tarnung (Meta wird trotzdem gesetzt).
- Tarnung (`captured.lua`): weibliche Spieler bekommen weibliche
  Passanten-Skins.

**Spieler-Animation für Beobachter (Issue #32):** `set_local_animation`
(Join-Handler, stehen 0..24, laufen 24..72, Speed 30) animiert nur den
Client des Spielers selbst. Für Beobachter braucht es serverseitiges
`player:set_animation` (wie bei allen NPCs): ein Globalstep in
`agitator_core` (Takt 0,2 s) schaltet zwischen stehen und laufen um und
merkt sich den Zustand pro Spieler. Bewegung wird doppelt erkannt: über
die gemeldete Geschwindigkeit (`get_velocity`, Schwellwert 0,5 Nodes/s)
und über das Positionsdelta seit dem letzten Tick – die Captured-KI
bewegt Gefangene per `set_pos`, das keine Geschwindigkeit meldet; große
Sprünge (Teleport, Spawn) zählen nicht als Laufen.
`agitator.reset_player_anim(player)` setzt nach jedem
`set_properties`-Wechsel – Passanten-Tarnung, Rückverwandlung
(`captured.lua`), Geschlechtswahl – den Zustand auf stehen zurück:
Vermutung (H2 aus der Issue-Analyse) ist, dass der Beobachter-Client
den Szenenknoten dabei neu aufbaut und die Animation verwirft – die
Ingame-Bestätigung im Multiplayer steht noch aus.

**Fallstricke:** Stub `behavior_test.py` hält die Texturliste in
`get_dir_list` hartkodiert – neue Varianten dort ergänzen. `on_activate`
würfelt das Geschlecht jedes Mal neu, Tests setzen `female` erst danach.

## 16. Maler (Symbole werden übertüncht)

Kommt ein Polizist an einem gesprühten Symbol vorbei, ruft er den Maler
(`agitator_tag/src/painter.lua`):

- **Anruf:** Polizist prüft im `on_step` alle 0,5 s
  (`PAINTER_CHECK_INTERVAL`) per `TagAgitator.painter.summon_near(pos)`,
  ob ein Symbol in Rufweite ist (`agitator_tag.painter_call_radius`,
  Default 3 Blöcke) – in jedem Zustand, auch auf der Jagd. Pro Symbol nur
  ein Anruf (`summoned`-Tabelle nach Symbol-Key). Bei erfolgreichem Anruf
  spielt der Polizist `ich_ruf_den_maler` ab (Setting
  `agitator_tag.police_painter_sound`, gleiche Gain/Hörweite-Regeln wie
  die anderen Polizei-Sounds).
- **Maler-Entity** `agitator_tag:painter`: person.b3d mit
  `agitator_painter.png` (weisse Malerkleidung, aus dem Skin-Generator),
  Symbol-Key als Staticdata. Spawnt 18–22 Blöcke entfernt auf freiem Boden
  (Anfahrtsweg ~20 Blöcke) und läuft per `set_pos`-Schritten mit
  Fuss/Kopf-Sonden. Findet er keinen freien Spawnpunkt, wird kein Maler
  erzeugt; der Polizist kann beim nächsten Check erneut rufen. Es gibt
  keinen Spawn direkt am Symbol. **Route per Breitensuche:** `summon_near`
  ruft `find_spawn_pos` mit Route-Präferenz auf. Innerhalb von bis zu 96
  Spawn-Versuchen wird jeder freie Kandidat zusätzlich mit einer BFS über
  begehbare Zellen (`free_spot`, eine Ebene, Rechteck Start↔Ziel +2 Rand,
  max. 80×80 Zellen) geprüft. Der erste Kandidat mit Route wird samt
  Ecken-Wegpunkten im Entity hinterlegt; dieselbe BFS ist über
  `TagAgitator.painter.find_path` sichtbar. Das verwirft freie Spawns ohne
  lokale Route, wenn ein späterer Kandidat eine Route hat – etwa in großen
  H-Innenräumen mit Ausgang außerhalb dieser Box. Hat keiner der 48
  Kandidaten eine Route, bleibt der erste freie Kandidat mit Direktlauf und
  Timeout-Fallback erhalten. Der bisherige Aufruf von `find_spawn_pos` ohne
  Route-Präferenz verwendet weiterhin 24 Versuche und liefert den ersten freien
  Kandidaten.
  Kein Fortschritt über 3 s →
  Route vom aktuellen Standpunkt neu berechnen. (Früher nur ein
  Seitwärtsschritt bei Blockade – Simulation auf den Levelkarten: nur
  ~47–60 % Ankunft vor dem 60-s-Timeout, der Maler blieb unsichtbar an
  der ersten Ecke stehen.)
- **Übertünchen:** Bei Ankunft (horizontaler Abstand < 0,8 Blöcke) steht er
  `agitator_tag.painter_paint_time` (Default **20 s**), dann entfernt er Decal +
  Storage-Eintrag (`graffiti.remove_entry` + `persist`) **und** den
  Level-Score über `agitator.remove_symbol(pos)` (decrementiert
  `agitator.level.symbols` nur, wenn die Position in `counted_symbols`
  enthalten ist und das Level läuft). Nicht zählende `#`-Symbole und zu nah
  gesprühte Symbole senken den Score daher nicht. Danach geht er zum
  ursprünglichen Spawnpunkt zurück und entfernt
  sich dort; nach 60 s (`LEAVE_TIMEOUT`) bricht er den Rückweg ab und
  entfernt sich ebenfalls.
- **Robustheit:** Wurde das Symbol inzwischen anderweitig entfernt
  (z. B. durch `clear_all`), bricht der Maler ohne weitere Aktion ab.
  Festgelaufen → nach 60 s (TIMEOUT) entfernt er das Symbol aus der
  Entfernung und tritt danach den Rückweg an, damit nichts hängen bleibt.

- **Angriff auf den Maler:** Schlaegt ein Spieler den Maler, ruft dieser
  die Polizei: `TagAgitator.police.alarm_at(pos)` setzt alle Patrouillen im
  Umkreis 60 (`ALARM_RADIUS`) in CHASE Richtung Maler-Position (inkl.
  Verfolgungs-Sound). Finden sie dort niemanden, kehren sie nach der
  normalen Suchzeit (+10 s `ALARM_GRACE`) zur Patrouille zurueck.

**Wichtiger Unterschied:** Nur der Maler-Decrement zählt den Score runter.
Die Verhaftung räumt KEINE Symbole mehr weg (früher `remove_nearby` im
Umkreis 30) – ein Symbol verschwindet nur, wenn der Polizist es sieht und
den Maler ruft (Abschnitt 16).

## 17. Symbol-Zählung und Mindestabstand

Genau das Kartenzeichen `#` ist scorefrei (Issue #127).
`agitator_mapgen.is_exterior_wall(level, pos)` rechnet die Position über den
Level-Origin in das Kartenraster um und prüft dieses Zeichen. Die Regel hängt
damit von der Kartenposition ab, nicht vom Node-Namen. `#`-Symbole können
weiterhin gesprüht werden und behalten Decal, Storage, Passanten-Glück,
Maler-Anruf und Gefangenen-Befreiung; sie erzeugen weder einen Eintrag in
`agitator.counted_symbols` noch einen Score-Inkrement und können allein kein
Level gewinnen. `H` bleibt besprühbar und zählt wie bisher. Auch das
Entfernen oder Übermalen eines `#`-Symbols verändert den Score nicht.

Level-Meta `! abstand: <nodes>` (Default 0 = keine Sperre): Ein neu
gesprühtes Symbol außerhalb von `#` zählt **nur** in den Level-Score, wenn
kein bereits GEZAEHLTEN Symbol im Umkreis liegt. Level 1–4 und 6 verwenden
20 Nodes, Level 5 (Stadtpark) 24 Nodes, Level 7 (Plattenbau-Siedlung) 15 Nodes und
Level 8 (Stadion) 25 Nodes (`! abstand` in der jeweiligen
`levels/level<N>.txt`). Der Abstand muss strikt größer als der Eintrag sein;
genau 24, 20, 15 beziehungsweise 25 Nodes werden in den genannten Leveln
abgelehnt.

- **Nur die Zählung** ist betroffen: Decal, Storage, Passanten-Glück,
  Maler-Anruf, Gefangenen-Befreiung funktionieren unverändert auch für
  nicht gezählte Symbole.
- Buchhaltung in `agitator_core`: `agitator.counted_symbols` (Key =
  `pos_to_string` → Position). Gesetzt im `place_graffiti`-Wrapper
  (nach `#`- und Abstandsprüfung), Spieler bekommt bei zu geringem Abstand
  Chat-Feedback „es zählt nicht". Der persistierte Storage-Eintrag enthält
  das tatsächliche Ergebnis als `counted = true/false`. Alte Einträge ohne
  Flag bleiben beim Laden unverändert und werden nicht nachträglich
  hochgezählt.
- `agitator.remove_symbol(pos)`: senkt den Score **nur**, wenn die
  Position gezählt war (setzt `counted_symbols` zurück). Der Maler
  meldet deshalb die Symbol-Position selbst (nicht den Front-Punkt).
- Eine Verhaftung fasst die Liste bewusst NICHT an: Score bleibt, und
  die Zone um die alte Stelle bleibt gesperrt – Neu-Farming derselben
  Stelle nach einem Bust ist damit ausgeschlossen.
- `clear_all` (Levelstart/-reset, auch `/agitator_tag cleargraffiti`)
  leert die Liste **und setzt den Score auf 0** – bliebe der Zähler auf
  dem alten Stand, zählten neu gesprühte Symbole doppelt (Issue #37).

## 17a. Lobby (Plattform vor dem Levelstart)

Singlenode hat keinen Boden: ohne Level fielen Spieler ins Leere. Beim
Serverstart baut `agitator_mapgen.build_lobby()` daher eine 25x25-
Plattform (Kopfsteinpflaster, Rand aus `cobble_trim` + 1 Node Wand).
In der Mitte auf `ground_y + 5` steht die blinkende Leuchtschrift
`agitator_nodes:lobby_banner_on/off` (Issue #83, ABM toggelt alle 0,8 s).
bei `LOBBY_ORIGIN` (-LEVEL_SPACING, 0, 0), also weit abseits der
Level-Inseln (die liegen bei x = 0/300/600/900). WICHTIG: `emerge_area` ist
waehrend des Script-Init verboten („Calling this function during script
init is disallowed", Luanti verwirft den Bau kommentarlos) – der Bau
lief zuerst verdeckt schief und steht jetzt in `register_on_mods_loaded`
+ `minetest.after(0)`. Ablauf:

- `lobby_spawn()` = Plattform-Mitte (+12/+12, y = GROUND_Y + 1).
- `register_on_newplayer`: Spieler auf die Lobby (bei laufendem Level:
  direkt an den Level-Spawn, damit Mid-Game-Joins nicht fallen).
- `register_on_joinplayer`: reicht die Spruehdose nach, wenn sie fehlt
  (gedroppt/despawnt, Issue #45). Ohne laufendes Level wird eine
  gespeicherte Position unterhalb der Lobby-Hoehe auf die Lobby
  gesetzt (Server-Neustart, abgelaufenes Level); bei laufendem Level
  wird eine Position ausserhalb der Level-Area (Lobby, altes Level,
  Voids) auf den Level-Spawn teleportiert, damit Rejoiner nicht vom
  Level abgeschnitten sind (Issue #39).
- Auffangnetz im Globalstep (immer aktiv, Issue #39): jeder Spieler
  unter y = -20 wird zurueckgesetzt – bei laufendem Level auf den
  Level-Spawn, sonst auf die Lobby (Absturz, Rand).
- Der Levelstart (`start_level`) teleportiert wie bisher alle
  Spieler auf den Level-Spawn; die Lobby bleibt stehen (harmlos,
  abseits der Level und fuer den naechsten Neustart wiederverwendet).

## 18. Polizei-Verhalten: Wahrnehmung (Sehen und Hoeren)

Quellen: `mods/agitator_tag/src/detection.lua`, `police.lua`,
`police_perception.lua` (find_visible_player/visible_player/hear_sound,
PR #70), Settings in `config.lua`. Die dort geladenen Werte sind per
Settings aenderbar; zusätzliche Schwellwerte sind lokale Konstanten in
`police.lua` bzw. `police_perception.lua` (siehe Abschnitt 18.3).

### 18.1 Sehen

Die Sichtprüfung aller verbundenen Spieler (`find_visible_player`,
police.lua) läuft pro Patrouille höchstens alle **0,2 s**
(`PERCEPTION_INTERVAL`); das Ergebnis wird bis zur nächsten Prüfung
gecacht. Ein Spieler gilt als GESEHEN, wenn alle drei Pruefungen in
dieser Reihenfolge bestehen:

1. **Distanz:** voller 3D-Abstand (`vector.distance`) zur Position des
   Polizisten <= Sichtweite. Setting `agitator_tag.police_sight_range`
   (Default **15** Nodes).
2. **Sichtkegel (FOV):** der Spieler liegt horizontal im Kegel um die
   Blickrichtung des Polizisten. Setting
   `agitator_tag.police_fov_deg` (Default **140 Grad**, also +/- 70 Grad
   um die Blickrichtung). Yaw-0-Konvention: Blick auf +Z. Steht der
   Spieler direkt im Polizisten, gilt der Kegel als getroffen.
3. **Sichtlinie:** `core.line_of_sight` auf Augenhoehe (Polizist + 1,6
   -> Spieler + 1,6). Solide Nodes dazwischen blockieren die Sicht –
   hinter Waenden/Ecken ist man unsichtbar, egal wie nah.

**Ducken (Sneak):** Haelt der gedachte Spieler Sneak, verkuerzt sich
die effektive Sichtweite um den Faktor
`agitator_tag.police_sneak_range_factor` (Default **0,4**) auf ~6
Nodes. Der Faktor greift VOR der Distanzpruefung; FOV und Sichtlinie
gelten unveraendert.

**Wer ueberhaupt geprueft wird:** nur lebende Spieler (HP > 0).
Gefangene (Passanten-Tarnung, `TagAgitator.captured.is_captured`)
werden von der Polizei bewusst ignoriert – sie ist fuer geschnappte
Spieler "blind". Von allen sichtbaren Spielern waehlt der Polizist den
naechsten als Ziel.

### 18.2 Hoeren

Der KI-Hoerradius ist **unabhaengig** von der Lautstaerke-Reichweite
der Sounds (`max_hear_distance = 25` betrifft nur, wie weit SPIELER
die Polizeirufe hoeren – nicht, was die Polizei hoert).

- **Radius:** `agitator_tag.police_hearing_radius` (Default **12**
  Nodes) um die Schallquelle, geprueft mit
  `minetest.get_objects_inside_radius`.
- **Ausloeser:** das Schuetteln der Spruehdose. `graffiti.lua` ruft
  beim Start der Schuettelphase `TagAgitator.police.hear_sound(pos)`
  (nur wenn ein shake_sound existiert). Das Spruehen selbst (Zischen)
  loest aktuell KEINE Hoer-Reaktion aus.
- **Reaktion:** Polizisten im Zustand PATROL oder RETURN drehen sich
  fuer `HEAR_TURN_TIME` (**3,0 s**) zur Schallquelle (`look_target`;
  hat in `face_towards` Vorrang vor der Laufrichtung). Sie gehen der
  Quelle NICHT hinterher – Hoeren erzeugt nur Aufmerksamkeit, keinen
  Zustandswechsel. In SUSPICIOUS/CHASE hat Hoeren keinen Effekt (der
  Polizist konzentriert sich auf sein Sichtziel).

### 18.3 Zustandsmaschine und Zeitwerte

`PATROL -> SUSPICIOUS -> CHASE -> RETURN -> PATROL`.
Die Schwellwerte der Zustandsmaschine sind lokale Konstanten in
`police.lua`; Bewegungs-Konstanten (TURN_SPEED, Detour) liegen in
`police_move.lua` (PR #69), Wahrnehmungs-Konstanten (PERCEPTION_INTERVAL,
HEAR_TURN_TIME) in `police_perception.lua` (PR #70):

- **Weg-Algorithmus:** Sonden in der Koerper-Basiszelle wie bei den
  Passanten (`floor(pos.y + 0.6)`, Ruhehoehe 0,5) – mit der alten
  `+0.1`-Sonde wirkte jede Bordsteinstufe wie eine Wand (Hauptursache
  fuer Festhaenger). Bei Hindernissen wird seitlich ausgewichen
  (Rechts-hand-Regel, max. drei 90-Grad-Drehungen); klemmt es
  mehrfach hintereinander (Cooldown 1,5 s), wechselt die
  Ausweichseite. Wie die Passanten zielt der Polizist bei Blockade
  auf einen seitlichen Umgehungspunkt (Tangente, 4 Nodes, max. 3 s
  `DETOUR_MAX_TIME`) statt jeden Schritt neu aufs Original-Ziel –
  das verhindert Pendeln an laengeren Waenden. In der Verfolgung
  gibt er zusaetzlich auf, wenn er 1,0 s feststeckt und den Spieler
  nicht sieht.

- **PATROL** (Tempo `current_patrol_speed(self)` — Level-Meta `! polizei_tempo`
  am Cop (Issue #91), sonst Config `police_patrol_speed`, Default 2,0):
  Wegpunkte der
  BFS-Patrouillenroute (`agitator_mapgen.patrol_route`). Spieler
  gesehen -> SUSPICIOUS (HUD-Alarm gelb "Verdacht", Verdachts-Ruf).
  Festhaengen: nach 1,0 s Stuck-Timer wird der Wegpunkt uebersprungen
  (z. B. an Laternen).
- **SUSPICIOUS** (steht, dreht sich zum Spieler): sieht er den Spieler
  zusammenhaengend **1,5 s** (`SUSPICION_TIME`) -> CHASE (HUD rot
  "Verfolgung!", Verfolgungs-Ruf). Sichtkontakt weg fuer **2,0 s**
  (`SUSPICION_LOST_TIME`) -> zurueck zu PATROL.
- **CHASE** (Tempo `police_chase_speed`, Default 3,5): jagt die
  zuletzt gesehene Position. Verhaftung bei Abstand < 1,5
  (`ARREST_DIST`): Spieler wird auf 5 HP gesetzt, zum Spawn teleportiert
  und in den Gefangenzustand ueberfuehrt (`captured.start`, Abschnitt 14);
  Symbole bleiben unberuehrt – entfernt werden sie nur durch den
  Maler-Anruf (Abschnitt 16). Danach RETURN. Bei Distanz > **20**
  (`CHASE_GIVE_UP_DIST`) geht er
  direkt zu PATROL über. Nach **5,0 s** ohne Sichtkontakt
  (`CHASE_LOST_TIME`) wird zunächst Verstärkung gerufen und
  `lost_timer = -ALARM_GRACE` gesetzt; die Suche geht weiter. Nur wenn
  kein Ruf ausgelöst wird (z. B. wegen des Cooldowns), endet die Suche
  an dieser Abbruchbedingung mit PATROL. Zum Vergleich: sprintende
  Spieler sind mit 1,6x schneller – man kann eine Verfolgung auslaufen.
- **Verstaekkungsruf** (bei Aufgabe nach Sicht-Verlust): verliert ein
  Verfolger den Spieler aus den Augen, ruft er
  `call_reinforcements(last_known)` – Patrouillen im
  `police_reinforce_radius` (Default **30**) brechen auf (CHASE,
  `last_known` = letzte bekannte Spielerposition,
  `lost_timer = -ALARM_GRACE` = suchen dort ca. 15 s) und der Rufer
  selbst sucht weiter. Verfolger mit Sichtkontakt werden nicht
  umgeleitet. Der Rufer selbst ist vom Ruf ausgeschlossen (er
  sucht mit der echten letzten Position weiter). Sind keine ANDEREN
  Patrouillen im Ruf-Radius, eskaliert der Ruf auf den Alarm-Radius
  (60) – sonst kam trotz Sound/Chat nie Verstärkung an (Test
  2026-12-18). Die Gerufenen bekommen je einen eigenen Suchpunkt
  im Umkreis `police_reinforce_spread` (Default **10**, Winkel
  gleichmaessig ueber den Index verteilt, Abstand zufaellig), damit
  sie sich nicht auf einem Punkt sammeln, sondern verstreut anreisen
  und von dort suchen; 0 = alle zur exakten Position. Dazu Ruf-Sound
  (`police_call_sound`, Default
  `ich_rufe_meine_kollegen`) und Chat-Hinweis an den Fluechtling
  ("Der Polizist ruft nach Verstaerkung!"). Cooldown pro Patrouille:
  `police_call_cooldown` (Default 15 s, in `on_step` runtergezaehlt).
  `alarm_at` (Maler-Angriff, Radius 60) nutzt dieselbe Funktion mit
  spread 0 – dort soll sich die Polizei gebuendelt an der Quelle
  sammeln.
- **Suche am Suchpunkt:** hat ein Suchender (CHASE ohne Sichtkontakt)
  die letzte bekannte Position bis auf 2 Nodes erreicht
  (`SEARCH_STAND_DIST`), schlaendert er aktiv in kleinen Schleifen um
  den Punkt: zufaellige Suchziele im Umkreis `SEARCH_WANDER_RADIUS`
  (4 Nodes), alle `SEARCH_REPICK_TIME` (3 s) oder bei Ziel erreicht /
  Festhaengen neu gewaehlt, im Patrouillentempo. Erreicht `lost_timer`
  erneut `CHASE_LOST_TIME`, werden die Abbruchbedingungen erneut
  geprueft: Bei abgelaufenem Cooldown kann ein weiterer Ruf mit Reset
  auf `-ALARM_GRACE` erfolgen; andernfalls geht er zu PATROL über. Ohne
  dieses Verhalten stand er am Suchpunkt mit Laufanimation, bis der
  Timer abliel; reines Kopf-Drehen lasse er weiterhin wie ein Standbild
  wirken.
- **RETURN:** Rueckweg zum naechsten Wegpunkt (Patrol-Tempo), dort
  PATROL. Waehrend RETURN gilt die volle Sichtpruefung – ein Polizist
  auf dem Rueckweg kann erneut Verdacht schoepfen.
- **Maler-Anruf** (alle Zustaende, geprueft alle 0,5 s) und die
  Uebertuenchung sind in Abschnitt 16 beschrieben; der Angriff auf den
  Maler (alarm_at, alle Patrouillen im Umkreis 60 brechen auf) steht
  ebenfalls dort.
- **Festnahme-Alarm:** ab der Verhaftung zeigt der HUD-Alarm blau
  "Getarnt" (Key "npc", `hud.npc_alarm`, Rejoin macht das in
  `captured.reapply` nach); nach der Freilassung zurueck auf "Sicher"
  (Key "sicher", `hud.reset_alarm`). Der rote, pulsierende
  Verfolgungs-Alarm („Verfolgung!", Key "verfolgung") bleibt sonst
  haengen.
- **Geteilte Verfolgungs-Buchhaltung (PR #64):** `chase_begin`/
  `chase_end`/`is_chased` (oeffentlich in `police.lua`) zaehlen auf
  der gemeinsamen `chasers`-Registry alle jagenden Patrouillen — NPCs
  UND Spieler-Cops (Cop-KI, Abschnitt 14.1). Ein Alarm-Reset erfolgt
  erst, wenn die letzte jagende Patrouille aufgegeben hat; die Cop-KI
  resetet ueber `cop_reset_victim_alarm` nur mit diesem Guard. `chase_end`
  löscht den Namen bei null verbleibenden Verfolgern, statt einen
  Null-Eintrag in der Registry zu behalten.
- **Atomarer Level-Reset (PR #64):** `reset_chases()` leert die
  Registry, setzt die Alarme zurueck UND ruft
  `captured.reset_cop_chases()` auf — noetig, weil `start_level()`
  synchron resetet, `release_all()` aber erst im asynchronen
  Build-Callback laeuft; ohne den Abgleich jagte ein Spieler-Cop im
  Fenster ohne Registry-Eintrag und bei "Sicher"-Alarm weiter.

### 18.4 Einstellungen im Ueberblick

| Setting / Konstante | Default | Bedeutung |
| --- | --- | --- |
| `agitator_tag.police_sight_range` | 15 | Sichtweite in Nodes |
| `agitator_tag.police_sneak_range_factor` | 0,4 | Sichtweite-Faktor bei Sneak (~6 Nodes) |
| `agitator_tag.police_fov_deg` | 140 | horizontaler Sichtkegel |
| `agitator_tag.police_hearing_radius` | 12 | Hoerradius fuer Dosen-Schuetteln |
| `police_patrol_speed` | 2,0 | Patrouillen-Tempo (Nodes/s); pro Level via `! polizei_tempo` ueberschreibbar (Issue #91) |
| `police_chase_speed` | 3,5 | Verfolgungs-Tempo |
| `SUSPICION_TIME` | 1,5 s | Sichtdauer bis zur Verfolgung |
| `SUSPICION_LOST_TIME` | 2,0 s | Sicht-Verlust bis Patrouille weitergeht |
| `CHASE_LOST_TIME` | 5,0 s | Sicht-Verlust bis zum ersten Ruf beziehungsweise zur erneuten Abbruchprüfung |
| `CHASE_GIVE_UP_DIST` | 20 | Distanz, ab der die Jagd aufgegeben wird |
| `agitator_tag.police_reinforce_radius` | 30 | Verstaekkungsruf: Radius, in dem Kollegen aufbrechen |
| `agitator_tag.police_call_cooldown` | 15 s | Verstaekkungsruf: Cooldown pro Patrouille |
| `agitator_tag.police_call_sound` | ich_rufe_meine_kollegen | Ruf-Sound bei Sicht-Verlust |
| `ARREST_DIST` | 1,5 | Verhaftungs-Abstand |
| `max_hear_distance` (Rufe) | 25 | wie weit SPIELER Polizeirufe hoeren |

### 18.5 Alarm-HUD und Info-Zeile (Issue #86, Bugfix PR #93)

Die Alarm-Anzeige ist seit Issue #86 **Icon + Kurzztext unten links** statt
Textzeile oben links (die von Chat-Nachrichten ueberlaufen wurde):

| Key (`hud.set_alarm(player, key)`) | Label | Farbe | Icon (SVG-Quelle + PNG-Export in `textures/`) |
| --- | --- | --- | --- |
| `sicher` | "Sicher" | gruen 0x55ff55 | `agitator_hud_sicher.png` (Schild) |
| `verdacht` | "Verdacht" | gelb 0xffaa00 | `agitator_hud_verdacht.png` (Auge) |
| `verfolgung` | "Verfolgung!" | rot 0xff5555 | `agitator_hud_verfolgung_1/2.png` (Ausrufezeichen, 2 Puls-Frames) |
| `cop` | "Cop-Modus" | blau 0x66aaff | `agitator_hud_cop.png` (Polizeimuetze) |
| `npc` | "Getarnt" | blau 0x5599ff | `agitator_hud_npc.png` (Sturmhaube) |

- **Position:** Icon 32x32 bei `position {x=0, y=1}`, `alignment {x=1, y=-1}`
  (linke Unterkante verankert, waechst nach rechts/oben — Semantik aus
  `lua_api.md` verifiziert); Label rechts daneben, vertikal zentriert.
  Unbekannte Keys sind ein No-op. `hud.reset_alarm` = Key `sicher`,
  `hud.npc_alarm` = Key `npc`.
- **Puls:** Die Verfolgungs-Anzeige wechselt alle 0,5 s zwischen den zwei
  Frames (Globalstep `pulse_step`, mit `enable_hud`-Guard; ueber
  `TagAgitator.hud.pulse_step` direkt testbar). `set_alarm` laesst das Icon
  bei unveraendertem Key unangetastet, damit der Puls nicht zurueckgesetzt
  wird.
- **Capture-Invariante (Bugfix PR #93, User-Screenshot):** Waehrend einer
  Capture zeigt der Alarm immer den Capture-Zustand. Zwei Maßnahmen:
  der Wahrnehmungs-Cache (`police_perception.visible_player`) validiert
  `is_captured` am gecachten Player erneut (sonst ueberschrieb ein Cop den
  Alarm bis zu PERCEPTION_INTERVAL = 0,2 s lang mit "Verdacht"), und der
  Capture-Globalstep bestaetigt den Modus-Alarm alle CHECK_INTERVAL = 0,5 s
  periodisch (selbstheilend gegen jeden ueberschreibenden Schreiber).
- **Info-Zeile (`agitator_core/hud.lua`):** Dose-/Uhr-Icon (24x24) plus
  Zahlen (Symbole n/m, Zeit M:SS, Level N) in festen Slots ueber der
  Alarm-Zeile; `ensure_info_hud`/`update_hud`/`clear_hud` ueber
  `agitator.core_hud`. Zahlen sind sprachneutral, nur das Level-Label
  wird uebersetzt.
- **Icons:** SVG-Quellen + PNG-Exporte aus einer gemeinsamen Shape-Liste,
  Generator `tools/make_hud_icons.py` (ohne PIL, `write_png` aus
  `gen_textures.py`; Byte-Reproduzierbarkeit in `test_generators.py`).
  Luanti-HUD-Bilder brauchen PNG — SVG nur als bearbeitbare Quelle.

## 19. Mehrsprachigkeit (i18n)

Englisch ist die Quellsprache (ContentDB-Policy): alle Spieler-sichtbaren
Strings stehen auf Englisch im Code und werden mit `S()` aus
`minetest.get_translator("<modname>")` gewrappt. Deutsch liegt als
Uebersetzung im jeweiligen Mod-Ordner: `locale/<modname>.de.tr`
(Format `english=deutsch`, **ohne** Leerzeichen um das `=`, Kommentare
mit `#`, dynamische Teile als `@1`-Platzhalter im Key – Luanti teilt
am ersten `=` und verlangt exakte Keys). Eine `.en.tr` existiert nicht:
Englisch ist der Client-Fallback und braucht keine Datei. Log-/Debug-
Ausgaben (`[agitator_tag] ...`, `log()`) sind absichtlich nicht
uebersetzt.

**Warum die de.tr?** Der Server schickt dem Client nur `.tr`-Dateien
seiner Sprache; ohne de.tr wuerde ein Deutsch-Client direkt die
englischen Quelltexte sehen. Die de.tr macht Deutsch explizit. Der
Behavior-Test prueft: de.tr existiert mit Textdomain-Zeile, jeder
S()-String hat einen de.tr-Key und jeder de.tr-Key wird im Code benutzt.

**Formspec-Regel:** `label[]`-Elemente werden vom Client **nicht**
uebersetzt (guiFormSpecMenu `parseLabel` ruft `translate_string` nicht
auf; nur `button`, `checkbox`, `dropdown` tun es). Formspec-Texte
werden deshalb server-seitig in der gemeldeten Client-Sprache
uebersetzt: `fs_text(name, S(...))` ruft
`minetest.get_translated_string(agitator.client_lang(name), ...)`
(gender- und Level-Formspec). Und: ein `S()`-Ergebnis niemals nochmal
in `S()` stecken (z. B. ueber Variable) - verschachteltes Markup wirft
`Ignoring escape sequence 'T...' in translation` und bricht die
Anzeige. HUD-`text`-Felder uebersetzt der Client selbst
(`unescape_translate` in hud.cpp), dort ist Markup okay.

**Pflicht:** Jede `.tr`-Datei beginnt mit der Zeile
`# textdomain: <modname>`. Ohne sie landen alle Eintraege unter
leerer Textdomain, waehrend `S()` unter `<modname>|<String>` sucht –
nichts wird gefunden und der Client zeigt (Fehl-)Fallback, sprich
englischen Quelltext.

**Verboten:** `S("..."):format(...)` und `%d`/`%s` in S-Strings.
`string.format` nach `S()` ersetzt die Platzhalter schon serverseitig,
der Client sucht dann mit Zahlen statt Template im Woerterbuch und
findet nichts. Dynamische Teile immer als `S("... @1 ...", arg)`
uebergeben (Args aufsteigend `@1..@n` ohne Luecken, exakt so viele
Args wie Platzhalter); Zahlenformatierung (`%02d`, `%.0f`) serverseitig
per `string.format` als Argument. HUD-/Formspec-Texte uebersetzt der
Client ebenfalls (Markup wird dort interpretiert).

Mods mit Textdomain: `agitator_core`, `agitator_nodes`,
`agitator_tag` (eine Textdomain pro Mod, auch ueber die
`src/*.lua`-Dateien hinweg). `agitator_mapgen` und `agitator_npcs`
haben keine Spieler-Texte (nur Logs) und daher keine Locale-Datei.

Regeln (Checkliste):
12. Neuer Spieler-Text? → String auf Deutsch in `S("...")` fassen und
    den **exakten** Key in die `.en.tr` des Mods eintragen; dynamische
    Teile als `@1`-Argument (`S("... @1", x)`) statt
    String-Konkatenation. Der Behavior-Test prueft beide Richtungen
    (S-String ohne Key und Key ohne Nutzung schlagen fehl); lange
    Literale darf der Test nur als `S("a" .. "b")`-Verkettung
    zusammenfuehren – im Zweifel einzeilig schreiben.
13. Formspec-/HUD-Texte genauso; `minetest.colorize` um `S(...)` ist
    ok (Konkatenation), aber keine Saetze in Teile zerschneiden.
14. `.tr`-Datei beginnt mit `# textdomain: <modname>`; keine
    `%-Platzhalter` in S-Strings (der Behavior-Test prueft beides).
