# tools — Generatoren und Tests

Python-Werkzeuge, mit denen die binären Assets des Spiels erzeugt und die
Mechaniken getestet werden. Alle Pfade relativ zum Repo-Root.

| Skript | Aufgabe |
|---|---|
| `behavior_test.py` | Lupa-Smoke- und Verhaltenstests (822 Checks in mehreren Lua-Chunks: Mechaniken + statische Asset-/Meta-Checks): lädt alle Mods in einer gestubbten Minetest-Umgebung; produktive Stadion- und Mall-Seeds prüfen eindeutige Wegpunkte und positive Routenlänge; die Mall prüft zusätzlich Glas, 6.576 Auslagen mit vier ladengenauen Plakaten unten auf y=2, L04 ohne Plakat und sechs Produktsorten, Shops, Wasser, zweistöckige Zäune, das prozedurale 2er-Lichtraster mit 3.393 Nodes und maximal zwei Nodes Abstand, emissives Wasser und Restlicht mit 6 bei maximal 14, 60 Passanten, Decke auf y=11, Flacker-ABM sowie 21 Leuchtreklamen mit 492 Basis-Nodes, 582 Varianten, vier deterministischen Schilder-ABMs und UV-Eckkacheln, Zaun-Sprühschutz sowie stillem Schaufensteralarm ausschließlich mit freier `PATROL`-Patrouille, Fenstersuche, zweitem Alarm ohne Umleitung des ersten Cops und unverändertem Verdacht inklusive HUD-Rücksetzung. `pip install lupa && python3 tools/behavior_test.py` — auch als CI-Workflow (`.github/workflows/tests.yml`) |
| `coverage.py` | Coverage-Messung: startet `behavior_test.py` im Coverage-Modus (`KUEKEN_COVERAGE=1`, Debug-Hook) und listet pro Mod-Datei die nie aufgerufenen Funktionen UND nie ausgefuehrten Zeilen. Zeilen-Nenner = Lua-Activelines am Call-Event (strukturelle Zeilen per Konstruktion ausgeschlossen, Review PR #67 P1; Mask per `KUEKEN_COVERAGE_MASK`, Default `cl`) — Gap-Indikator fuer Refactorings, kein Verhaltensbeweis. `python3 tools/coverage.py` (Laufzeit ca. 8 min; Source/Activelines werden pro Funktion gecacht, Alt-/Neu-Dumps sind identisch) |
| `test_coverage_lines.py` | Probe-Unittests fuer die Zeilen-Coverage-Metrik (Activelines-Nenner): strukturelle Zeilen raus, echte Zweig-Luecken rein, Mehrzeilen-Attribution. `python3 -m unittest discover -s tools -p "test_*.py"` |
| `test_generators.py` | Generator-, PNG-Decoder- und Determinismus-Tests einschließlich rahmen-/kreuzfreiem Glas, vier Plakat-Zuordnungen und L04 ohne Plakat (84 Tests; mit `test_coverage_lines.py` aktuell 90/90 im Gesamtlauf): `pip install pillow && python3 -m unittest discover -s tools -p "test_*.py"` — ebenfalls als CI-Workflow |
| `gen_industriebrache.py` | erzeugt `level1.txt` („Industriebrache": Fabrikhallen, runder Schornstein, drei Spruehziele; Issue #103) |
| `gen_level_maps.py` | erzeugt `level2.txt` („Stadtviertel") und `level4.txt` („Nachtlevel") |
| `gen_level3.py` | erzeugt `level3.txt` („Marktviertel": Platz, Ring, Radialgassen, Laternen) |
| `gen_stadtpark.py` | erzeugt ausschließlich das produktive `level5.txt` („Stadtpark"); validiert Zeichenraster, Abstände und Sprühflächen-Reserve; Voxel-Reachability prüft `behavior_test.py`, die Minimap erzeugt `gen_minimap.py` |
| `gen_altstadt.py` | erzeugt ausschließlich das produktive `level6.txt` („Altstadt“); schließt Ein-Zellen-Lücken in beiden Richtungen und validiert 16 H-Regionen, `skin: altstadt`, `house_floors: 2`, geschlossene Tür-Kandidaten ohne `X`, Marker und die Sprühflächen-Reserve; Voxel-Reachability prüft `behavior_test.py` |
| `gen_altstadt_texturen.py` | erzeugt zwei Tür-, eine Fachwerk- und vier Fenster-PNGs aus eigenen SVG-Quellen (deterministisch, Reproduzierbarkeits- und Formen-Tests in `test_generators.py`): `python3 tools/gen_altstadt_texturen.py` |
| `gen_plattenbau.py` | erzeugt ausschließlich das produktive `level7.txt` („Plattenbau-Siedlung“, 192×192); validiert 25 rechteckige H-Regionen, 25 Tür-Kandidaten, Marker, zusammenhängende Straßen-/Platzflächen, 32 S-Ziele, 20 Laternen und die Sprühflächen-Reserve bei `abstand: 15`; Voxel-Reachability prüft `behavior_test.py` |
| `gen_plattenbau_texturen.py` | reproduziert die reduzierte 64×64-Plattenbaufassade mit 16 Farben aus ihrem PNG-Wrapper-SVG über den gemeinsamen Rasterizer: `python3 tools/gen_plattenbau_texturen.py` |
| `gen_stadion.py` | erzeugt ausschließlich das produktive `level8.txt` („Stadion“, 192×192); validiert zwölf ovale Stufenringe mit Höhen 1–6 und 7–12, 9.384 Stufen-Zellen aus Plattenbau-Material, 1.640 Tunnelzellen mit 16 wandnahen `l`-Laternen ohne Mast und 12 `n`-Passanten, 200 überdeckte Zugänge, 628 `Q`/`q`-Absturzsicherungen, 7.300 Rasen-Zellen, 624 Zaun-Zellen, Außen-Spawn, außen verteilte Cops mit zusammenhängendem Straßen-/Platz-Patrouillennetz, mehr als 50 Nodes Spawn-Abstand und mehr als 20 Nodes Paarabstand, 50 Passanten (30 außen/20 innen), 32 S-Ziele, 24 äußere Laternen und 16 Kapazitätszeugen bei `abstand: 25`; Voxel-Reachability prüft `behavior_test.py` |
| `gen_stadion_texturen.py` | reproduziert die originale transparente 64×64-Metallgittertextur für den Stadionzaun aus ihrem PNG-Wrapper-SVG über den gemeinsamen Rasterizer: `python3 tools/gen_stadion_texturen.py` |
| `gen_mall.py` | erzeugt ausschließlich das produktive `level9.txt` („Shopping Mall“, 192×192) ohne Lampenzeichen; validiert zwei breite Längsgänge, drei Querwege, 2.100 Wasserzellen, 180 Brückenstrukturzellen (108 begehbar), 422 zweistöckige Zaunzellen, 20 versiegelte Shops, 822 Glasfronten mit 1.644 Produktzellen, 30 Bench-Zellen, 10 Cops, 60 Passanten, 32 S-Ziele, 13.248 zusammenhängende Wegezellen und 16 Kapazitätszeugen bei `abstand: 25`; der Lua-Mapgen erzeugt 3.393 Lampen im 2er-Raster auf y=10, `behavior_test.py` prüft Raster und Reachability |
| `gen_mall_texturen.py` | reproduziert elf originale 64×64-Mall-Texturen; neun werden aus ihren PNG-Wrappern dekodiert, beide klaren Glassorten nach der Größenprüfung der Original-Wrapper unter `docs/textur-beispiele/mall/original/` als einfarbige Transparentscheiben erzeugt: `python3 tools/gen_mall_texturen.py` |
| `gen_mall_auslagen.py` | reproduziert fünf 64×64-Produktauslagen und fünf 256×256-Werbeplakate aus PNG-Wrappern sowie `mall_auslagen.lua`; die Uploads stammen vom User, Upload-Hashes und Ableitung stehen in `docs/textur-beispiele/mall/QUELLE.md`: `python3 tools/gen_mall_auslagen.py` |
| `gen_mall_schilder.py` | erzeugt 21 Leuchtreklamen als 25 reduzierte Atlanten mit PNG-/SVG-Wrappern und die gemeinsame `mall_schilder.lua` für 492 Platzierungen, 582 Node-Varianten und vier deterministische Animationen; das gelbe R11 steht zusätzlich über R06; validiert Positionen, Breiten, UTF-8-Texte mit ÄÖÜäöü, Lichtwerte und vier Plakat-Zuordnungen; L04 besitzt kein `poster`-Feld; der Reproduktionstest liegt in `test_generators.py`: `python3 tools/gen_mall_schilder.py` |
| `gen_minimap.py` | Minimap-Texturen fuer Level 1 bis 9 (`mods/agitator_mapgen/textures/`), Farben je Level-Skin (`read_skin`/`palette_for`, Issue #104) sowie F-Fabrikhallen und den runden R-Schornsteinkranz (Issue #103); Level 7 bis 9 haben 576×576-Minimaps; Level 7 verwendet eine eigene Plattenbau-Palette, Level 8 eine Stadion- und Level 9 eine Mall-Palette ohne dargestellte Deckenlampen oder Leuchtreklame |
| `gen_industrie_texturen.py` | erzeugt die sechs Industrie-Skin-Texturen inklusive Backstein-Perimeter aus den SVG-Quellen in `mods/agitator_nodes/textures/` (Issue #104; deterministisch, Reproduzierbarkeits-Test in `test_generators.py`): `python3 tools/gen_industrie_texturen.py`; der gemeinsame Rasterizer unterstützt auch Polygone für die Altstadt |
| `make_hud_icons.py` | erzeugt die HUD-Icons (Issue #86) als SVG-Quellen + PNG-Exporte (ohne PIL, `write_png` aus `gen_textures.py`; byte-genau reproduzierbar, Test in `test_generators.py`): `python3 tools/make_hud_icons.py` |
| `gen_textures.py` | Charakter-Skins (Passanten, Spieler, Maler, Polizei, 256×256) und Ableitungen (`_f`-Varianten) |
| `render_police_hires.py` | hochauflösende Polizei-Skins aus den SVG-Quellen |
| `mods/tag_agitator/tools/generate_police_b3d.py` | erzeugt `mods/tag_agitator/models/police.b3d` aus `mods/tag_agitator/models/police.obj` |
| `gen_billboards.py` | Propaganda-Werbetafeln (`mods/agitator_nodes/textures/agitator_billboard_*.png`) |
| `upgrade_city_textures.py` | überträgt ein SharpNet-Texturenpack auf die Stadt-Nodes (Herkunft: `docs/TEXTURE_SOURCES.md`) |

## Statische Analyse

- Lua: `luacheck --no-color --codes $(git ls-files '*.lua')`. Die
  `.luacheckrc` verwendet `lua54c` und erlaubt die Spiel-Globals `minetest`,
  `core`, `vector`, `TagAgitator`, `agitator`, `agitator_mapgen` und
  `agitator_npcs`.
- Python: `pyflakes $(git ls-files '*.py')`.
- Beide Checks laufen in `.github/workflows/tests.yml`. Getestet sind Luacheck
  1.2.0 und Pyflakes 4.1.0; die CI installiert diese Versionen.

## Laufzeit und CI

Die Behavior-Suite dauert aktuell etwa 13–15 s. Deutlich länger laufen die
vollständigen Generator-Tests, weil sie alle Level und Minimaps reproduzieren
und zahlreiche Validator-Mutationen ausführen. Eine Messung mit
`python3 -m unittest discover -s tools -p "test_*.py" --durations 12` zeigte
zuletzt etwa 92–94 s für einen Stadion-Validator-Test, 34 s für sämtliche
Minimaps und 22–25 s für die Level-Reproduktionen. Das sind keine neun
separaten Builds; Behavior und Generator-Tests laufen in der CI derzeit
nacheinander in einem Job. Eine Parallelisierung der Jobs ist möglich, ohne
die vollständige Regressionsabdeckung zu reduzieren.

## Konventionen

- Deterministisch halten: Karten/Texturen werden committet, aber jede Änderung
  läuft über den Generator (nie von Hand in generierte Dateien).
- `__pycache__/` bleibt untracked.
- Tests erweitern heißt: Spielmechanik in `behavior_test.py`, Generator- und
  Decoder-Logik in `test_generators.py` ergänzen; Lua-Blöcke mit vielen Locals
  in `do ... end` kapseln (Chunk-Limit).
