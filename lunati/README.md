# Lunati

Minetest/Luanti-Mod (5.8+): Du bist ein Untergrund-Agitator. Sprühe
regimekritische Symbole an Wände – während Polizei-Patrouillen mit
Sichtkegeln durch das Gebiet streifen und dich bei Entdeckung jagen.

## Installation

1. Ordner `lunati` in das `mods`-Verzeichnis von Minetest kopieren
   (bzw. in `worldmods` für eine einzelne Welt).
2. Welt/Server starten – der Mod lädt auch ohne den `default`-Mod
   (`optional_depends = default`).
3. Sprühdose per Chat erhalten: `/giveme lunati:spray_can`.
4. Patrouille (Server-Privileg) spawnen: `/lunati spawn <x> <y> <z>`.

Fehlt `textures/symbol_100mm.png`, stürzt der Mod nicht ab: Es wird eine
Warnung geloggt und eine einfarbige Fallback-Textur verwendet.

## Spielweise

- Die Sprühdose auf eine Wand anwenden: Der Spieler steht 3 Sekunden
  (Standard) still – Aufenthaltsdauer ist Risiko. Schaden bricht den
  Sprühvorgang ab.
- Patrouillen sehen im 90°-Sichtkegel bis 15 Nodes weit (Sichtlinie auf
  Augenhöhe). Erst Verdacht (GELB), nach 1,5 s Verfolgung (ROT).
- Bei Festnahme: Teleport zum Spawn, HP auf 5, Graffiti im Umkreis von
  30 Nodes werden entfernt.
- Graffiti bleiben über Serverneustarts erhalten (`mod_storage`).

## Settings

| Setting | Typ | Default | Bedeutung |
|---|---|---|---|
| `lunati.police_sight_range` | int | 15 | Max. Sichtweite in Nodes |
| `lunati.police_fov_deg` | int | 90 | Voller Sichtkegel-Winkel in Grad |
| `lunati.police_patrol_speed` | float | 2.0 | Nodes/s beim Patrouillieren |
| `lunati.police_chase_speed` | float | 3.5 | Nodes/s beim Verfolgen |
| `lunati.spray_duration` | float | 3.0 | Sekunden Sprühzeit (Risiko) |
| `lunati.spray_cooldown` | float | 1.0 | Abklingzeit zwischen Sprühvorgängen |
| `lunati.enable_hud` | bool | true | HUD-Anzeige (Alarm-Level, Fortschritt) |
| `lunati.debug` | bool | false | Zeichnet Sichtkegel-Ränder als Partikel |
| `lunati.spawn_pos` | string | "0,10,0" | Teleport-Ziel nach Verhaftung, `"x,y,z"` |
| `lunati.police_suspicion_sound` | string | "was-ist-da" | Sound bei SUSPICIOUS (Name ohne `.ogg`, leer = aus) |
| `lunati.police_chase_sound` | string | "halt-stehenbleiben" | Sound bei CHASE (Name ohne `.ogg`, leer = aus) |
| `lunati.police_sound_gain` | float | 1.0 | Lautstärke der Patrouillen-Sounds |
| `lunati.patrol_rect_size` | int | 10 | Kantenlänge (Nodes) des Wegpunkte-Rechtecks bei `/lunati spawn` |

## Sounds

Patrouillen spielen beim Übergang zu SUSPICIOUS (`was-ist-da`) und CHASE
(`halt-stehenbleiben`) einen Sound. Luanti unterstützt **nur Ogg Vorbis**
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
| `/lunati spawn <x> <y> <z>` | server | Spawnt Patrouille mit Wegpunkt `<pos> + (10,0,0)` |
| `/lunati cleargraffiti` | server | Entfernt alle Graffiti weltweit |
| `/lunati reload` | server | Lädt die Settings neu |
| `/lunati debug` | server | Schaltet den Debug-Partikelmodus um |

## Fehlersuche

Der Mod schreibt Diagnose-Ausgaben in die Logdatei (`debug.txt`):

- `[lunati] Patrouille gespawnt bei ... (visual=...)` – wurde die Patrouille erzeugt?
  `visual=mesh` heißt, `models/police.obj` wurde gefunden (sonst `visual=sprite`).
- `[lunati] Patrouille aktiviert bei ... (visual=..., modell=..., texturen=...)` –
  die Entity wurde auf dem Server aktiviert.
- `[lunati] Patrouille <pos>: A -> B` – Zustandsübergänge
  (PATROL → SUSPICIOUS → CHASE → ARREST → RETURN).
- Mit aktiviertem Debug-Modus (`/lunati debug`) zusätzlich alle 5 Sekunden:
  `[lunati] Status: state=... pos=... ziel=... distanz=...`.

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
- `src/config.lua` – Settings nach `Lunati.config` (inkl. `reload`)
- `src/detection.lua` – FOV, Sichtlinie, `can_see`
- `src/police.lua` – Entity `lunati:police`, Zustandsmaschine, Festnahme
- `src/graffiti.lua` – Sprühdose, Decal-Entity, Storage, Anti-Spam
- `src/hud.lua` – Alarm-Statuszeile und Sprüh-Fortschrittsbalken
- `src/commands.lua` – `/lunati`-Subcommands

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
