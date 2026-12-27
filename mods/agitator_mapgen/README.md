# agitator_mapgen — Level-Generator

Baut die spielbaren Level-Inseln auf der `singlenode`-Karte und setzt die
Spawn-Marker für Polizei und Passanten.

## Kartenformat

Die Level liegen als Textkarten in `levels/level<N>.txt`:

- **Meta-Zeilen** (beginnen mit `!`): `zeit`, `symbole`, `cops`, `passanten`,
  `abstand`, `spieler_min`, `spieler_max`, `tageszeit` (0–1, 0.5 = Mittag),
  `polizei_tempo` und `skin` (`default` oder `industrie`) — siehe
  `parse_level_file` in `init.lua`.
- **Karte:** ein Zeichen pro Node (`#` Mauer, `-`/`,` Strassen/Pflaster, `H` Haus,
  `F` Fabrikhalle, `R` runder Schornstein, `G` Gras, `T` Baum, `L` Laterne,
  `C` Polizist-Spawn, `N` Passant-Spawn, …), 128×128.

`F`-Regionen werden als solide Fabrikhallen gebaut: kleine Hallen sind 8
Nodes hoch, zusammenhängende Grundrisse ab 30×20 Nodes sind 10 Nodes hoch.
Darauf liegen eine durchgehende Dachplatte und zweistufige Dachstreifen;
hohe Fensterbänder sitzen nur an den Aussenwänden. `R` erzeugt einen
voxel-runden Schornstein mit Radius 3, 16 Nodes Schaft, dunklem Band auf
Node 17 und einem Kranz mit Radius 4 auf Node 18. Materialien kommen aus
der Level-Palette; ohne industrielle Palette gelten die Bestandsmaterialien.
- **Anordnung:** Level i liegt bei Origin `x = (i-1) * 300`;
  `agitator_mapgen.level_origin(i)` liefert den Origin und
  `agitator_mapgen.level_size(level)` Kartenbreite/-höhe.

## Regeneration

```bash
python3 tools/gen_industriebrache.py  # Level 1 "Industriebrache"
python3 tools/gen_level_maps.py       # Level 2 "Stadtviertel", Level 4 "Nachtlevel"
python3 tools/gen_level3.py           # Level 3 "Marktviertel"
python3 tools/gen_minimap.py          # Minimaps fuer Level 1 bis 4
```

Die Generatoren schreiben Meta + Karte deterministisch; Änderungen immer im
Generator machen, nicht von Hand in `levels/*.txt`. So erzeugt der
Reproduzierbarkeitstest die committeten Dateien weiterhin exakt. Beim Shift
auf vier Level bleiben die Bestandslevel byteidentisch: Die Varianten-Indizes
in `gen_level_maps.py` steuern weiterhin Meta und Zufall, nur die Ausgabedatei
ändert sich.

## Sonstiges

- **Licht:** nach dem Kartenbau wird der Licht-Block neu berechnet, damit
  Laternen (`L`, `light_source = 14`) und erleuchtete Fenster leuchten.
- **Minimap-Texturen** pro Level: `textures/agitator_mapgen_minimap_level<N>.png`
  (erzeugt von `tools/gen_minimap.py`).
