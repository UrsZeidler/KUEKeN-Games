# Shopping-Mall-Texturen – Quelle und Reproduktion

## Herkunft

Die elf ursprünglichen `agitator_mall_*`-Materialtexturen sind originale, für
das KUEKeN-Projekt erstellte geometrische Grafiken. Es gibt keine externe Bildquelle, keine
übernommenen Bildpixel und keine Fremdlizenzmetadaten. Boden, Wand, Decke,
Bank, Produkte, Brücke, Wasser und Lichtpanels bestehen aus wenigen
geometrischen Flächen, Linien und Farben. Die Glassorten enthalten eigene
Rahmen, Transparenzen und Reflexionen.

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
| `agitator_mall_bridge.png` | 232 | `d291c2c97e1aedc2cde97a0c9a6c38750209e0cecb79166a50b841d2f8de3b76` |
| `agitator_mall_bridge.svg` | 575 | `e9c5bbd1096575682f2f641a91b606ce8b8bc4dc87356dd9df8a95237421225c` |
| `agitator_mall_water.png` | 410 | `9415029eff3c3d7bc83f5f4a30fa80ac34728aa9ff49e434223ad9d6d0906238` |
| `agitator_mall_water.svg` | 810 | `65d418267a70fe35b7d95c17be8ebb499eeac15beb70fa9972b24d0b454fee48` |
| `agitator_mall_light.png` | 202 | `ec06ae66889b887eda4a07c0faa0b8d359b7b009313cbf7aa0255cc1ffedbf70` |
| `agitator_mall_light.svg` | 577 | `8944891fff062c91c7c329939ff61c29aadc89d3ef8d4bf44e8a261af29f8e0d` |
| `agitator_mall_light_dim.png` | 205 | `475887033c1cb4b9d42661be2d27a0b7f5aaa36371b7216c193405add73702d6` |
| `agitator_mall_light_dim.svg` | 602 | `4803a5f11d25ef6b949e23af02cf260c2d48ee8b2be9d2d05a66b9d5e81d6cfd` |

Alle Pfade liegen unter `mods/agitator_nodes/textures/`.

## Transformationskette

1. Jede Textur wird als 64×64-RGBA-Bild mit `PIL.ImageDraw` aus Rechtecken,
   Linien und Polygonen gezeichnet. Die Wasserwellen verwenden zusätzlich
   deterministische Sinuspunkte; die Brücke besteht aus Holzplanken,
   Metallkanten und kleinen Beschlägen.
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
`<path>`-Elementen. Ein Kontaktbogen aller elf Texturen zeigte keine
Materialartefakte; Wasser und Holzbrücken sind eindeutig erkennbar. Ein
separater Vergleich mit identischen Produkten hinter beiden Scheiben bestätigt
deren Sichtbarkeit und den eindeutigen Helligkeitsunterschied der beleuchteten
Variante. Die Minimap-Prüfung bestätigte außerdem ausreichende Kontraste für
Wasser, Längsgänge und die drei Brücken. Die spätere Zaunrevision wurde ebenfalls
bildgeprüft: `E`-Wasserzäune und `G`-Brückengeländer sind als durchgehende
Linien erkennbar, die begehbaren Brückenmitten bleiben sichtbar. Die aktuelle
Übersichtskarte lässt die prozeduralen Deckenlampen vollständig weg; die
Bildprüfung und der zellgenaue Palettenvergleich bestätigen die ruhige
Darstellung.

Im Spiel verwenden `mall_glass` und `mall_glass_lit` `glasslike`,
`use_texture_alpha`, volle Kollision und Unzerstörbarkeit; die beleuchtete
Variante hat `light_source = 8`. `mall_water` verwendet `drawtype = "liquid"`,
`liquidtype = "source"`, `walkable = false`, `paramtype = "light"` und
`light_source = 6` auf y=-1 und y=0. `mall_bridge`
ist voll kollisionsaktiv und unzerstörbar. Statische und flackernde Deckenlights
nutzen die hellen und gedimmten Paneltexturen auf y=10 unter der Decke auf
y=11. Die 3.393 Lampen werden ohne Kartenzeichen prozedural im 2er-Raster
platziert; 2.971 sind statisch und 422 flackern. Helle Panels nutzen maximal
14, das gedimmte Panel 6; die Übersichtskarte zeigt diese Lampen nicht. Für
die 422 `E`/`G`-Zaunzellen wird keine zwölfte Mall-Textur erzeugt: Sie verwenden denselben
kollisionsaktiven `agitator_fence.png`-Node wie das Stadion, in der Mall nur auf
y=1..2; die Zahl dieser elf Materialtexturen und ihrer 22 Hashes bleibt
unverändert.

