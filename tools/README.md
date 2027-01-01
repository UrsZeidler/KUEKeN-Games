# tools — Generatoren und Tests

Python-Werkzeuge, mit denen die binären Assets des Spiels erzeugt und die
Mechaniken getestet werden. Alle Pfade relativ zum Repo-Root.

| Skript | Aufgabe |
|---|---|
| `behavior_test.py` | Lupa-Smoke- und Verhaltenstests (899 Checks in 56 Domänen unter `tools/ltest/domains/`: Mechaniken + statische Asset-/Meta-Checks): lädt alle Mods in einer gestubbten Minetest-Umgebung; produktive Stadion-, Mall- und Regierungs-Seeds prüfen eindeutige Wegpunkte und positive Routenlänge; die Mall prüft zusätzlich Glas, 6.576 Auslagen mit vier ladengenauen Plakaten unten auf y=2, L04 ohne Plakat und sechs Produktsorten, Shops, Wasser, zweistöckige Zäune, das prozedurale 2er-Lichtraster mit 3.393 Nodes und maximal zwei Nodes Abstand, emissives Wasser und Restlicht mit 6 bei maximal 14, 60 Passanten, Decke auf y=11, Flacker-ABM sowie 21 Leuchtreklamen mit 492 Basis-Nodes, 582 Varianten, vier deterministischen Schilder-ABMs und UV-Eckkacheln, Zaun-Sprühschutz sowie stillem Schaufensteralarm ausschließlich mit freier `PATROL`-Patrouille, Fenstersuche, zweitem Alarm ohne Umleitung des ersten Cops und unverändertem Verdacht inklusive HUD-Rücksetzung. Level 10 prüft 256er-Meta und Origins, 30 Cops, 40 Passanten, Kanzleramt mit halb hoher kollisionsaktiver Doppelglastür, offener Nische dahinter und vier Nodes langen, korrekt seitigen Fahnen, helle Regierungsmaterialien an Kubus und H-Häusern, durchgehende Hüllen, keine zusätzlichen Wandlampen, 22 geschlossene Haustüren an Straßenseiten, vier Säulen, acht Großbäume, freie Mittelachse und Wegeschneisen, Brunnenring, korrigierte Warnschildkacheln, 52.633 erreichte Spielerzellen, versiegelte H- und K-Innenräume, NPC-Rasensperre, 800 Wanderziele und 200 integrierte Bewegungsschritte ohne Raseneintritt, stillen Rasenalarm bei Betreten und Sprühstart mit gemeinsamem Acht-Sekunden-Cooldown, Menü, Symbolabstand, Auto-Advance und finalen Sieg. Issue #120 prüft Spieler-Cop-Sounds mit Settings, Gain sowie weiblichen und männlichen Stimmen über die gemeinsame NPC-Sound-Maschinerie. Issue #119 prüft den zentralen Config-Zugriff, einheitliche 0-/Default-Regeln, dokumentierte 0-Ausnahmen und die Verhinderung direkter Config-Lesezugriffe. Issue #122 prüft fünf Settings-Fälle gegen sieben Kartenformen von 16×16 bis 256×256 an Mittelposition und allen Ecken, einschließlich achsenweiser Zentrierung, Setting-Clamps, Basis-Offsets, Eigen-Punkt und escaped Resize. Issue #124 prüft den erklaerenden leeren Menuefall sowie Bruchsekunden in Menue und Levelstart. Issue #121 prüft das Löschen letzter Chase-Einträge und den Cooldown-Logout ohne aktiven Job. Issue #127 prüft zwölf Fälle zur scorefreien `#`-Außenwand bei weiterhin zählendem `H`, einschließlich Decal/Storage, Mindestabstand, HUD, Maler, Sieg und `counted`-Persistenz mit Legacy-Einträgen. Issue #99 prüft sieben Fälle zur client-seitigen Animation des echten Wield-Items ohne HUD oder frameweise Stack-Updates, einschließlich Wield-Restaurierung bei Phasenwechsel, Slot-Wechsel, Drehen und Logout. Issue #101 prüft acht Fälle zum ruhigen Wield-Item und dezenten Wand-Nebel, einschließlich vier zeitversetzter Wolken, Offsets, Wachstum und Ausblenden, Rotation, Symbolende, aller Abbruchwege, Debug-Kontrollpartikel und Zero-Duration ohne Wolken-Sprites. `pip install -r tools/requirements-test.txt && python3 tools/behavior_test.py` — auch als CI-Workflow (`.github/workflows/tests.yml`) |
| `coverage.py` | Coverage-Messung auf Basis desselben `ltest/mod_files.py`-Katalogs: startet `behavior_test.py` im Coverage-Modus (`KUEKEN_COVERAGE=1`, Debug-Hook) und listet pro Mod-Datei die nie aufgerufenen Funktionen UND nie ausgefuehrten Zeilen. Zeilen-Nenner = Lua-Activelines am Call-Event (strukturelle Zeilen per Konstruktion ausgeschlossen, Review PR #67 P1; Mask per `KUEKEN_COVERAGE_MASK`, Default `cl`) — Gap-Indikator fuer Refactorings, kein Verhaltensbeweis. `python3 tools/coverage.py` (Laufzeit ca. 13 min; Source/Activelines werden pro Funktion gecacht, Alt-/Neu-Dumps sind identisch) |
| `ltest/` | Getrennter Engine-Stub (`stub.lua`), gemeinsame Loader (`loader.lua`, `loader.py`), Scope-/Reihenfolge-Manifest und 56 fachlich benannte Behavior-Domänen; `mod_files.py` speist direkt ladende Mods und indirekte Coverage-Dateien aus einer Quelle. `expected_steps.txt` pinnt die exakte Domänenreihenfolge, `expected_checks.txt` alle 899 PASS-Namen; der Loader meldet die erste Abweichung. Keine Lua-Datei überschreitet 400 Zeilen. |
| `test_coverage_lines.py` | Probe-Unittests fuer die Zeilen-Coverage-Metrik (Activelines-Nenner): strukturelle Zeilen raus, echte Zweig-Luecken rein, Mehrzeilen-Attribution. `python3 -m unittest discover -s tools -p "test_*.py"` |
| `test_ltest.py` | Struktur-Tests für Domänengröße und -reihenfolge, getrennte Original-Chunk-Scopes, festen Random-Seed, gemeinsamen Mod-Katalog, Dependency-Pins und dokumentierte Lua-Versionen (Issue #123). |
| `test_docs.py` | Fünf statische Drift-Tests aus Issue #126: Levelanzahl in Dateien/README/`game.conf`, 33 Setting-Defaults in Config/`settingtypes.txt`/Mod-README, neun Spec-Konstanten, vollständige Mapgen-Meta-Legende sowie Skin-Schlüssel und `ground`-Zeichen gegen die Minimap-Paletten. |
| `test_config.py` | Drei Architektur-Tests aus Issue #119: zentrale Config-Lesezugriffe ohne direkte Feldlesen, dokumentierte 0-Bedeutung für alle Settings mit Minimum 0 und exakt passende `allow_zero`-Opt-ins im Lua-Code. |
| `test_cop_sound.py` | Zwei Tests aus Issue #120: Spieler-Cops ohne eigenen Soundpfad über der gemeinsamen NPC-Maschinerie sowie unveränderte Default-Sounds an den vier bisherigen Aufrufstellen. |
| `test_svg_ableitung.py` | Drei Tests aus Issue #125: keine doppelten Helfer in den vier Rezepten, keine Datei-/Netzwerk-Seiteneffekte beim Import von `svg_ableitung.py` und offline byteidentische Sheddach-Reproduktion inklusive PNG und SVG-Wrapper. |
| `test_generators.py` | Generator-, PNG-Decoder-, Determinismus- und Doku-Konsistenz-Tests einschließlich rahmen-/kreuzfreiem Glas, vier Plakat-Zuordnungen und L04 ohne Plakat (106 Tests; mit `test_coverage_lines.py`, `test_ltest.py`, `test_docs.py`, `test_config.py`, `test_cop_sound.py` und `test_svg_ableitung.py` aktuell 131/131 im Gesamtlauf): `pip install -r tools/requirements-test.txt && python3 -m unittest discover -s tools -p "test_*.py"` — ebenfalls als CI-Workflow |
| `generator_sampling.py` | gemeinsame deterministische Farthest-Point-Auswahl und Distanzfunktion für Altstadt, Plattenbau, Stadion, Mall und Regierung; inkrementelle Mindestabstände, Guard für leeres `initial` und Property-Test gegen eine naïve Referenz |
| `svg_ableitung.py` | Reine, import-seiteneffektfreie Helfer für die vier Industriebrache-Ableitungen: SVG-Pfadparser und Rasterizer, Farbparser, Offset-/Plateau-Blend, Crop-Ableitung, Original-Download sowie PNG-/Base64-/Wrapper-Schreiber. Die Rezepte unter `docs/textur-beispiele/industriebrache/` enthalten nur noch ihre spezifischen Parameter und Ausgabe-Templates. |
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
| `gen_regierung.py` | erzeugt ausschließlich das produktive `level10.txt` („Regierungsviertel“, 256×256); validiert Kanzleramt mit 24-Nodes-Kubus und zwei Flügeln, sechs geschlossene H-Regionen, vier 4×4-Säulen, freie Mittelachse, sieben durch Wege in elf Bereiche unterteilte Rasenrechtecke mit 6.231 G-Zellen, acht T-Großbäume, 613 Wasser-, 184 Rand- und 212 Zaunzellen, vier doppelte Warnschilder, 30 Cops, 40 Passanten, 24 S-Ziele, 46.402 zusammenhängende Wegzellen, 52.633 Spielerzellen inklusive freier Rasenzellen und die Sprühflächen-Reserve bei `abstand: 25`; Voxel-Reachability, Regierungsmaterialien an Kubus und H-Häusern, Hüllen, Glastür, Fahnen, Lampenfreiheit und Rasenalarm prüft `behavior_test.py` |
| `gen_regierung_texturen.py` | erzeugt elf originale Regierungstexturen deterministisch mit PIL: acht 64×64-Materialien einschließlich Glas, ein 128×128-Warnschild sowie 128×256-Atlanten (2×4) für blaue und schwarze Fahne; alle PNGs haben höchstens 16 Farben und eigene SVG-Wrapper ohne externe Bildquelle oder Systemfont: `python3 tools/gen_regierung_texturen.py` |
| `gen_minimap.py` | Minimap-Texturen fuer Level 1 bis 10 (`mods/agitator_mapgen/textures/`), Farben je Level-Skin (`read_skin`/`palette_for`, Issue #104) sowie F-Fabrikhallen und den runden R-Schornsteinkranz (Issue #103); Level 7 bis 9 haben 576×576-Minimaps, Level 10 eine 768×768-Regierungspalette mit eigenen Farben für Kubus, Säulen, Rasen, Bäume, Wasser, Zaun und Warnschilder; Deckenlampen und Leuchtreklamen bleiben unausgezeichnet |
| `gen_spray_mist.py` | erzeugt die deterministische 32×32-Wolken-Textur `spray_mist.png` mit neutralgrauem RGB und symmetrischem radialem Alpha-Falloff für den Sprüh-Nebel (Issue #101); Reproduktion, Symmetrie und Transparenz prüft `test_generators.py`: `python3 tools/gen_spray_mist.py` |
| `gen_spray_viewmodel.py` | erzeugt aus `spray_can.png` den deterministischen 128×1024-Strip `spray_can_shake.png` mit acht Frames für die client-seitige Wield-Animation (Issue #99); Reproduktion, Transparenz, Symmetrie und unbeschnittene Frames prüft `test_generators.py`: `python3 tools/gen_spray_viewmodel.py` |
| `gen_lobby_banner.py` | erzeugt aus dem User-Upload `docs/textur-beispiele/lobby/grafik.png` die Lobby-Leuchtschrift: on/off-Texturen (128x32, Letterbox, Glow bei on) + Rahmen + 4-seitiges Mesh `lobby_banner.obj` (Issue #83); Reproduktion und on/off-Helligkeit prüft `test_generators.py`: `python3 tools/gen_lobby_banner.py` |
| `gen_industrie_texturen.py` | erzeugt die sechs Industrie-Skin-Texturen inklusive Backstein-Perimeter aus den SVG-Quellen in `mods/agitator_nodes/textures/` (Issue #104; deterministisch, Reproduzierbarkeits-Test in `test_generators.py`): `python3 tools/gen_industrie_texturen.py`; der gemeinsame Rasterizer unterstützt auch Polygone für die Altstadt |
| `make_hud_icons.py` | erzeugt die HUD-Icons (Issue #86) als SVG-Quellen + PNG-Exporte (ohne PIL, `write_png` aus `gen_textures.py`; byte-genau reproduzierbar, Test in `test_generators.py`): `python3 tools/make_hud_icons.py` |
| `gen_textures.py` | Charakter-Skins (Passanten, Spieler, Maler, Polizei, 256×256) und Ableitungen (`_f`-Varianten); `write_png()` baut die Rohdaten seit dem 256er-Level zeilenweise statt mit quadratisch wachsendem Bytes-Anhängen, bei byteidentischer PNG-Ausgabe |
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
  1.2.0 und Pyflakes 4.1.0; die CI installiert diese Versionen. Die ausgelagerten
  Testdomänen tragen `-- luacheck: ignore`, weil ihre früheren Chunk-Locals über
  Loader-Umgebungen aufgelöst werden; sie waren zuvor als Python-Strings ohnehin
  nicht von Luacheck erfasst. Produktive Mods bleiben unverändert vollständig
  einer Luacheck-Prüfung unterzogen, Syntax und Verhalten der Domänen prüft die
  Behavior-Suite.

## Laufzeit und CI

Die Behavior-Suite dauert mit Level 10 in der Sandbox etwa 20 s. Vor dem
Refactoring dauerten 110 Unittests 21,161 s; aktuell sind es 131. Der
ursprüngliche isolierte Vorher/nachher-Vergleich zu Issue #128 maß 252,770 s
gegenüber 20,789 s.

### Lua-Versionen und Dependency-Pins

- Produktiv läuft Luanti mit **LuaJIT / Lua 5.1**. Dort ist `math.atan2`
  vorhanden; der Produktivcode nutzt es an sieben Stellen in sechs Dateien.
- CI und Detection-Test verwenden **Lua 5.4**, `.luacheckrc` den Standard
  `lua54c` mit Luacheck 1.2.0.
- Die Behavior-Suite läuft über **Lupa 2.9**; die bisher verwendete
  Lupa-Laufzeit bettet **Lua 5.5** ein. `stub.lua` enthält den bisherigen
  `math.atan2`-Shim. Das ist kein LuaJIT-Lauf: Lua-5.4-only-Syntax und
  Lua-5.1-Fallstricke sind durch diese Suite nicht vollständig abgedeckt.
- `tools/requirements-test.txt` pinnt sämtliche direkten Python-Testabhängigkeiten:
  `lupa==2.9`, `pillow==13.0.0` und `pyflakes==4.1.0`. Die CI installiert
  ausschließlich diese Datei.

`generator_sampling.select_farthest` wird von Altstadt, Plattenbau, Stadion,
Mall und Regierung gemeinsam genutzt. Die Funktion hält den Mindestabstand je
Kandidat inkrementell, behandelt leeres `initial` einheitlich und aktualisiert
die Abstände mit einer lokalen Distanzfunktion ohne wiederholte
`min()`-Aufrufe.
Tie-Break und Ausgabe bleiben byteidentisch. `SamplingTests` vergleicht 55
feste und deterministische Zufallsfälle je Generator mit einer naïven Referenz,
einschließlich `count=0`, zu großer Anzahl und leerem `initial`.

`CachedGeneratorTestCase` erzeugt das Basisgitter in fünf Testklassen nur einmal
pro Klasse, meldet einen fehlenden `generator` eindeutig und gibt tiefe Kopien
für Mutationen aus. `make_map(grid)` existiert bei diesen fünf teuren
Generatoren und vermeidet eine zweite Generierung; Stadtpark und Industriebrache
behalten ihre parameterlose Variante, weil ihre Gitter in wenigen Millisekunden
entstehen. Der Aufruf ohne Argument bleibt überall kompatibel. Der PNG-Writer
war bereits zeilenweise implementiert. Es gibt keine neue externe Abhängigkeit.

Behavior und Generator-Tests laufen in der CI derzeit nacheinander in einem
Job. Eine Parallelisierung der Jobs bleibt optional, ist für das Laufziel aus
#128 aber nicht mehr erforderlich.

## Konventionen

- Deterministisch halten: Karten/Texturen werden committet, aber jede Änderung
  läuft über den Generator (nie von Hand in generierte Dateien).
- `__pycache__/` bleibt untracked.
- Tests erweitern heißt: Spielmechanik in der passenden Datei unter
  `tools/ltest/domains/` ergänzen und bei neuen Domänen oder Scopes auch
  `tools/ltest/manifest.py` anpassen; Generator- und Decoder-Logik bleibt in
  `test_generators.py`. Keine neuen Monolith-Chunks in `behavior_test.py`.
  Die Reihenfolge der `math.random`-Züge ist eine Invariante; der feste Seed
  steht ausschließlich in `tools/ltest/stub.lua`. Bei bewussten Domänen- oder
  Check-Änderungen sind `expected_steps.txt` und `expected_checks.txt`
  entsprechend zu aktualisieren; der Behavior-Lauf vergleicht die PASS-Namen
  eintragsweise und bricht bei der ersten Abweichung ab.
