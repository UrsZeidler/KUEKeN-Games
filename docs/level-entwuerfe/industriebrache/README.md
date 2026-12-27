# Industriebrache – 128×128-Entwurf und produktive Vorlage

Die freigegebene Industriebrache ist jetzt als **Level 1 produktiv
integriert**. Dieses Verzeichnis hält die besprochene Draufsicht und eine
TXT-Kopie fest. Maßgeblich sind der produktive Generator
`tools/gen_industriebrache.py` und die Datei
`mods/agitator_mapgen/levels/level1.txt`; beide TXT-Fassungen sind
byteidentisch.

## Draufsicht

![Generierte Draufsicht des Industriebrachen-Levels](industriebrache_128.png)

Die Vorschau wird direkt aus dem produktiven Generator erzeugt. Der
Schornstein hat einen Schaft mit Radius 3 und einen Kranz mit Radius 4.
In der TXT-Datei steht nur ein `R` in der Mitte des 9×9-Betonpads; der
Mapgen-Builder erzeugt daraus Schaft, Band und Kranz.

## Dateien

- `industriebrache_128.txt` – byteidentische Kopie des produktiven Level 1
  einschließlich `! skin: industrie`.
- `industriebrache_128.png` – farbige Draufsicht mit Markern und Legende.
- `gen_industriebrache.py` – schlanker Preview-Renderer; Kartenlogik und
  Validierung kommen aus `tools/gen_industriebrache.py`.

## Legende

| Zeichen | Bedeutung |
|---|---|
| `#` | Unzerstörbare Backstein-Perimetermauer |
| `-` | Asphaltstraße und Patrouillenroute |
| `.` | Betonplatten, auch Schornsteinpad |
| `,` | Schotterhof |
| `G` | Kleine Grünfläche |
| `F` | Solide Fabrikhalle mit Sheddach |
| `S` | Hallentor als Sprühziel, genau drei Ziele |
| `P` | Spieler-Spawn |
| `C` | Cop-Spawn, genau drei Marker |
| `N` | Passanten-Spawn, genau sechs Marker |
| `L` | Laterne, genau acht Marker |
| `R` | Auslöser für den runden Schornstein |

## Meta

| Parameter | Wert |
|---|---:|
| `zeit` | 480 |
| `symbole` | 3 |
| `cops` | 3 |
| `passanten` | 6 |
| `abstand` | 20 |
| `spieler_min` | 1 |
| `spieler_max` | 4 |
| `tageszeit` | 0.5 |
| `polizei_tempo` | 1.8 |
| `skin` | industrie |

## Marker-Koordinaten

Alle Koordinaten sind nullbasiert als `(x, z)` von oben links.

- `P`: `(64,104)`
- `R`: `(64,20)`; Betonpad von `(60,16)` bis `(68,24)`
- `S`: `(64,74)`, `(22,60)`, `(80,47)`
- `C`: `(29,20)`, `(98,20)`, `(84,110)`
- `N`: `(40,40)`, `(88,40)`, `(40,80)`, `(88,80)`, `(45,110)`, `(64,92)`

## Umsetzung und Validierung

Die zentrale Fabrikhalle ist 10 Nodes hoch, West- und Ostwerk sind 8 Nodes
hoch. Alle Hallen haben eine durchgehende Dachplatte und Dachstaffeln. Der
Schornstein besitzt 16 Nodes Schaft, ein dunkles Band auf Node 17 und einen
Kranz auf Node 18. Die Bestandslevel liegen inhaltlich unverändert als
Level 2 (Stadtviertel), Level 3 (Marktviertel) und Level 4 (Nachtlevel) vor.

Der produktive Generator prüft Dimensionen, Marker, Schornsteinpad,
zusammenhängende begehbare Flächen, das Straßennetz und beide
Umgehungsrouten. Behavior-Tests prüfen zusätzlich die gebauten Nodes am
echten Level, die Generator-Tests die Reproduzierbarkeit aller vier Level
und Minimaps. Ein Mutationstest mit isoliertem Spawn muss vom Validator
abgelehnt werden.

Reproduktion vom Repository-Root:

```sh
python3 tools/gen_industriebrache.py
python3 tools/gen_level_maps.py
python3 tools/gen_level3.py
python3 tools/gen_minimap.py
python3 docs/level-entwuerfe/industriebrache/gen_industriebrache.py
```

Offen ist nur noch das Feintuning nach einem echten Spieltest.
