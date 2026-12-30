# Shopping-Mall-Texturen – Quelle und Reproduktion

## Herkunft der Materialtexturen

Die elf ursprünglichen `agitator_mall_*`-Materialtexturen sind originale, für
das KUEKeN-Projekt erstellte geometrische Grafiken. Es gibt keine externe
Bildquelle und keine übernommenen Fremdpixel. Boden, Wand, Decke, Bank,
Bücherprodukte, Brücke, Wasser und Lichtpanels bestehen aus wenigen
geometrischen Flächen, Linien und Farben. Die ursprünglichen Glassorten
enthielten Rahmen und Reflexionen; die aktuellen Fassungen sind klare
Transparentscheiben ohne Rahmen, Kreuz oder Reflexionsstreifen.

## Aktuelle Material-Dateihashes

Alle Pfade liegen unter `mods/agitator_nodes/textures/`.

| Datei | Bytes | SHA-256 |
|---|---:|---|
| `agitator_mall_floor.png` | 229 | `617cd6e775792d39fcf2516449ba9ea03ff6b6adb5023877f26e243ace7d078b` |
| `agitator_mall_floor.svg` | 609 | `d00ac47c1b12a9e3f5f76f0e1bcaf90561113e8f6514d46c6962284aa3b6708c` |
| `agitator_mall_wall.png` | 202 | `8bf02b40f4ad47bcf47e3ba8b2a045ae67d8529fae8416b47b7054703e9244fd` |
| `agitator_mall_wall.svg` | 575 | `e5fbeee67124cf79aec0b3becada58a5cc2858de7b719862d4536ca9ca42a874` |
| `agitator_mall_ceiling.png` | 212 | `6434ede8320634f3cf14775fabdf3dc497b11518ab3dfa4c8ab28e108e7f5389` |
| `agitator_mall_ceiling.svg` | 584 | `1f7e6d0ad7c4a4e18640a9afc008540d67dfc2cef7025f3d18c7878aed2c3831` |
| `agitator_mall_glass.png` | 159 | `51f714fbbcf4276254ded56995b25b4521ef067b0947f1a862cd37ce90b7b8e1` |
| `agitator_mall_glass.svg` | 595 | `33948f1eab8e39e44384d1a1d8462247888f7ac0b1dee967ace3524c9d28397f` |
| `agitator_mall_glass_lit.png` | 159 | `589a852d057555fefe743c3ae83920767d829c646924c5283d040a4f1d6fd0aa` |
| `agitator_mall_glass_lit.svg` | 601 | `c2e82c5152dabf726a79ce320d3e9afec8587103d1bf83bc2623f4200655d298` |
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

## Glas: klare Scheiben ohne Rahmen und Kreuz

Die ursprünglichen Wrapper mit Rahmen und Kreuz bleiben als Herkunftsnachweis
unter `docs/textur-beispiele/mall/original/` erhalten:

| Datei | Bytes | SHA-256 |
|---|---:|---|
| `agitator_mall_glass_original.svg` | 853 | `f44f576eaf1e20c92168d4e84bc974de4d8cdeb9db9e4081be425e91ffe55914` |
| `agitator_mall_glass_lit_original.svg` | 970 | `1fbefc30a75aca474ea4d0e5092917439c6963cb5c308ce3d8de6ca2fc83daa1` |

`tools/gen_mall_texturen.py` dekodiert neun unveränderte Materialtexturen aus
ihren finalen PNG-Wrappern. Für beide Glassorten prüft es die Größe des
Original-Wrappers und erzeugt danach ein neues, einheitliches 64×64-RGBA-Bild
aus `GLASS_COLORS`:

- Normales Glas: `(165,225,235,45)` für alle 4.096 Pixel.
- Beleuchtetes Glas: `(255,244,196,28)` für alle 4.096 Pixel.

