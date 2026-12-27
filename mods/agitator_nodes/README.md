# agitator_nodes — Stadt-Bausteine

Die Node-Palette der Stadt im Stil des Amenaza-Beispiels: Strassen, Bordsteine,
Kopfsteinpflaster, Häuser (Sockel/Fassaden/Fenster/Gesims/Dach), Mauern,
Laternen, Bäume, Rasen.

## Aufbau

- Alle Nodes entstehen über den Helfer `city_node(name, description, texture, extra)`
  — einheitliche Registrierung inkl. deutscher Beschreibung per `S()`.
- **Laternen:** `lantern_post` (Mast, begehbar, schmale Node-Box gegen Tunneling)
  und `lantern_on` (`light_source = 14` — einzelne Laterne leuchtet weit).
- **Werbetafeln (Issue #90):** drei staatliche Propaganda-Poster
  (Regierung, Meldung, Sprühwarnung) als **volle Blöcke in der Hauswand** —
  der Mapgen ersetzt damit die Fassadenzelle auf `ground_y + 2`, die
  Poster-Fläche zeigt zur Straße (Node-Name-Suffix = Straßenseite).
  `gen_billboards.py` erzeugt die Texturen. Sprühen verhält sich wie auf
  jeder Wand: `pointed_thing.under` ist die Poster-Zelle, das Decal landet
  1 cm vor der Poster-Fläche.

## Texturen

Die Stadt-Texturen sind überwiegend 64×64 und stammen vollständig oder
teilweise aus dem Texturenpack **SharpNet Photo-Realism** (Unlicense); die
Werbetafel-Poster sind eigens generierte 256×256-PNGs. Herkunftstabelle und Regeneration:
`../../docs/TEXTURE_SOURCES.md`, `tools/upgrade_city_textures.py`.

- **Industrie-Skin (Issue #104):** `concrete` (Betonplatten), `gravel`
  (Schotter), `factory_wall` (Klinker), `gate_metal` (Hallentor),
  `roof_shed` (Sheddach) - Materialien des Level-Skins `industrie`.
  Texturen aus den SVG-Quellen nebenan via `tools/gen_industrie_texturen.py`.
  Betonplatte abgeleitet aus "Concrete texture" von rejon/Openclipart
  (Public Domain) - Quelle in `../../docs/TEXTURE_SOURCES.md`.

Beschreibungen sind übersetzt (`locale/*.tr`, Deutsch = Quellsprache).
