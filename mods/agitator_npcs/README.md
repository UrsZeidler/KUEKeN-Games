# agitator_npcs — Passanten

Die Stadtbewohner als NPCs (`person.b3d`, Minecraft-Skin-Layout, 256×256-Skins).

## Verhalten

- **Traurige Passanten** laufen ziellos durch die Strassen.
- **Am Graffiti:** kommen sie an einem Symbol vorbei, werden sie aufgehellt und
  glücklich — andere Skin-Variante (fünf traurige, fünf glückliche Skins, je männlich/weiblich).
- **Gefangene Spieler** erscheinen im Passanten-Modus mit Passanten-Look
  (steuert `tag_agitator`'s `captured.lua` — dieser Mod stellt nur Look/Animation).
- Spawn-Punkte setzt der Mapgen aus den `N`-Markern der Level-Karte.
- Spawns und Wanderziele brauchen freien Fuss- und Kopfraum, tragenden Boden
  und muessen innerhalb der Karte liegen. Heimat und Ziel muessen ausserdem in
  derselben vom `P`-Spielerspawn aus per Voxel-BFS erreichbaren Komponente
  liegen. So werden geschlossene Innenraeume und Kartenränder abgelehnt.
- Auch das sechs Nodes weit gesetzte Ausweichziel nach einer 90-Grad-Drehung
  durchläuft dieselbe Reachability-Prüfung.
- Nodes mit `npc_blocked = 1` gelten für diese Navigation nicht als begehbar.
  Der geschützte Rasen in Level 10 bleibt dadurch für Spieler betretbar, wird
  aber bei NPC-Spawns, Wanderzielen und Ausweichzielen abgelehnt.
- `move_step()` prüft vor jeder Velocity-Setzung auch den tragenden Node unter
  der Frontzelle auf `npc_blocked`. Diese Sperre gilt ebenfalls nach einer
  90-Grad-Ausweichung und nach Zielwechseln; ein 200-Schritte-Bewegungstest
  integriert die reale `on_step`-Velocity und überwacht jeden Bodennode.
- Die Reachability wird pro Level gecacht und bei `spawn_civilians` invalidiert.
  Ist kein Ziel erreichbar, wird die validierte Heimat oder die aktuelle
  Position als Fallback verwendet.

## Abhängigkeiten

`agitator_nodes` (Boden/Nodes), `tag_agitator` (Graffiti-Zustand),
`agitator_mapgen` (Spawn-Punkte).
