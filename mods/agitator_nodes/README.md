# agitator_nodes — Stadt-Bausteine

Die Node-Palette der Stadt im Stil des Amenaza-Beispiels: Strassen, Bordsteine,
Kopfsteinpflaster, Häuser (Sockel/Fassaden/Fenster/Gesims/Dach), Mauern,
Laternen, Bäume, Rasen.

## Aufbau

- Alle Nodes entstehen über den Helfer `city_node(name, description, texture, extra)`
  — einheitliche Registrierung inkl. deutscher Beschreibung per `S()`.
- Die Standardgruppe (`cracky = 1`, `level = 2`) ist mit passender Spitzhacke
  abbaubar; `extra` überschreibt die Gruppen für spezielle, teils
  unzerstörbare Nodes.
- **Haustüren:** `door_lower` und `door_upper` sind solide volle Nodes mit
  eigener zweiteiliger Holz-/Steintextur. Level 6 setzt sie mit
  `house_doors: closed` nach den Postern ein. Level 10 verwendet dieselben
  Texturen in den unzerstörbaren Nodes `government_door_lower` und
  `government_door_upper` an 22 Straßenseiten; andere Level behalten offene
  Türen. SVG-Quellen und PNGs erzeugt `tools/gen_altstadt_texturen.py`.
- **Altstadt-Fachwerk:** `fachwerk` ist eine helle Putzfassade mit warmen
  Brauntönen und diagonalen Streben. `window_altstadt`, `window_altstadt_curtain`,
  `window_altstadt_dark` und `window_altstadt_lit` bieten klare Scheiben,
  Vorhänge, dunkle Reflexionen und warmes Licht (`light_source = 6`). Level 6
  setzt die Fenster auf y=3 und y=7 seiner zwei Geschosse.
