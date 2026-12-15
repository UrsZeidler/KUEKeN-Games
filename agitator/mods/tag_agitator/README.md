# Tag-Agitator

Minetest/Luanti-Mod (5.8+): Du bist ein Untergrund-Agitator. Sprühe
regimekritische Symbole an Wände – während Polizei-Patrouillen mit
Sichtkegeln durch das Gebiet streifen und dich bei Entdeckung jagen.

## Installation

1. Ordner `tag_agitator` in das `mods`-Verzeichnis von Minetest kopieren
   (bzw. in `worldmods` für eine einzelne Welt).
2. Welt/Server starten – der Mod lädt auch ohne den `default`-Mod
   (`optional_depends = default`).
3. Sprühdose per Chat erhalten: `/giveme tag_agitator:spray_can`.
4. Patrouille (Server-Privileg) spawnen: `/tag_agitator spawn <x> <y> <z>`.

Fehlt `textures/symbol_100mm.png`, stürzt der Mod nicht ab: Es wird eine
Warnung geloggt und eine einfarbige Fallback-Textur verwendet.

## Spielweise

Technische Details und gesammelte Fallstricke (B3D-Format, Rotationen, Sounds,
Werkzeuge): [../../docs/TECHNISCHES_SPEC.md](../../docs/TECHNISCHES_SPEC.md).

- Die Sprühdose auf eine Wand, den Boden oder die Decke anwenden: Zuerst wird die Dose
  geschüttelt (`shake_can.ogg`, 10 s Standard – sprühen ist vorher nicht bereit, die Hand
  wackelt mit), dann steht der Spieler 3 Sekunden (Standard) still und sprüht
  (`spray_hiss.ogg`) – Aufenthaltsdauer ist Risiko.
  Schaden bricht den Sprühvorgang ab.
- Patrouillen sehen im 90°-Sichtkegel bis 15 Nodes weit (Sichtlinie auf
  Augenhöhe). Erst Verdacht (GELB), nach 1,5 s Verfolgung (ROT). Das
  Dosenschütteln ist zu hören: Patrouillen im Umkreis von 12 Nodes (Standard)
  drehen sich in die Richtung des Sprühers.
- Bewegung: Der Weg vor der Patrouille wird geprüft. Ein überspringbares
  1-Node-Hindernis wird übersprungen, bei einer Wand weicht sie immer nach
  rechts aus, Wasser (und andere Flüssigkeiten) meidet sie.
- Der Polizist ist ein animiertes B3D-Modell (`models/police.b3d`,
  Minecraft-Skin-Layout): Idle-Animation wenn er steht und sucht,
  Gehzyklus beim Patrouillieren (schneller bei Verfolgung).
- Bei Festnahme: Teleport zum Spawn, HP auf 5, Graffiti im Umkreis von
  30 Nodes werden entfernt.
- Graffiti bleiben über Serverneustarts erhalten (`mod_storage`).

## Settings

| Setting | Typ | Default | Bedeutung |
|---|---|---|---|
| `tag_agitator.police_sight_range` | int | 15 | Max. Sichtweite in Nodes |
| `tag_agitator.police_fov_deg` | int | 90 | Voller Sichtkegel-Winkel in Grad |
| `tag_agitator.police_patrol_speed` | float | 2.0 | Nodes/s beim Patrouillieren |
| `tag_agitator.police_chase_speed` | float | 3.5 | Nodes/s beim Verfolgen |
| `tag_agitator.spray_duration` | float | 3.0 | Sekunden Sprühzeit (Risiko) |
| `tag_agitator.spray_shake_duration` | float | 10.0 | Sekunden Schütteln vor dem Sprühen |
| `tag_agitator.spray_shake_sound` | string | "shake_can" | Sound beim Schütteln (Name ohne `.ogg`, leer = aus) |
| `tag_agitator.spray_sound` | string | "spray_hiss" | Sound beim Sprühen (Name ohne `.ogg`, leer = aus) |
| `tag_agitator.spray_cooldown` | float | 1.0 | Abklingzeit zwischen Sprühvorgängen |
| `tag_agitator.enable_hud` | bool | true | HUD-Anzeige (Alarm-Level, Fortschritt) |
| `tag_agitator.debug` | bool | false | Zeichnet Sichtkegel-Ränder als Partikel und schaltet die Bewegungs-Diagnose-Logs ein (Zustandsübergänge, Passanten-Blockaden) |
| `tag_agitator.spawn_pos` | string | "0,10,0" | Teleport-Ziel nach Verhaftung, `"x,y,z"` |
| `tag_agitator.police_suspicion_sound` | string | "was_ist_da,sie_da_stehen_bleiben" | Sounds bei SUSPICIOUS, kommagetrennt – einer wird zufällig gespielt (Namen ohne `.ogg`, leer = aus) |
| `tag_agitator.police_chase_sound` | string | "halt_stehen_bleiben,wir_kriegen_dich,ich_rufe_meine_kollegen" | Sounds bei CHASE, kommagetrennt – einer wird zufällig gespielt |
| `tag_agitator.police_punch_sound` | string | "wiederstand_staatsgewalt" | Sounds wenn ein Spieler eine Patrouille schlägt, kommagetrennt |
| `tag_agitator.police_hearing_radius` | int | 12 | Radius (Nodes) in dem Patrouillen das Dosenschütteln hören (0 = aus) |
| `tag_agitator.police_sound_gain` | float | 1.0 | Lautstärke der Patrouillen-Sounds |
| `tag_agitator.patrol_rect_size` | int | 10 | Kantenlänge (Nodes) des Wegpunkte-Rechtecks bei `/tag_agitator spawn` |

