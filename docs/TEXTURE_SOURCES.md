# Stadt-Texturen: Herkunft und Generator

Die 64x64-Stadt-Texturen in `mods/agitator_nodes/textures/` stammen
überwiegend aus dem Texturenpack **SharpNet Photo-Realism** (64px). Eigens
generierte Werbetafel-Poster (256x256) sind nicht Teil des Packs:

https://github.com/Sharpik/Minetest-SharpNet-Photo-Realism-Texturespack

Das Pack ist Public Domain (Unlicense, siehe `LICENSE` im Pack) – die
Texturen duerfen frei kopiert, veraendert und umbenannt werden. Vorher waren
alle Node-Texturen 16x16 und wurden prozedural generiert.

## Regeneration

`python3 tools/upgrade_city_textures.py /pfad/zum/sharpnet-pack`
(aus dem Repo-Root, benoetigt Pillow). Das Skript schreibt alle Dateien
unverraenderter Namen nach `mods/agitator_nodes/textures/`.

Nur die Teppich-Texturen ohne Pack (Issue #28):
`python3 tools/upgrade_city_textures.py --carpet-only` – der Schalter
laeuft vor dem Pack-Laden und schreibt nur `agitator_carpet.png`,
`agitator_carpet_trim.png` und `agitator_carpet_ornament.png`
(byteidentisch zum Standardaufruf, fester Seed).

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

## Nicht veraendert (keine Fremdquellen)

- Skins (Passanten, Spieler, Maler, Polizei): eigene Generatoren als
  256x256-PNGs. `gen_textures.py` skaliert das 64x32-Logikraster mit
  Faktor 4 in die obere 256x128-Hälfte; die untere Hälfte bleibt
  transparent, weil `person.b3d` nur `v` in `[0, 0.5]` sampelt:
  - `tools/gen_textures.py` – Passanten (sad/happy, w/m), Spieler-Hoodie,
    Maler; mit Hi-Res-Details (Gesicht, Haar-Straehnen, Knopfleiste,
    Aermelbund, Haende, Schnuerschuhe, Stoff-Rauschen). Erzeugt seit dem
    64px-Update **keine** Node-Texturen mehr (dazu s. o.).
  - `tools/render_police_hires.py` – rendert `police_skin.svg` (solide
    Rechtecke) direkt auf 256x256 und baut `police_front.svg` als
    PIL-Nachbau auf 256x512 nach; `police_skin_f.png` (Polizistin) wird in
    `tools/gen_textures.py` aus der Hi-Res-Variante abgeleitet.
  - SVG-Quellen in `mods/tag_agitator/textures/` bleiben die Referenz.
- Werbetafeln: `tools/gen_billboards.py` erzeugt die drei Propaganda-Poster
  (256x256, Amtsstil mit Kopfband/Emblem/Fusszeile) und die Holz-Rahmen-
  Textur; Nodes `agitator_nodes:billboard_wall_{zn,zp,xn,xp}_*` (je eine
  pro Wandseite). Der Mapgen haengt sie automatisch zufaellig an
  Hauswaende (Wandzelle mit begehbarem Feld davor, kein Karten-Zeichen,
  keine Wandzellen mit Fenster im Band hh = 3). Nodebox-UV-Falle: Luanti
  5.8 baut die Textur-Fenster aus Box + Node-Position, V = 1 - (nodeY +
  boxY + 0.5) - eine Box ueber die volle Node-Hoehe schneidet das Bild
  in der Mitte durch und vertauscht die Haelften. Das Paneel liegt
  deshalb vertikal zentriert im Node (y -0.5..0.5); `align_style`
  aendert daran nichts.
- Minimap-Texturen: von `tools/gen_minimap.py` erzeugt.
- `symbol_100mm.png`, `hud_bar.png`: Graffiti-Decal / HUD.
- Lobby-Teppich (Issue #28, Review PR #62): `agitator_carpet.png`,
  `agitator_carpet_trim.png`, `agitator_carpet_ornament.png` – eigene
  reine PIL-Zeichnung **ohne SharpNet-Quelle**. Drei Varianten, damit
  die Lobby-Flaeche ein zusammenhaengender Teppich ist statt 81
  einzeln gerahmter Fliesen: nahtloses Grundgewebe (ohne Rahmen und
  Raute), Goldband fuer den Aussenring, Grundgewebe mit genau einer
  Raute fuer die Mitte. Generator `tools/upgrade_city_textures.py::
  carpet()` mit festem Seed (20261219, deterministisch); regeneration
  pack-unabhaengig ueber `--carpet-only` (s. o.).

## Industrie-Skin-Texturen (Issue #104/#103)

Sechs 64x64-Texturen fuer den Skin `industrie` (Level #103), erzeugt aus
den SVG-Quellen in `mods/agitator_nodes/textures/` durch
`python3 tools/gen_industrie_texturen.py` (deterministischer PIL-Rasterizer
bzw. base64-Dekodierung, Ausgabe ueber `gen_textures.write_png`;
Reproduzierbarkeits-, Quellenpixel- und SVG-Metadaten-Tests in
`tools/test_generators.py`):

| Agitator-Datei | Herkunft und Ableitung |
|---|---|
| agitator_concrete.png | **"Concrete texture" von rejon, Openclipart** - https://openclipart.org/detail/182001/concrete-texture (Kuenstler: https://openclipart.org/artist/rejon), **Public Domain**. Abgeleitet via `docs/textur-beispiele/industriebrache/beton_v2/ableiten.py` (Crop "oben" 716,300, LANCZOS auf 64x64, Offset-Blend nahtlos); Original + QUELLE.md liegen in `beton_v2/`. |
| agitator_gravel.png | **"Stones" von Firkin**, 22.10.2016, https://openclipart.org/detail/264715/stones, **CC0 1.0**. Die Detailseite nennt zusaetzlich "From an image on opengameart.org shared by Scouser". Ableitung in `schotter_v2/`: 512x512-Crop, Offset-Blend, LANCZOS auf 64x64. |
| agitator_factory_wall.png | Eigene prozedurale Detailgrafik aus `details_v2/beispiel_fabrikfassade_klinker.svg` (229 Formen, keine externe Bildquelle). |
| agitator_gate_metal.png | **"Ribbed concrete" von Firkin**, 29.10.2016, https://openclipart.org/detail/265263/ribbed-concrete, **CC0 1.0**. Die Detailseite nennt "From an image on opengameart.org shared by scouser". Ableitung in `hallentor_v2/`: 908x908-Crop mit acht Rippenperioden, Plateau-Blend und LANCZOS; Rahmen, Schrauben und Fugen sind eigene Ergaenzungen; ohne gelben Warnstreifen. |
| agitator_roof_shed.png | **"Corrugated asbestos" von Firkin**, 24.10.2016, https://openclipart.org/detail/264812/corrugated-asbestos, **CC0 1.0**. Die Detailseite nennt zusaetzlich "From an image on opengameart.org shared by Scouser". Ableitung in `sheddach_v2/`: 296x296-Crop mit acht Sickenperioden, Plateau-Blend und LANCZOS. |
| agitator_perimeter_brick.png | **"Old brick wall 3" von Firkin**, 24.10.2016, https://openclipart.org/detail/264781/old-brick-wall-3, **CC0 1.0**. Eigene Abstraktion in `alte_mauer/` mit 200 Rechtecken und 12 Fill-Farben statt 28.348 Originalpfaden. Als `perimeter_brick` unzerstoerbar registriert. |

Die Ableitungsskripte in den Ordnern `beton_v2`, `schotter_v2`,
`hallentor_v2` und `sheddach_v2` erzeugen nur noch die finalen PNG-/SVG-Paare.
Frühere Alternativvarianten, Kontaktbögen und Vorschaubilder sind entfernt.
Die finalen Quellen, vorhandenen Original-SVGs und `QUELLE.md`-Dateien bleiben
für Reproduktion und Lizenznachweis erhalten.

## Altstadt-Fachwerk, Fenster und Haustüren

`agitator_door_lower.png` und `agitator_door_upper.png` sind eigene
64x64-Vektorzeichnungen ohne externe Bildquelle. Die untere Hälfte enthält
Holzfelder und einen Messinggriff, die obere ein Vierfachfenster; Steinrahmen
und Holzplanken sind aufeinander abgestimmt. Level 6 setzt die beiden soliden
Nodes mit `house_doors: closed` nach den Werbetafeln ein. Level 10 verwendet
dieselben PNGs unverändert in den unzerstörbaren `government_door_*`-Nodes an
22 Straßenseiten; es entstehen keine neuen Texturdateien.

`agitator_fachwerk.png` sowie `agitator_window_altstadt.png`,
`agitator_window_altstadt_curtain.png`, `agitator_window_altstadt_dark.png`
und `agitator_window_altstadt_lit.png` sind ebenfalls eigene 64x64-
Vektorzeichnungen ohne externe Bildquelle. Sie übernehmen den Stil der vom
User gelieferten Fotovorlage – heller Putz, warmbraune Balken, weiße Sprossen,
Vorhänge und Glasreflexionen –, aber keine Bildpixel. Die Fachwerkfassade
nutzt Polygone für diagonale Streben; der gemeinsame SVG-Rasterizer in
`tools/gen_industrie_texturen.py` unterstützt diese jetzt neben Rechtecken,
Kreisen und Ellipsen.

`python3 tools/gen_altstadt_texturen.py` rasterisiert alle sieben SVG-Quellen
deterministisch über den gemeinsamen Rasterizer und
`gen_textures.write_png`. Reproduzierbarkeit, sichtbare Farbvarianten und
volle SVG-Formabdeckung sind in `tools/test_generators.py` gepinnt. Level 6
verwendet den Skin `altstadt` und setzt alle vier Fensterarten auf y=3 und
y=7; die Warmlichtvariante hat `light_source = 6`.

## Plattenbau-Fassade (Level 7)

`agitator_plattenbau.png` ist eine reduzierte Ableitung der vom User in
diesem Projekt hochgeladenen Datei `RibbedConcrete2.svg`. Das Original ist
1024×1024 groß, 6.216.164 Bytes schwer und enthält 32.402 `<path>`-Elemente;
sein SHA-256 lautet
`58d570e07c9873a81714bc0e0edb99ad58ff7c68a4820617fd047cbe88f3dfb0`.
Im Upload fehlten Lizenzmetadaten und eine externe Quellen-URL. Der User hat
anschließend **"Ribbed concrete 2" von Firkin**, 29.10.2016,
https://openclipart.org/detail/265264/ribbed-concrete2, als Quelle
identifiziert. Die Detailseite nennt **CC0 1.0** und "From an image on
opengameart.org shared by scouser". Der Download
(`https://openclipart.org/download/265264/RibbedConcrete2.svg`, 6.248.577
Bytes, SHA-256
`f4ba2a3dfef60e3a39098ad1146fca89411d482d6eef3ba808c1b529eeaa8a8c`)
enthält exakt wie der Upload 32.402 Pfade. Upload und Download sind trotzdem
nicht byteidentisch; ohne den nicht im Repo vorhandenen Upload ist keine
vollständige Bearbeitungskette oder Pixelidentität belegt. Die Zuordnung wird
durch die Nutzerangabe, die gleiche Pfadzahl und einen Bildabgleich mit
normalisierter Korrelation von etwa 0,971 gestützt. Eine SharpNet-Herkunft
wird nicht angenommen. Das Original ist nicht zusätzlich im Repo committet;
Herkunft, Lizenznachweis und Transformationskette sind in
`docs/textur-beispiele/plattenbau/QUELLE.md` festgehalten.

Die ausgewählte Ableitung „Fugen dezent“ skaliert mit LANCZOS auf 64×64,
wendet `UnsharpMask(radius=1.0, percent=60, threshold=2)` an, ergänzt dezente
Plattenfugen alle 16 Pixel (dunkle Fuge Alpha 55, helle Kante Alpha 27) und
quantisiert auf 16 Farben mit `Image.Quantize.MEDIANCUT` ohne Dithering.
Die produktive SVG-Datei ist ein 14.509 Bytes großer PNG-Wrapper ohne
Originalpfade; ihr SHA-256 ist
`79a63ed9f821d70716761e5f351796820f416d478fcc27405e68f0ae9fab94c9`.
Das eingebettete beziehungsweise separat erzeugte PNG ist 64×64 groß, hat
16 Farben und 3.423 Bytes; SHA-256:
`40be26acddc6e0be063651ae5474f1d760dd428d6e4557c209fdb4edb583962e`.
Eine Bildprüfung der 2×2-Kachel ergab keine konkreten Renderingfehler.

`python3 tools/gen_plattenbau_texturen.py` reproduziert das PNG
deterministisch aus dem committeten SVG-Wrapper über
`gen_industrie_texturen.generate` und `gen_textures.write_png`.
Reproduzierbarkeit, Größe, Farbzahl und das Fehlen von `<path>`-Elementen
sind in `tools/test_generators.py` gepinnt. Level 7 verwendet die Textur für
H-Außenwände und S-Sprühflächen im Skin `plattenbau`.

## Stadionzaun (Level 8)

`agitator_fence.png` ist eine originale geometrische Metallgittertextur des
KUEKeN-Projekts ohne externe Bildquelle. Die 64×64-RGBA-Textur ist 204 Bytes
groß und hat SHA-256
`bb6170c8b44ad7feacad643fac00041f74d9e9f081c16b640b936251514dea54`.
Drei vertikale und drei horizontale Streben in Dunkelgrau mit Highlight
formen ein transparentes Gitter. Der 646 Bytes große SVG-Wrapper hat SHA-256
`462dbf4902a57da174a2e77e68b93c6a46b60ef18c75d13b43e69d44a0325a7b`.
Herkunft und Transformationskette stehen in
`docs/textur-beispiele/stadion/QUELLE.md`.

`python3 tools/gen_stadion_texturen.py` reproduziert das PNG deterministisch
aus dem Wrapper über `gen_industrie_texturen.generate` und
`gen_textures.write_png`. Tests pinnen Reproduktion und Alpha-Transparenz.
Level 8 verwendet die Textur für den voll kollisionsaktiven und nicht
kletterbaren `fence`-Node: zwölf Nodes hoch um den Rasen sowie zwei Nodes auf
y=13–14 über 628 `Q`/`q`-Zellen der äußeren Rangkante. Wege, Trittflächen und
Sprühwände verwenden den oben dokumentierten Industrie-Beton; Rangkörper und
SprühSockel verwenden die reduzierte Plattenbau-Textur. Der Stadion-Skin
verwendet keine Schottertextur mehr.

## Shopping-Mall-Texturen (Level 9, Issue #88)

Die elf ursprünglichen Mall-Materialtexturen sind originale, für das
KUEKeN-Projekt erstellte 64×64-RGBA-Grafiken ohne externe Bildquelle. Neun
blieben bei den Glasrevisionen unverändert; beide Glassorten erzeugt
`gen_mall_texturen.py` jetzt als klare, einfarbige Transparentscheiben ohne
Rahmen, Kreuz oder Reflexionen. Normale Glasscheiben emittieren mit 3,
beleuchtete mit 10.

| Agitator-Datei | Inhalt |
|---|---|
| agitator_mall_floor.png | helle Großformatfliesen mit Fugen |
| agitator_mall_wall.png | helle Paneelwand mit türkisem Sockelband |
| agitator_mall_ceiling.png | helle Deckenkacheln |
| agitator_mall_glass.png | klare kühle Scheibe ohne Rahmen, Kreuz oder Reflexionen |
| agitator_mall_glass_lit.png | klare warme Scheibe ohne Rahmen, Kreuz oder Reflexionen |
| agitator_mall_bench.png | Holzplanken und Metallfüße |
| agitator_mall_product.png | bunte Bücherpakete auf Regalböden |
| agitator_mall_bridge.png | Holzplanken mit dunklen Metallkanten |
| agitator_mall_water.png | blaue Wasserfläche mit hellen Wellenlinien |
| agitator_mall_light.png | helles LED-Deckenpanel |
| agitator_mall_light_dim.png | gedimmtes LED-Deckenpanel |

Neun Material-PNGs dekodiert der Generator aus ihren PNG-Wrapper-SVGs; für
beide Glasvarianten erzeugt er nach der Größenprüfung des Original-Wrappers
ein einheitliches 64×64-Bild mit genau einer RGBA-Farbe. Tests pinnen
Reproduktion, Größe, Alpha < 255, das Fehlen von `<path>`-Elementen sowie
rahmen-, kreuz- und reflexionsfreie Zeilen, Spalten und Ränder. Dateihashes und die
Transformationskette stehen in `docs/textur-beispiele/mall/QUELLE.md`.
Wasser, Brücken, Zäune und Minimap blieben unverändert; die Wasseremission
liegt weiterhin bei 6.

### Leuchtreklamen

Für die 21 Leuchtreklamen erzeugt `tools/gen_mall_schilder.py` 25 opake
Atlanten mit höchstens 16 Farben, 25 SVG-Wrapper und die gemeinsame
`mall_schilder.lua`. Grundlage bleibt die vom User selbst erstellte SVG-Vorlage
`blinkende-laden-schilder-40-animierte-schilder.svg` mit SHA-256
`dae4faf628b2395a86ce4c2e14f89e056bd024c4d5c13e77e4e91fd25c1c5cd6`.
Der Standardhintergrund wurde von `(74,81,120)` auf `(82,90,130)` aufgehellt;
der Dimfaktor stieg von 0,70 auf 0,80. Siebzehn statische Schilder und zwei
Textwechsel leuchten mit 7, zwei Pulse zwischen 9 und 6. Das zusätzliche gelbe
R11 trägt exakt `Schuster - Schustar`, verwendet Hintergrund
`(250,198,55)` und Text `(45,35,20)` und sitzt über dem unveränderten R06 auf
y=7..8. Damit entstehen 492 Basis-Nodes und 582 Node-Varianten.

Sechs Namen verwenden echte Umlaute. Da die PIL-Standardfont ÄÖÜäöü durch
Ersatzkästchen ersetzt, liefert `font_text()` die Grundbuchstaben und
`draw_sign_text()` ergänzt zwei Punkte pro Umlaut; eine systemabhängige
Zusatzschrift ist nicht nötig. Der Validator akzeptiert ASCII und ÄÖÜäöü,
`mall_schilder.lua` wird als UTF-8 geschrieben. Die Mapgen-Folge läuft gemäß
den Luanti-UV-Achsen auf `xp` mit z und auf `xn` entgegen z. Alle 50 PNG-/SVG-
Dateien und die Lua-Datei sind byteidentisch reproduzierbar. Die Bildprüfung
der Helligkeitsrevision fand lesbare Texte, ein kontrastreiches R11 und keine
abgeschnittenen Motive.

### Produktauslagen und Werbeplakate nach User-Uploads

Der User stellte sechs selbst erstellte beziehungsweise generierte SVGs bereit:
eine 1400×1240-Datei mit fünf 400×560-Werbeplakaten sowie fünf 64×64-
Produktgrafiken für Kleidung, Spielzeug, Flaschen, Schuhe und Hüte. Die
Upload-Hashes, C2PA-Hinweise und finalen Dateihashes stehen in
`docs/textur-beispiele/mall/QUELLE.md`; es wird keine externe Bildquelle oder
Fremdlizenz angenommen.

Die fünf hochgeladenen Plakatmotive wurden einmalig mit CairoSVG gerendert,
exakt an ihren Gruppengrenzen zugeschnitten, mit LANCZOS auf 256×256 skaliert und mit
MEDIANCUT auf 16 Farben ohne Dithering reduziert. 128×128 wurde nach der
Bildprüfung wegen der kleinen Banner- und Unterzeilen verworfen. Die
Produktgrafiken behalten ihre ursprünglichen 16–63 Farben, damit keine feinen
Pixeldetails verloren gehen. CairoSVG ist nur ein Ableitungswerkzeug und keine
neue Repo-Laufzeitabhängigkeit: `tools/gen_mall_auslagen.py` dekodiert die
committeten PNG-Wrapper mit dem vorhandenen Projekt-Decoder und schreibt alle
zehn PNGs sowie `mall_auslagen.lua` byteidentisch neu.

Im Mapgen ersetzen die neuen Nodes deterministisch einen Teil der bisherigen
Buchendauslagen, ohne `level9.txt`, die Minimap oder `math.random` zu
verändern. Von 6.576 Produkt-Node-Positionen bleiben 1.104 Bücher-Nodes;
5.468 Nodes verteilen sich auf die fünf neuen Produktsorten und vier Nodes auf
die ladengenauen Plakate. Die Zuordnung ist Rabe→L03 `(58,2,43)`,
Bäckerei→L06 `(58,2,103)`, Lampen→R03 `(133,2,43)` und Lotterie→R09
`(133,2,163)`; xp/xn/zp/zn zählen 2/2/0/0. L04 bleibt ausdrücklich ohne
Plakat, an `(58,2,62)` steht wieder Spielzeug. Die Drogerie-Grafik bleibt als
unplatzierte Vorlage registriert. Jedes Plakat liegt auf y=2, leuchtet mit 6
und besitzt nur auf der zur Glasfront gerichteten Seite das Plakatbild. Produkte und Plakate sind voll
kollisionsaktiv, unzerstörbar und tragen kein `shop_window`.

Für die oben genannten Industrie-Fremdquellen gilt:
CC-Lizenz: https://creativecommons.org/publicdomain/zero/1.0/
Die Quellenverweise und die Hinweise auf Scouser/opengameart.org sind bei
jeder Weiterverwendung mitzufuehren. Sie stehen zusaetzlich in den SVG-
`title`/`desc`-Angaben und in den QUELLE.md-Dateien der genannten Ordner.

## Regierungsviertel-Texturen (Level 10, Issue #89)

Die elf neuen Texturen sind originale deterministische PIL-Zeichnungen ohne
externe Bildpixel oder Systemfont. Acht Materialtexturen einschließlich des
Glases sind 64×64 groß; das Warnschild ist ein 128×128-Atlas über
`[sheet:2x2:x,y]` auf vier Nodes, beide Fahnen sind 128×256-Atlanten über
`[sheet:2x4:x,y]` auf je acht Nodes verteilt. Alle PNGs haben höchstens 16
Farben und eigene base64-SVG-Wrapper.
`tools/gen_regierung_texturen.py` reproduziert sämtliche 22 PNG-/SVG-Dateien
byteidentisch. Der Warntext lautet exakt `RASEN BETRETEN, STRENGSTENS
VERBOTEN`; die Bildprüfung fand alle vier Zeilen lesbar und ohne Ersatzkästchen.
Glas, verlängerte Fahnen und die korrigierte Schildzusammensetzung wurden
zusätzlich in einer schematischen Südansicht und einem Tür-Querschnitt mit
offener Nische bildgeprüft. Nach der zwischenzeitlichen Umstellung auf die
dunkle Level-Mauer verwenden der Kubus und alle H-Gebäude wieder die hellen
Regierungsmaterialien; nur die eigentliche Levelbegrenzung bleibt aus
`perimeter`. Die zehn zusätzlichen Wandlampen sind entfernt. Die Texturdateien
selbst blieben bei dieser Materialkorrektur unverändert. Ein schematischer Südvergleich bestätigt
den helleren Kubus, unveränderte Tür und Sturz sowie schwarze Fahne links und
blaue Fahne rechts. Ein weiterer Vergleich zeigt den H-Flügel mit heller
Fassade, Sockel, Gesims, Fensterreihen und eigenem Dach; die native Wirkung
bleibt offen.

`government_lawn` verwendet weiterhin die oben dokumentierte SharpNet-
Grastextur, erhält aber eigene Gruppen für den Rasenalarm und die NPC-Sperre;
auch die acht Großbäume stehen auf diesem Boden. `government_water` verwendet
die neue eigene Wassertextur. Wände, Fenster, Türglas, Fahnen, Stein, Säulen
und Dach sind eigene Regierungsmaterialien. Details, sämtliche SHA-256-Hashes
und die Reproduktionskommandos stehen in
`docs/textur-beispiele/regierung/QUELLE.md`.

Die Architekturrecherche nutzt die offizielle Seite der Bundesregierung und
die Website des Architekturbüros Schultes Frank nur als Referenz. Das Wikimedia-Panorama
`Bundeskanzleramt 2015.jpg` von Perituss steht unter geprüfter **CC0-1.0**-
Lizenz; es wird nicht in die Texturen übernommen. Das Brunnenfoto von
Kritzolina steht unter geprüfter **CC-BY-SA-4.0**-Lizenz und wird ebenfalls
nur referenziert, nicht abgeleitet. Es wurden keine externen Bilder heruntergeladen oder ins
Repo übernommen. Der hochgeladene User-Entwurf bleibt die geometrische
Maßgabe; Upload-Hash und Abgrenzungen sind in der QUELLE.md dokumentiert.