Es gibt keine deckenden Pixel, keinen Rahmen, kein Kreuz und keine
Reflexionsstreifen. Die Node-Lichtstufen bleiben 3 und 10. `gen_textures.write_png`
schreibt das deterministische PNG, dessen Inhalt base64-codiert in einen neuen
SVG-Wrapper eingebettet wird. Tests pinnen genau eine Farbe pro Scheibe, Alpha
kleiner 255 sowie uniforme Zeilen, Spalten und Ränder und reproduzieren
PNG und Wrapper byteidentisch. Die finale Bildprüfung über dem
Raben-Plakat fand keine Rahmen, Kreuze, Reflexionen oder Lesbarkeitsprobleme.

Im Spiel verwenden beide Glasvarianten weiterhin `glasslike`,
`use_texture_alpha`, volle Kollision, Unzerstörbarkeit und `shop_window = 1`.
`mall_water` bleibt mit `light_source = 6` auf y=-1 und y=0 unverändert.
Ebenso bleiben Brücken, Wasser- und Brückenzäune, Deckenlampen und Minimap
unverändert. Die 3.393 prozeduralen Lampen auf y=10 werden nicht in der
Übersichtskarte gezeigt.

## Leuchtreklamen nach User-Vorlage

Die vom User selbst erstellte Datei
`blinkende-laden-schilder-40-animierte-schilder.svg` dient weiterhin als
Gestaltungsvorlage. Ihr SHA-256 ist
`dae4faf628b2395a86ce4c2e14f89e056bd024c4d5c13e77e4e91fd25c1c5cd6`.
C2PA-Angaben werden als Herkunftsmetadaten dokumentiert, nicht als Lizenz
interpretiert. Eine externe Bildquelle wurde nicht übernommen.

1. `tools/gen_mall_schilder.py` ordnet 20 Motive den 20 Hauptfronten aus
   `gen_mall.SHOP_SEGMENTS` zu und ergänzt R11 über R06. Die Schilder sind
   zentriert, zwei Nodes hoch und höchstens zwölf Nodes breit.
2. Der Standardhintergrund wurde von `(74,81,120)` auf `(82,90,130)`
   aufgehellt. Der Dimfaktor stieg von 0,70 auf 0,80. Statische Schilder und
   Textwechsel leuchten mit 7 statt 6; Pulse wechseln zwischen 9 und 6 statt
   8 und 4.
3. R11 trägt exakt `Schuster - Schustar`, einen gelben Hintergrund
   `(250,198,55,255)`, dunklen Text `(45,35,20,255)` und Akzent `#7a4d00`.
   Es liegt auf y=7..8 über dem unveränderten R06 auf y=5..6.
4. Die Schildertexte verwenden die PIL-Standardfont. `font_text()` liefert
   die Grundbuchstaben und `draw_sign_text()` ergänzt zwei Punkte pro Umlaut.
   Sechs Namen verwenden echte Umlaute. Der Validator akzeptiert ASCII und
   ÄÖÜäöü; andere Zeichen weist er zurück.
5. Es entstehen 21 Basis-Atlanten, zwei gedimmte Pulse und zwei
   Alternativtexte, zusammen 25 opake RGBA-Atlanten mit höchstens 16 Farben
   ohne Dithering. `gen_textures.write_png` und die SVG-Wrapper sind
   deterministisch; derselbe Lauf schreibt `mall_schilder.lua` als UTF-8.
6. Die Nodes verwenden `[sheet:<breite>x2:<x>,<y>]`. Auf `xp` läuft die
   Mapgen-Folge mit z, auf `xn` entgegen z. Siebzehn Schilder bleiben statisch;
   vier ABMs schalten zwei Pulse und zwei Textwechsel ohne `math.random`.

R11-Dateihashes:

| Datei | Bytes | SHA-256 |
|---|---:|---|
| `agitator_mall_sign_r11_base.png` | 3.712 | `238aad8b9426608fcf2ea381320579ce9e824b3e72954368d2c9e1b333a884ea` |
| `agitator_mall_sign_r11_base.svg` | 5.254 | `e099a32c9678f60c09b792c627a43cfba7ed3513a16ae073f04eac2e792faeb8` |

