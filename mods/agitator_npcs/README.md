# agitator_npcs — Passanten

Die Stadtbewohner als NPCs (`person.b3d`, Minecraft-Skin-Layout, 256×256-Skins).

## Verhalten

- **Traurige Passanten** laufen ziellos durch die Strassen.
- **Am Graffiti:** kommen sie an einem Symbol vorbei, werden sie aufgehellt und
  glücklich — andere Skin-Variante (fünf traurige, fünf glückliche Skins, je männlich/weiblich).
- **Gefangene Spieler** erscheinen im Passanten-Modus mit Passanten-Look
  (steuert `tag_agitator`'s `captured.lua` — dieser Mod stellt nur Look/Animation).
- Spawn-Punkte setzt der Mapgen aus den `N`-Markern der Level-Karte.

## Abhängigkeiten

`agitator_nodes` (Boden/Nodes), `tag_agitator` (Graffiti-Zustand),
`agitator_mapgen` (Spawn-Punkte).
