# Mods im Spiel K-Agitator

Das Spiel besteht aus fünf Mods. Lade-Reihenfolge über `mod.conf`-Dependencies:

| Mod | Aufgabe | Depends |
|---|---|---|
| `agitator_nodes` | Stadt-Bausteine: Strassen, Fassaden, Mauern, Laternen, Werbetafeln | – |
| `agitator_mapgen` | Baut die Level-Inseln aus `levels/level<N>.txt` und setzt Spawns | `agitator_nodes` |
| `tag_agitator` | Kern-Gameplay: Spraydose, Graffiti, Polizei, Maler, Passanten-Modus, HUD | – (`default` optional) |
| `agitator_npcs` | Passanten-NPCs (traurig → glücklich am Graffiti) | `agitator_nodes`, `tag_agitator`, `agitator_mapgen` |
| `agitator_core` | Level-Zustandsmaschine: Zeitlimit, Symbol-Ziel, Level-Menü, HUD, Sieg/Niederlage | alle oben |

Details je Mod: `README.md` im jeweiligen Ordner. Technische Fallstricke und
Design-Entscheidungen gesammelt: `docs/TECHNISCHES_SPEC.md`.

Alle Spieler-Texte der Mods mit Textdomain sind zweisprachig (deutsche
Quellstrings, `locale/*.tr` für Englisch). `agitator_mapgen` und
`agitator_npcs` haben keine Spieler-Texte und daher keine Locales. Dazu
gibt es eine README pro Mod.