Die Tests pinnen 21 Positionen, 492 Basis-Nodes, 582 Node-Varianten, 25
Atlanten, Lichtwerte, Dimfaktor, R11-Text/-Farben/-Höhe, echte Umlautpixel und
die byteidentische Reproduktion aller 50 PNG-/SVG-Dateien sowie der Lua-Datei.
Die Bildprüfung der Alt/Neu-Vergleiche fand lesbare Texte und kein abgeschnittenes
R11. Der User bestätigte die vorherige UV-/Umlautkorrektur bereits nativ als
gut aussehend.

## Neue Auslagen und Plakate nach sechs User-Uploads

Der User erklärte alle sechs Grafiken als eigene, generierte Werke und gab
ihre Verwendung frei. Die SVGs enthalten C2PA-Herkunftsmetadaten; diese werden
nicht als Lizenz interpretiert. Es werden keine externen Quellen oder
Fremdlizenzen angenommen. Die Original-Uploads sind nicht Bestandteil des
Repos; ihre Hashes dokumentieren die Ableitung.

| Upload | Bytes | SHA-256 |
|---|---:|---|
| `werbeplakate-der-mall-5-plakate.svg` | 39.537 | `942382d327d7d80da5087025443aefd76db48622a5c5770fd133ff3a82b68eac` |
| `agitator_mall_product_kleidung.svg` | 31.181 | `d84687521f92dbdbf607ba986124785c5b53a221a784ec962096ed5420ab46d8` |
| `agitator_mall_product_spielzeug.svg` | 32.156 | `cbbf40bbc7b1cbe9c0f30e29b9f9bca9875dc747f31a5d8bf581d9cf980d2305` |
| `agitator_mall_product_flaschen.svg` | 31.858 | `8f2a86518fb75b3dab606aff52b49eecd73c830a55597827aa303aa06f2f50b1` |
| `agitator_mall_product_schuhe.svg` | 31.486 | `0b4491a7f628e171d3dba17624aa0cfbba869da253899fbe5cec200e827b9152` |
| `agitator_mall_product_huete.svg` | 30.823 | `75744b2adb9aaef4fb21fcec05e63b28631c2913a6583bc7c08f400ea8c799c8` |

### Transformationskette

1. Die Plakat-SVG mit ViewBox 1400×1240 enthält fünf Gruppen von je 400×560.
   CairoSVG renderte sie einmalig. Die exakten Bildzuschnitte waren
   `(20,70,420,630)`, `(460,70,860,630)`, `(900,70,1300,630)`,
   `(240,650,640,1210)` und `(680,650,1080,1210)`.
2. Jeder Zuschnitt wurde mit LANCZOS auf 256×256 skaliert und mit
   `Image.Quantize.MEDIANCUT` auf 16 Farben ohne Dithering reduziert. Eine
   128×128-Variante wurde nach der Bildprüfung wegen unleserlicher Banner-
   und Unterzeilen verworfen.
3. Die fünf Produkt-SVGs wurden einmalig auf ihre vorhandenen 64×64-Pixel
   gerendert. Ihre ursprünglichen 16–63 Farben bleiben erhalten; eine weitere
   Quantisierung würde kleine Gesichter, Etiketten und Schnürsenkel verschlechtern.
4. `gen_textures.write_png` schreibt deterministische PNGs. `write_wrapper()`
   bettet sie mit Titel und Herkunftshinweis base64-codiert in SVG-Wrapper ein.
   CairoSVG ist nur ein einmaliges Ableitungswerkzeug und keine neue Repo-
   Laufzeitabhängigkeit.
5. `python3 tools/gen_mall_auslagen.py` dekodiert die committeten Wrapper mit
   dem vorhandenen Projekt-Decoder und reproduziert alle zehn PNGs sowie
   `mods/agitator_nodes/mall_auslagen.lua` byteidentisch.

### Finale Auslagen-Dateihashes