- **Plattenbaufassade:** `plattenbau` ist eine auf 64×64 reduzierte Ableitung
  der vom User gelieferten RibbedConcrete2-Vorlage mit 16 Farben und dezenten
  Plattenfugen. Der User hat als externe Quelle **"Ribbed concrete 2" von
  Firkin** auf OpenClipart identifiziert (CC0 1.0,
  https://openclipart.org/detail/265264/ribbed-concrete2). Level 7 verwendet
  den Node für H-Außenwände und S-Sprühflächen;
  `tools/gen_plattenbau_texturen.py` reproduziert das PNG aus
  dem danebenstehenden SVG-Wrapper.
- **Laternen:** `lantern_post` (Mast, begehbar, schmale Node-Box gegen Tunneling)
  und `lantern_on` (`light_source = 14` — einzelne Laterne leuchtet weit).
- **Werbetafeln (Issue #90):** drei staatliche Propaganda-Poster
  (Regierung, Meldung, Sprühwarnung) als **volle Blöcke in der Hauswand** —
  der Mapgen ersetzt damit die Fassadenzelle auf `ground_y + 2`, die
  Poster-Fläche zeigt zur Straße (Node-Name-Suffix = Straßenseite).
  `gen_billboards.py` erzeugt die Texturen. Im Skin `plattenbau` bleiben die
  offenen Türzellen durch `keep_doors_clear` von dieser Ersetzung ausgenommen.
  Sprühen verhält sich wie auf
  jeder Wand: `pointed_thing.under` ist die Poster-Zelle, das Decal landet
  1 cm vor der Poster-Fläche.

## Texturen

Die Stadt-Texturen sind überwiegend 64×64 und stammen vollständig oder
teilweise aus dem Texturenpack **SharpNet Photo-Realism** (Unlicense); die
Werbetafel-Poster sind eigens generierte 256×256-PNGs. Herkunftstabelle und Regeneration:
`../../docs/TEXTURE_SOURCES.md`, `tools/upgrade_city_textures.py`.

- **Industrie-Skin (Issue #104/#103):** `concrete` (Betonplatten), `gravel`
  (Schotter), `factory_wall` (detaillierte Klinkerfassade), `gate_metal`
  (Hallentor mit Rahmen und Paneelfugen ohne Warnstreifen), `roof_shed`
  (Sheddach) und `perimeter_brick` (unzerstörbare Backstein-Levelmauer). Die finalen
  SVG-Quellen liegen neben den PNGs und werden mit
  `tools/gen_industrie_texturen.py` reproduziert. Beton stammt von
  rejon/Openclipart; Schotter, Hallentor, Sheddach und Backsteinmauer von
  Firkin/Openclipart (CC0 1.0). Alle Quellen und Ableitungen sind in
  `../../docs/TEXTURE_SOURCES.md` und den QUELLE.md-Dateien dokumentiert.

- **Stadion (Level 8):** `concrete` bildet Wege, Trittflächen und
  Spraywände, die reduzierte `plattenbau`-Textur die Rangkörper und
  SprühSockel der zwölf Stufenringe; `gravel` wird nicht mehr verwendet.
  Tunnel-`l`-Laternen bestehen nur aus `lantern_on` auf y=4 direkt an einer
  massiven Rangwand, ohne `lantern_post`. `fence` ist ein transparenter
  Metallgitter-Zaun mit voller Kollision, ohne Klettermöglichkeit und ohne
  externe Bildquelle. Seine Gruppe `not_sprayable = 1` verhindert den Sprühstart
  und die direkte Graffiti-Platzierung. Er schirmt den Rasen zwölf Nodes hoch ab
  und sichert auf 628 `Q`/`q`-Zellen die äußere Rangkante mit zwei Nodes auf
  y=13–14.
  `tools/gen_stadion_texturen.py` reproduziert seine 64×64-Textur aus dem
  danebenstehenden SVG-Wrapper.

- **Shopping Mall (Level 9):** `mall_floor`, `mall_wall`, `mall_ceiling`,
  `mall_bench`, `mall_product` und `mall_bridge` verwenden eigene reduzierte
  64×64-Texturen. Fünf weitere 64×64-Auslagen zeigen Kleidung, Spielzeug,
  Flaschen, Schuhe und Hüte; fünf 256×256-Werbeplakate stehen in vier
  Frontausrichtungen als eigene Nodes zur Verfügung. `mall_glass` und
  `mall_glass_lit` sind klare, rahmen- und kreuzfreie `glasslike`-Nodes ohne
  Reflexionsstreifen, mit voller Kollision, Unzerstörbarkeit und
  `shop_window = 1` für den stillen Ladenalarm; ihre Lichtstufen sind 3 und 10.
  Alle Produkte und Plakate bleiben solide und unzerstörbar, lösen aber keinen
  Ladenalarm aus. Vier Plakate sind ladengenau auf y=2 platziert, leuchten mit
  6 und zeigen nur zur angrenzenden Glasfront. L04 bleibt ohne Plakat; die
  Drogerie-Grafik ist nur als unplatzierte Node-Vorlage registriert.
  `mall_water` ist ein nicht begehbarer Flüssigkeits-Node (`liquidtype = "source"`, `walkable = false`,
  `paramtype = "light"`, `light_source = 6`) und liegt im Mittelstreifen zwei
  Nodes tief. Die Mall verwendet für 350 `E`-Wasserzaun- und 72
  `G`-Brückengeländerzellen denselben transparenten, voll kollisionsaktiven,
  nicht kletterbaren und unbesprühbaren `fence`-Node wie das Stadion, in der
  Mall nur auf y=1..2. Die Lampen stehen nicht in der Kartendatei: Der Mapgen
  setzt auf begehbaren Zellen mit geradem `x` und `z` ein Panel auf y=10.
  `mall_light` leuchtet statisch mit 14; die nach ihrer Rasterposition
  ausgewählten `mall_light_flicker`-Panels schalten per deterministischem ABM
  zwischen 14 und `mall_light_dim` (6), ohne `math.random` zu verbrauchen.
  Die Übersichtskarte zeigt diese Lampen nicht. `tools/gen_mall_texturen.py`
  reproduziert alle elf Material-PNGs; beide klaren Glassorten erzeugt es nach
  der Größenprüfung der Original-Wrapper unter
  `docs/textur-beispiele/mall/original/` als einfarbige Transparentscheiben.
  `tools/gen_mall_auslagen.py` reproduziert die zehn neuen Auslagentexturen
  und `mall_auslagen.lua`. Die 21 Leuchtreklamen bestehen aus 582
  Node-Varianten mit voller Kollision und sind unzerstörbar. Siebzehn
  statische Schilder und zwei Textwechsel leuchten mit 7, zwei Pulse wechseln
  zwischen 9 und 6. Das zusätzliche gelbe R11 mit `Schuster - Schustar` sitzt
  über R06 auf y=7..8; R06 bleibt erhalten. `tools/gen_mall_schilder.py`
  erzeugt 25 opake Atlanten mit höchstens 16 Farben, ihre SVG-Wrapper und
  `mall_schilder.lua`. Die Node-Tiles verwenden `[sheet]`; vier ABMs schalten
  ohne `math.random`. Sechs Namen verwenden echte Umlaute: `font_text()`
  liefert die Grundbuchstaben und `draw_sign_text()` ergänzt deren zwei
  Punkte, ohne eine systemabhängige Zusatzschrift zu benötigen.
  `mall_schilder.lua` wird als UTF-8 geschrieben. Die Mapgen-Kachelfolge
  läuft auf `xp` mit z und auf `xn` entgegen z.

- **Regierungsviertel (Level 10):** `government_wall`, `government_window`,
  `government_window_lit`, `government_stone`, `government_column` und
  `government_roof` sind unzerstörbare, aber besprühbare Sichtbeton- und
  Dachnodes. `government_lawn` verwendet die vorhandene Grastextur und trägt
  `protected_lawn = 1` für den Core-Alarm sowie `npc_blocked = 1` für die
  Passanten-Navigation; auch der Boden der acht `T`-Großbäume verwendet diesen
  Node. `government_glass` ist eine helle, kollisionsaktive, unzerstörbare und
  unbesprühbare Glasfront mit Licht 3 für die geschlossene Kanzleramtstür.
  `government_door_lower` und `government_door_upper` verwenden die vorhandenen
  zweiteiligen Haustürtexturen, sind ebenso unzerstörbar und kollisionsaktiv
  und bilden 22 geschlossene Türpaare an den Straßenseiten der H-Gebäude.
  `government_water` ist ein eigener nicht begehbarer, unbesprühbarer
  Flüssigkeits-Node mit Licht 4. Vier `government_warning_*`-Nodes schneiden
  das 128×128-Warnschild über `[sheet:2x2:x,y]` auf zwei Nodes Breite und Höhe;
  die +Z-Seite zeigt nach Süden und ihre U-Achse läuft entgegen der Welt-X-
  Achse. Alle vier leuchten mit 4 und sind unzerstörbar sowie unbesprühbar.
  Je acht `government_flag_blue_*`- und `government_flag_black_*`-Nodes setzen
  die beiden 128×256-Fahnenatlanten als 2×4-Wandbilder auf y=7..10 zusammen;
  von Süden aus gesehen hängt schwarz links und blau rechts neben der
  halb hohen Glastür. Der Kanzleramtskubus und alle H-Gebäude verwenden diese
  hellen Regierungsmaterialien einschließlich `government_roof` an ihren
  Außenhüllen; nur die eigentliche Levelbegrenzung bleibt aus `perimeter`.
  Die zehn verstreuten `lantern_on`-Nodes sind entfernt.
  `tools/gen_regierung_texturen.py` erzeugt alle elf PNGs
  und SVG-Wrapper
  deterministisch ohne externe Bildquelle oder Systemfont. Herkunft und
  Referenzlizenzen stehen in `../../docs/textur-beispiele/regierung/QUELLE.md`.

Die Altstadt-Fachwerk-, Fenster- und Türtexturen sind eigene
Vektorzeichnungen ohne SharpNet- oder sonstige Fremdquelle. Sie greifen den
Stil der vom User gelieferten Fotovorlage auf, ohne Bildpixel zu übernehmen;
Details stehen in `../../docs/TEXTURE_SOURCES.md`.

Die Plattenbaufassade ist ebenfalls eine Ableitung einer vom User
gelieferten Vorlage, aber keine eigene Vektorzeichnung. Der Upload enthielt
keine Lizenzmetadaten. Der User hat danach **"Ribbed concrete 2" von Firkin**,
https://openclipart.org/detail/265264/ribbed-concrete2, als externe Quelle
identifiziert; die Detailseite nennt **CC0 1.0** und den Hinweis auf
scouser/opengameart.org. Upload und Download haben je 32.402 Pfade, sind aber
nicht byteidentisch; der Bildabgleich stützt die Zuordnung, ohne eine
vollständige Bearbeitungskette oder Pixelidentität zu behaupten.
Herkunft, Hashes, Lizenznachweis und Transformationskette stehen in
`../../docs/textur-beispiele/plattenbau/QUELLE.md`; eine SharpNet-Herkunft
wird nicht angenommen.

Beschreibungen sind übersetzt (`locale/*.de.tr`, Englisch = Quellsprache im Code).
