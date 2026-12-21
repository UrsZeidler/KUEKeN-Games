# agitator_mapgen — Level-Generator

Baut die spielbaren Level-Inseln auf der `singlenode`-Karte und setzt die
Spawn-Marker für Polizei und Passanten.

## Kartenformat

Die Level liegen als Textkarten in `levels/level<N>.txt`:

- **Meta-Zeilen** (beginnen mit `!`): `zeit`, `symbole`, `cops`, `passanten`,
  `abstand`, `spieler_min`, `spieler_max`, `tageszeit` (0–1, 0.5 = Mittag;
  `agitator_core` setzt sie beim Levelstart per `set_timeofday`) — siehe
  `parse_level_file` in `init.lua`.
- **Karte:** ein Zeichen pro Node (`#` Mauer, `-`/`,` Strassen/Pflaster, `H` Haus,
  `G` Gras, `T` Baum, `L` Laterne, `C` Polizist-Spawn, `N` Passant-Spawn, …),
  128×128.
- **Anordnung:** Level i liegt bei Origin `x = (i-1) * 300`;
  `agitator_mapgen.level_origin(i)` liefert den Origin und
  `agitator_mapgen.level_size(level)` Kartenbreite/-höhe.

## Regeneration

```bash
python3 tools/gen_level_maps.py   # Level 1 und 3
python3 tools/gen_level2.py       # Level 2 "Marktviertel"
```

Die Generatoren schreiben Meta + Karte deterministisch; Änderungen immer im
Generator machen, nicht von Hand in `levels/*.txt`. So erzeugt der
Reproduzierbarkeitstest die committeten Dateien weiterhin exakt.

## Sonstiges

- **Licht:** nach dem Kartenbau wird der Licht-Block neu berechnet, damit
  Laternen (`L`, `light_source = 14`) und erleuchtete Fenster leuchten.
- **Minimap-Texturen** pro Level: `textures/agitator_mapgen_minimap_level<N>.png`
  (erzeugt von `tools/gen_minimap.py`).
