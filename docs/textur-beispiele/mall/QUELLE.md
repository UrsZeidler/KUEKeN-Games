# Shopping-Mall-Texturen – Quelle und Reproduktion

## Herkunft

Alle neun `agitator_mall_*`-Texturen sind originale, für das KUEKeN-Projekt
erstellte geometrische Grafiken. Es gibt keine externe Bildquelle, keine
übernommenen Bildpixel und keine Fremdlizenzmetadaten. Boden, Wand, Decke,
Bank, Produkte und Lichtpanels bestehen aus wenigen geometrischen Flächen und
Farben. Die Glassorten enthalten eigene Rahmen, Transparenzen und Reflexionen.

## Datei-Hashes

| Datei | Bytes | SHA-256 |
|---|---:|---|
| `agitator_mall_floor.png` | 229 | `617cd6e775792d39fcf2516449ba9ea03ff6b6adb5023877f26e243ace7d078b` |
| `agitator_mall_floor.svg` | 609 | `d00ac47c1b12a9e3f5f76f0e1bcaf90561113e8f6514d46c6962284aa3b6708c` |
| `agitator_mall_wall.png` | 202 | `8bf02b40f4ad47bcf47e3ba8b2a045ae67d8529fae8416b47b7054703e9244fd` |
| `agitator_mall_wall.svg` | 575 | `e5fbeee67124cf79aec0b3becada58a5cc2858de7b719862d4536ca9ca42a874` |
| `agitator_mall_ceiling.png` | 212 | `6434ede8320634f3cf14775fabdf3dc497b11518ab3dfa4c8ab28e108e7f5389` |
| `agitator_mall_ceiling.svg` | 584 | `1f7e6d0ad7c4a4e18640a9afc008540d67dfc2cef7025f3d18c7878aed2c3831` |
| `agitator_mall_glass.png` | 383 | `aa612bb776dfc4d0a81fa6558e1bd0f258d737f552c9601fbea1e6b3fe66d5d1` |
| `agitator_mall_glass.svg` | 853 | `f44f576eaf1e20c92168d4e84bc974de4d8cdeb9db9e4081be425e91ffe55914` |
| `agitator_mall_glass_lit.png` | 444 | `23600471975c7633210e0bf37e4a80a0b83369e6e93dbd7b1d13a2041b79c9e1` |
| `agitator_mall_glass_lit.svg` | 970 | `1fbefc30a75aca474ea4d0e5092917439c6963cb5c308ce3d8de6ca2fc83daa1` |
| `agitator_mall_bench.png` | 232 | `4b31e092519cf4c2006089c8f043f4a79abbd85c8b9f12f33326d80be1df8831` |
| `agitator_mall_bench.svg` | 618 | `b84eeb57697cc1d89ee8da93254b9639f775ea9dd554517caef97f984efb26fb` |
| `agitator_mall_product.png` | 280 | `b314dc749f4163cab51f61e39ee25c3ba1b16e0b97443748b9b533e5a3bbc405` |
| `agitator_mall_product.svg` | 685 | `d24bce22fb8aae884660b077cb84f16ab4cba66bed98c3b4af86f898e14cd892` |
| `agitator_mall_light.png` | 202 | `ec06ae66889b887eda4a07c0faa0b8d359b7b009313cbf7aa0255cc1ffedbf70` |
| `agitator_mall_light.svg` | 577 | `8944891fff062c91c7c329939ff61c29aadc89d3ef8d4bf44e8a261af29f8e0d` |
| `agitator_mall_light_dim.png` | 205 | `475887033c1cb4b9d42661be2d27a0b7f5aaa36371b7216c193405add73702d6` |
| `agitator_mall_light_dim.svg` | 602 | `4803a5f11d25ef6b949e23af02cf260c2d48ee8b2be9d2d05a66b9d5e81d6cfd` |

Alle Pfade liegen unter `mods/agitator_nodes/textures/`.

## Transformationskette

1. Jede Textur wird als 64×64-RGBA-Bild mit `PIL.ImageDraw` aus Rechtecken,
   Linien und Polygonen gezeichnet.
2. Die opaken Materialien werden mit `Image.Quantize.MEDIANCUT` auf höchstens
   16 Farben ohne Dithering reduziert; die finalen Bilder verwenden tatsächlich
   zwischen drei und neun Farben.
3. Das normale Glas besitzt Alpha-Werte 55, 90, 180 und 255. Die finale
   beleuchtete Variante verwendet 35, 75, 220 und 255, einen warmen hellen
   Rahmen und dünnere Reflexionen. Produkte bleiben dadurch hinter beiden
   Scheiben sichtbar.
4. `gen_textures.write_png` schreibt das deterministische PNG. Sein Inhalt wird
   base64-codiert und zusammen mit Titel und Beschreibung in einen SVG-Wrapper
   eingebettet.
5. `python3 tools/gen_mall_texturen.py` dekodiert jeden Wrapper über
   `gen_industrie_texturen.generate` und schreibt das PNG mit
   `gen_textures.write_png` byteidentisch neu.

Die Tests pinnen Reproduktion, 64×64-Größe, höchstens 16 Farben,
Alpha-Transparenz der Glassorten, eigene Quellenangaben und das Fehlen von
`<path>`-Elementen. Ein Kontaktbogen aller neun Texturen zeigte keine
Materialartefakte. Ein separater Vergleich mit identischen Produkten hinter
beiden Scheiben bestätigte deren Sichtbarkeit und den eindeutigen Helligkeitsunterschied
der beleuchteten Variante.

Im Spiel verwenden `mall_glass` und `mall_glass_lit` `glasslike`,
`use_texture_alpha`, volle Kollision und Unzerstörbarkeit; die beleuchtete
Variante hat `light_source = 8`. Statische und flackernde Deckenlights nutzen
die hellen und gedimmten Paneltexturen.
