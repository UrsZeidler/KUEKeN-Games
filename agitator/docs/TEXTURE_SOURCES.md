# Stadt-Texturen: Herkunft und Generator

Die 64x64-Node-Texturen in `mods/agitator_nodes/textures/` stammen aus dem
Texturenpack **SharpNet Photo-Realism** (64px):

https://github.com/Sharpik/Minetest-SharpNet-Photo-Realism-Texturespack

Das Pack ist Public Domain (Unlicense, siehe `LICENSE` im Pack) – die
Texturen duerfen frei kopiert, veraendert und umbenannt werden. Vorher waren
alle Node-Texturen 16x16 und wurden prozedural generiert.

## Regeneration

`python3 tools/upgrade_city_textures.py /pfad/zum/sharpnet-pack`
(aus `agitator/`, benoetigt Pillow). Das Skript schreibt alle Dateien
unverraenderter Namen nach `mods/agitator_nodes/textures/`.

## Direkte Kopien (auf 64x64 skaliert)

| Agitator-Datei | SharpNet-Quelle |
|---|---|
| agitator_asphalt.png | streets/streets_asphalt.png |
| agitator_cobble.png | default/default_cobble.png |
| agitator_sidewalk.png | streets/streets_sidewalk.png |
| agitator_base.png | streets/streets_concrete.png |
| agitator_grass.png | default/default_grass.png |
| agitator_tree_trunk.png | default/default_tree.png |
| agitator_tree_leaves.png | default/default_leaves.png |
| agitator_courtyard.png | default/default_gravel.png |

## Abgeleitete Texturen (aus den SharpNet-Basen)

| Agitator-Datei | Basis | Bearbeitung |
|---|---|---|
| agitator_wall.png | default_stone | auf 78 % abgedunkelt (Perimeter-Mauer) |
| agitator_wall_cream.png | default_brick | Tint creme (235,220,185) |
| agitator_wall_ochre.png | default_brick | Tint ocker (200,140,40) |
| agitator_wall_terra.png | default_brick | Tint terrakotta (180,90,60) |
| agitator_wall_slate.png | default_brick | Tint schiefer (95,105,115) |
| agitator_facade.png | streets_concrete | warmer Putz-Tint |
| agitator_facade2.png | streets_concrete | dunklerer Putz-Tint |
| agitator_cobble_trim.png | default_cobble | abgedunkelt + dunkler Rand (68 %) |
| agitator_curb.png | streets_concrete | helle Oberkante, dunkle Unterkante |
| agitator_cornice.png | default_stone_block | Schattenkante oben, Lichtkante unten |
| agitator_rusticated.png | default_stone | horizontale Fugen alle 8 px |
| agitator_roof.png | default_wood | Dachziegel-Tint + Schindelmuster |
| agitator_window.png | default_obsidian_glass | halbtransparentes Glas + dunkler Holzrahmen |
| agitator_window_lit.png | default_obsidian_glass | warmes Licht + Rahmen (+60 Helligkeit) |
| agitator_lantern_post.png | default_wood | dunkler Pfahl mit Kante |
| agitator_lantern_on.png | (neu) | Laterne mit warmem Kern |
| agitator_street_line.png | streets_asphalt | weisse gestrichelte Mittellinie |

## Nicht veraendert

- Skins (`person_*`, `player_hoodie*`): 64x64-UV-Mapping von `person.b3d`,
  weiter von `tools/gen_textures.py` erzeugt.
- `spray_can` / Polizei-SVGs: eigene Grafiken.
- Minimap-Texturen: von `tools/gen_minimap.py` erzeugt.
- `symbol_100mm.png`, `hud_bar.png`: Graffiti-Decal / HUD.