| Datei | Bytes | SHA-256 |
|---|---:|---|
| `agitator_mall_product_kleidung.png` | 460 | `913d6bceb17954ca0274ec1a15199485044fc7801f165463c5ee91b4aa374f20` |
| `agitator_mall_product_kleidung.svg` | 894 | `7a0483fe12165535f99489966e20968b9bcd28b19f7f48e5082371c8671c7f3d` |
| `agitator_mall_product_spielzeug.png` | 866 | `5a5b378290732fa62930374042794f0ff39c37f361a7b5e786329887a4a0e609` |
| `agitator_mall_product_spielzeug.svg` | 1.435 | `2249eb823c2c934678da7608651ad07562025fbc6f00064b16d7688ac943e53f` |
| `agitator_mall_product_flaschen.png` | 574 | `bf01bb80ce7cb10e079b4c8d727ee44c9ecf4003ce70221d30927a4a4fd41e76` |
| `agitator_mall_product_flaschen.svg` | 1.046 | `0f27ca4ae458ae77386a8d9b9a23ff5bb1494c89d4f816db5c43fac750dcda39` |
| `agitator_mall_product_schuhe.png` | 433 | `d9098949e661c063bda109897aaeeee0458e52872129f9fddc0ad803e79697c0` |
| `agitator_mall_product_schuhe.svg` | 856 | `69bf6f6c2e809925d8d15e817fec973624c38286178333e83a4e02a039e4c7f5` |
| `agitator_mall_product_huete.png` | 464 | `30abd36930321b29c2460aca524f85bd777959078ab914c6af06d364d336b5bc` |
| `agitator_mall_product_huete.svg` | 895 | `e0c6bdbf54036837daca1b5422dd5c67efe222b886c5815693a9cab2d9691889` |
| `agitator_mall_poster_baeckerei.png` | 9.973 | `42516c66e9acaff6fe6b29177969d99488164e8e026c4a6b9e0eb4da5583e0bc` |
| `agitator_mall_poster_baeckerei.svg` | 13.594 | `93c8576fbfccb41d399b24d0e8b9a486be517b2eb846dc256800aa103c44d88e` |
| `agitator_mall_poster_rabe.png` | 9.745 | `0b286c7478218c285ac46bfe72141b76d0bba916704d587855ba9abb7ea9b707` |
| `agitator_mall_poster_rabe.svg` | 13.294 | `47811127587dc5d884f3607c893c81a7581a6719ccb509b9708ea75c8f6dcd2f` |
| `agitator_mall_poster_drogerie.png` | 10.102 | `ccc079f07358d5cdca77e80fa4fe6b19814dea91d86946c0cb55a0f679ffd018` |
| `agitator_mall_poster_drogerie.svg` | 13.768 | `017feb40eb1c7bfb3ac2ff8a372695cbead2d3b6d3f61b41161399869418b6bb` |
| `agitator_mall_poster_lampen.png` | 10.371 | `71ad450bcba4495530ccd9ce50d0ae208c8eb5d968e1326d72b247c1f1e8f521` |
| `agitator_mall_poster_lampen.svg` | 14.125 | `c52b4d7233fcb65b7d2ed5f9ab7751bce51478f8902fa51a877cfa104ae901c7` |
| `agitator_mall_poster_lotterie.png` | 10.265 | `0fb55a6964bec024f846e6ce977d96a840b9c4db1adb5127539048344a069fdf` |
| `agitator_mall_poster_lotterie.svg` | 13.979 | `ad0d8298f01fb7b2cf296571abc1348c2f32147b9121d7678481d480036be066` |

## Verteilung im Mapgen und Verifikation

Die Kartenzeichen und die Minimap bleiben unverändert. Für jede der 1.644
`O`-Zellen baut der Mapgen weiterhin vier solide Nodes auf y=1..4, zusammen
6.576 Positionen. Die aktuelle Verteilung ohne `math.random` ist:

- 1.104 Nodes mit den bisherigen Büchern,
- 1.088 Kleidung, 1.094 Spielzeug, 1.104 Flaschen, 1.088 Schuhe und
  1.094 Hüte, zusammen 5.468 neue Produkt-Nodes,
- vier ladengenaue Plakate auf y=2. L04 und die Drogerie bleiben ohne Plakat.

