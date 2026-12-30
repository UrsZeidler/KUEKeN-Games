# agitator_nodes — Stadt-Bausteine

Die Node-Palette der Stadt im Stil des Amenaza-Beispiels: Strassen, Bordsteine,
Kopfsteinpflaster, Häuser (Sockel/Fassaden/Fenster/Gesims/Dach), Mauern,
Laternen, Bäume, Rasen.

## Aufbau

- Alle Nodes entstehen über den Helfer `city_node(name, description, texture, extra)`
  — einheitliche Registrierung inkl. deutscher Beschreibung per `S()`.
- **Haustüren:** `door_lower` und `door_upper` sind solide volle Nodes mit
  eigener zweiteiliger Holz-/Steintextur. Level 6 setzt sie mit
  `house_doors: closed` nach den Postern ein; andere Level behalten offene
  Türen. SVG-Quellen und PNGs erzeugt `tools/gen_altstadt_texturen.py`.
- **Altstadt-Fachwerk:** `fachwerk` ist eine helle Putzfassade mit warmen
  Brauntönen und diagonalen Streben. `window_altstadt`, `window_altstadt_curtain`,
  `window_altstadt_dark` und `window_altstadt_lit` bieten klare Scheiben,
  Vorhänge, dunkle Reflexionen und warmes Licht (`light_source = 6`). Level 6
  setzt die Fenster auf y=3 und y=7 seiner zwei Geschosse.
- **Plattenbaufassade:** `plattenbau` ist eine auf 64×64 reduzierte Ableitung
  der vom User gelieferten RibbedConcrete2-Vorlage mit 16 Farben und dezenten
  Plattenfugen. Level 7 verwendet den Node für H-Außenwände und
  S-Sprühflächen; `tools/gen_plattenbau_texturen.py` reproduziert das PNG aus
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
  64×64-Texturen. `mall_glass` und `mall_glass_lit` sind transparente
  `glasslike`-Nodes mit voller Kollision und Unzerstörbarkeit; die beleuchtete
  Variante hat `light_source = 8`; beide tragen `shop_window = 1` für den
  stillen Ladenalarm. `mall_water` ist ein nicht begehbarer
  Flüssigkeits-Node (`liquidtype = "source"`, `walkable = false`,
  `paramtype = "light"`, `light_source = 6`) und liegt im Mittelstreifen zwei
  Nodes tief; das Wasser selbst hellt seine Umgebung auf. Die Mall verwendet
  für 350 `E`-Wasserzaun- und 72 `G`-Brückengeländerzellen denselben transparenten, voll kollisions-
  aktiven und nicht kletterbaren `fence`-Node wie das Stadion, in der Mall aber
  nur auf y=1..2; y=3..10 bleibt frei. Eine zusätzliche Mall-Zauntextur ist
  nicht nötig. Die Lampen stehen nicht in der Kartendatei: Der Mapgen setzt auf
  begehbaren Zellen mit geradem `x` und `z` ein Panel auf y=10. `mall_light`
  leuchtet statisch mit 14; die nach ihrer Rasterposition ausgewählten
  `mall_light_flicker`-Panels schalten per deterministischem ABM zwischen
  `mall_light_flicker` (14) und `mall_light_dim` (6), ohne `math.random` zu
  verbrauchen. 14 ist das Luanti-Maximum; die Übersichtskarte zeigt die
  prozeduralen Deckenlampen nicht. `tools/gen_mall_texturen.py` reproduziert
  alle elf PNGs aus den danebenstehenden SVG-Wrappern. Die 20 Leuchtreklamen
  bestehen aus 558 Node-Varianten mit voller Kollision; sie sind unzerstörbar.
  Statische Schilder leuchten mit 6, zwei Pulse wechseln zwischen 8 und 4,
  zwei Textwechsel bleiben bei 6. Nur die Gangseite `xp` beziehungsweise `xn`
  trägt den Atlas-Ausschnitt, alle anderen Flächen bleiben Mall-Wand.
  `tools/gen_mall_schilder.py` erzeugt 24 opake Atlanten mit höchstens 16
  Farben, ihre SVG-Wrapper und `mall_schilder.lua`. Die Node-Tiles verwenden
  `[sheet]`; vier ABMs schalten ohne `math.random`. Sechs Namen verwenden echte
  Umlaute: `font_text()` liefert die Grundbuchstaben und `draw_sign_text()`
  ergänzt deren zwei Punkte, ohne eine systemabhängige Zusatzschrift zu
  benötigen. `mall_schilder.lua` wird als UTF-8 geschrieben. Die Mapgen-
  Kachelfolge läuft auf `xp` mit z und auf `xn` entgegen z.

Die Altstadt-Fachwerk-, Fenster- und Türtexturen sind eigene
Vektorzeichnungen ohne SharpNet- oder sonstige Fremdquelle. Sie greifen den
Stil der vom User gelieferten Fotovorlage auf, ohne Bildpixel zu übernehmen;
Details stehen in `../../docs/TEXTURE_SOURCES.md`.

Die Plattenbaufassade ist ebenfalls eine Ableitung einer vom User
gelieferten Vorlage, aber keine eigene Vektorzeichnung. Der Upload enthielt
keine Lizenzmetadaten; Herkunft, Hash und Transformationskette stehen in
`../../docs/textur-beispiele/plattenbau/QUELLE.md`. Es wird keine CC0- oder
SharpNet-Herkunft angenommen.

Beschreibungen sind übersetzt (`locale/*.tr`, Deutsch = Quellsprache).