## Leuchtreklamen nach User-Vorlage

Die vom User selbst erstellte Datei
`blinkende-laden-schilder-40-animierte-schilder.svg` dient als Gestaltungsvorlage.
Ihr SHA-256 ist
`dae4faf628b2395a86ce4c2e14f89e056bd024c4d5c13e77e4e91fd25c1c5cd6`.
Die enthaltenen C2PA-Angaben werden als Herkunftsmetadaten dokumentiert, nicht
als Lizenz interpretiert; der User hat die Vorlage selbst erstellt und ihre
Verwendung ausdrücklich freigegeben. Eine externe Bildquelle wurde nicht
übernommen.

1. `tools/gen_mall_schilder.py` wählt 20 der 40 Motive aus und ordnet sie den
   20 Hauptfronten aus `gen_mall.SHOP_SEGMENTS` zu. Die Schilder sind zentriert,
   zwei Nodes hoch und höchstens zwölf Nodes breit; die fünf langen Namen
   erhalten zwei Zeilen.
2. Die Schildertexte werden mit der PIL-Standardfont gezeichnet. Da diese Font
   ÄÖÜäöü durch Ersatzkästchen ersetzt, liefert `font_text()` die
   Grundbuchstaben und `draw_sign_text()` ergänzt zwei Punkte pro Umlaut. Sechs
   Namen verwenden echte Umlaute, zum Beispiel `PFEFFERMÜHLE` und
   `BÄCKEREI BRÜMMER`. Der Validator akzeptiert ASCII und ÄÖÜäöü; andere
   Zeichen weist er zurück, statt Ersatzkästchen zu erzeugen.
3. Es entstehen 20 Basis-Atlanten, zwei gedimmte Pulse und zwei Alternativtexte,
   zusammen 24 opake RGBA-Atlanten. Jeder wird mit `Image.Quantize.MEDIANCUT`
   auf höchstens 16 Farben ohne Dithering reduziert. Die Größen betragen
   640×128, 704×128 oder 768×128 Pixel.
4. `gen_textures.write_png` schreibt die PNGs deterministisch. Jedes PNG wird
   base64-codiert und mit Titel und Herkunftshinweis in einen SVG-Wrapper
   eingebettet. Derselbe Lauf schreibt `mods/agitator_nodes/mall_schilder.lua`
   mit Namen, Positionen, Lichtwerten und Animationsphasen als UTF-8.
5. Die Nodes verwenden `[sheet:<breite>x2:<x>,<y>]` für ihre 64×64-Kacheln.
   Gemäß den UV-Achsen aus Luanti 5.18.1 läuft die Mapgen-Folge auf `xp` mit z
   und auf `xn` entgegen z; Bildoben liegt auf y=6, Bildunten auf y=5.
   Sechzehn Schilder bleiben statisch; L01 und L06 pulsieren zwischen
   `light_source = 8` und 4, L03 und R02 wechseln den Text bei Lichtstufe 6.
   Vier ABMs arbeiten ohne `math.random`.

Die Tests pinnen alle 20 Positionen, 468 Basis-Nodes, 558 Node-Varianten,
24 Atlanten, höchstens 16 Farben, opake Pixel, unterstützte Zeichen, echte
Umlautpixel und die byteidentische Reproduktion aller 48 PNG-/SVG-Dateien sowie
der Lua-Datei. Feste Eck-Kacheln pinnen zusätzlich `xp` mit z und `xn` entgegen
z. Eine gemeinsame Bildprüfung aller 24 Atlanten fand keine abgeschnittenen oder
unleserlichen Texte; die acht von der Umlautrevision betroffenen Zustände wurden
erneut geprüft. Alle Umlautpunkte sind lesbar, es gibt keine Ersatzkästchen.

## Native Rückmeldung und Korrektur

Der User-Screenshot `grafik.png` mit SHA-256
`dd48c955e4d9eb08f2c918f72e676570f24b733a7f7656a3674c4a2dfd5aff50`
zeigte zerschnittene und gespiegelte Schildertexte sowie das Fehlen der Umlaute.
Die Prüfung der Luanti-5.18.1-Quellen `content_mapblock.cpp` und
`imagesource.cpp` bestätigte die `[sheet]`-Syntax und legte die vertauschte
z-Zuordnung als Ursache der Richtungsfehler offen. Korrigiert wurden deshalb die
Mapgen-Zuordnung und die Umlauterzeugung, nicht der dokumentierte Modifier.
Ein erneuter nativer Playtest für beide Gangseiten steht noch aus.