## Sounds

Patrouillen spielen beim Übergang zu SUSPICIOUS (`was_ist_da`) und CHASE
(`halt_stehen_bleiben`) einen Sound. Luanti unterstützt **nur Ogg Vorbis**
(`sounds/*.ogg`), MP3 wird ignoriert – die Quelldateien liegen als MP3 im
Ordner `sounds/` und müssen für den Mod nicht mitgeliefert werden:

```
ffmpeg -i sound/name.mp3 -ac 1 -c:a libvorbis -q:a 4 sounds/name.ogg
```

Fehlt die `.ogg`-Datei, schreibt der Mod beim Start eine Warnung und
überspringt den Sound.

## Commands

| Command | Privileg | Wirkung |
|---|---|---|
| `/tag_agitator spawn <x> <y> <z>` | server | Spawnt Patrouille mit Wegpunkt `<pos> + (10,0,0)` |
| `/tag_agitator cleargraffiti` | server | Entfernt alle Graffiti weltweit |
| `/tag_agitator reload` | server | Lädt die Settings neu |
| `/tag_agitator debug` | server | Schaltet den Debug-Partikelmodus um |

## Fehlersuche

Der Mod schreibt Diagnose-Ausgaben in die Logdatei (`debug.txt`):

- `[tag_agitator] Patrouille gespawnt bei ... (visual=...)` – wurde die Patrouille erzeugt?
  `visual=mesh` heißt, `models/police.b3d` wurde gefunden (sonst `visual=sprite`).
- `[tag_agitator] Patrouille aktiviert bei ... (visual=..., modell=..., texturen=...)` –
  die Entity wurde auf dem Server aktiviert.
- Nur mit aktiviertem Debug-Modus (`/tag_agitator debug`): Zustandsübergänge
  `[tag_agitator] Patrouille <pos>: A -> B`
  (PATROL → SUSPICIOUS → CHASE → ARREST → RETURN), Passanten-Blockaden
  (`Passant blockiert bei ...`) und Feststecker (`Passant bewegt sich nicht
  bei ...`). Im Normalbetrieb bleiben die Ereignis-Logs (Spawn, Verhaftung,
  Maler) und Warnungen – die Bewegungs-Diagnose ist abgeschaltet.
- Mit aktiviertem Debug-Modus (`/tag_agitator debug`) zusätzlich alle 5 Sekunden:
  `[tag_agitator] Status: state=... pos=... ziel=... distanz=...`.

Bleibt der Polizist unsichtbar, obwohl der Server ihn aktiviert hat, im
Client-Log nach `Could not load mesh` oder `Invalid vertex index` suchen –
das Laden von Modellen passiert clientseitig und wird dort geloggt.

## Tests

```bash
lua tests/detection.lua   # Exit-Code 0 bei Erfolg
```

Das Skript ist eigenständig ausführbar und stubbt die Minetest-Umgebung;
geprüft werden `in_fov` (0°/45°-Rand/89°/90°/180°), `distance`,
`has_line_of_sight` (freie Sicht, Wand, identische Position) und `can_see`.

## Architektur

- `init.lua` – Einstiegspunkt, Lade-Reihenfolge, Persistenz-Hooks
- `src/config.lua` – Settings nach `TagAgitator.config` (inkl. `reload`)
- `src/detection.lua` – FOV, Sichtlinie, `can_see`
- `src/police.lua` – Entity `tag_agitator:police`, Zustandsmaschine, Festnahme
- `src/graffiti.lua` – Sprühdose, Decal-Entity, Storage, Anti-Spam
- `src/hud.lua` – Alarm-Statuszeile und Sprüh-Fortschrittsbalken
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
jeweilige PNG erzeugen und die Platzhalter ersetzen.

Polizistinnen tragen `police_skin_f.png`; die Variante wird von
`python3 tools/gen_textures.py` (aus `agitator/`) per Pixel-Operation aus
`police_skin.png` abgeleitet. Beim Spawn wird das Geschlecht 50/50 gewürfelt.
