# agitator_nodes — Stadt-Bausteine

Die Node-Palette der Stadt im Stil des Amenaza-Beispiels: Strassen, Bordsteine,
Kopfsteinpflaster, Häuser (Sockel/Fassaden/Fenster/Gesims/Dach), Mauern,
Laternen, Bäume, Rasen.

## Aufbau

- Alle Nodes entstehen über den Helfer `city_node(name, description, texture, extra)`
  — einheitliche Registrierung inkl. deutscher Beschreibung per `S()`.
- **Laternen:** `lantern_post` (Mast, begehbar, schmale Node-Box gegen Tunneling)
  und `lantern_on` (`light_source = 14` — einzelne Laterne leuchtet weit).
- **Werbetafeln:** drei staatliche Propaganda-Poster (Regierung, Meldung,
  Sprühwarnung) als doppelseitige Nodeboxen. `gen_billboards.py` erzeugt
  ihre Texturen; der Mapgen platziert die Nodes zufällig an Hauswänden.
  Die Nodebox-UV-Falle (Poster steht kopf) ist im Quelltext dokumentiert —
  Paneel vertikal zentriert im Node.

## Texturen

Die Stadt-Texturen sind überwiegend 64×64 und stammen vollständig oder
teilweise aus dem Texturenpack **SharpNet Photo-Realism** (Unlicense); die
Werbetafel-Poster sind eigens generierte 256×256-PNGs. Herkunftstabelle und Regeneration:
`../../docs/TEXTURE_SOURCES.md`, `tools/upgrade_city_textures.py`.

Beschreibungen sind übersetzt (`locale/*.tr`, Deutsch = Quellsprache).