| Schild beziehungsweise Laden | Plakat | Ziel `(x,y,z)` | Seite |
|---|---|---|---|
| L03 `ZUM ZERBROCHENEN RABEN` | Rabe | `(58,2,43)` | xp |
| L06 `BÄCKEREI BRÜMMER` | Bäckerei Brümmer | `(58,2,103)` | xp |
| R03 `MALVINS MEISTERLAMPEN` | Malvins Meisterlampen | `(133,2,43)` | xn |
| R09 `LOTTERIE LORENZ` | Lotterie Lorenz | `(133,2,163)` | xn |

Der User hat die vier verbleibenden Zuordnungen bestätigt und L04 ausdrücklich
ausgenommen. An der ehemaligen L04-Zielzelle `(58,2,62)` steht deshalb wieder
Spielzeug. Die Drogerie-Grafik und ihre vier Node-Varianten bleiben als
unplatzierte Vorlage registriert. Für jedes der vier zugeordneten Schilder
sucht der Mapgen in seiner Front die `W`/`V`-Zelle mit dem geringsten Abstand
zum Schildzentrum. Bei Gleichstand gewinnt das niedrigere z. Das Plakat ersetzt
den direkt dahinter liegenden Produkt-Node auf y=2. Alle vier Ziel-Frontzellen
sind beleuchtetes `V`-Glas und haben eine `O`-Zelle direkt dahinter.

Die Plakatseiten xp/xn/zp/zn zählen 2/2/0/0. Alle fünf hochgeladenen
Plakatgrafiken besitzen weiterhin vier registrierte Node-Varianten; platziert
werden vier Motive, produktiv nur auf xp und xn. Nur die zur Glasfront
gerichtete Tile zeigt das Plakat, die anderen fünf zeigen die bisherige
Produkttextur. Plakate haben `paramtype = "light"` und `light_source = 6`;
Produkte und Plakate sind voll kollisionsaktiv, unzerstörbar und besitzen kein
`shop_window`.

Die Behavior-Suite prüft alle 6.576 Positionen, die vier unabhängig gepinnten
Zielzellen, ausdrücklich null Drogerie-Plakate, Motiv- und Seitenzahlen, jede
Plakatposition auf y=2, alle 25 registrierten Node-Varianten, Sichtflächen,
Licht und Kollision sowie weiterhin den stillen Alarm ausschließlich an beiden
Glasvarianten. Zwei zusätzliche Regressionen pinnen die Auswahl bei einem
zweiten Alarm und einen tatsächlich über `on_step` erreichten Verdachtsfall
inklusive unverändertem Ziel und späterer HUD-Rücksetzung. Die 90/90 Unittests,
12/12 Detection-Tests und 822/822 Behavior-Checks sind grün; Luacheck und
Pyflakes sind sauber. Die Coverage liegt
bei 303/303 Funktionen und 5149/5189 Zeilen (99 %) mit 40 bekannten Restzeilen;
Nodes 244/244, Mapgen 1150/1154.

Die Mutationsprobe mit künstlich wiedereingeführtem L04-Plakat erzeugte in der
damaligen Revision exakt zwei FAILs (Geometrie und Auslagen, 818/820); der
Restore war byteidentisch. Die spätere Review-Mutationsprobe mit dem alten
Alarmfilter erzeugte exakt die zwei neuen FAILs (820/822); auch dieser Restore
war byteidentisch.
Die drei früheren Mutationsproben zu Glaspixel, falschem Motiv und verschobener
Zielzelle hatten ebenfalls exakte Attribution und byteidentische Restores.
Vierzehn Generatorläufe reproduzieren 379 Dateien ohne Hash-Diff; Level 1–9,
TXT-Dateien und Minimaps bleiben unverändert. Die Bildprüfung der klaren
Glasscheiben über dem Raben-Plakat fand keine Rahmen, Kreuze, Reflexionen oder
Lesbarkeitsprobleme.

Offen ist noch die native Sichtprüfung des finalen Standes mit klaren
Glasscheiben, vier Plakaten und ohne L04-Plakat. Die automatisierten Tests und
Bildprüfungen ersetzen diese native Gegenprobe nicht.
