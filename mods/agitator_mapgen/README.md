# agitator_mapgen — Level-Generator

Baut die spielbaren Level-Inseln auf der `singlenode`-Karte und setzt die
Spawn-Marker für Polizei und Passanten.

## Kartenformat

Die Level liegen als Textkarten in `levels/level<N>.txt`:

- **Meta-Zeilen** (beginnen mit `!`): `zeit`, `symbole`, `cops`, `passanten`,
  `abstand`, `spieler_min`, `spieler_max`, `seed` (stabiler prozeduraler
  Seed, Default Level-Index), `tageszeit` (0–1, 0.5 = Mittag),
  `polizei_tempo`, `house_doors`, `house_floors` und `skin` (`default`,
  `industrie`, `altstadt`, `plattenbau`, `stadion`, `mall` oder `regierung`) — siehe
  `parse_level_file` in `init.lua`.
- **Karte:** ein Zeichen pro Node (`#` Mauer, `-`/`,` Strassen/Pflaster, `H` Haus,
  `F` Fabrikhalle, `R` runder Schornstein, `h`/`k` Schotterhügel,
  `G` Gras, `T` Baum, `L`/`l` Laterne außen/im Tunnel, `1`–`9`/`a`–`c`
  Stadionstufen mit 1–12 Nodes Höhe, `Q`/`q` zusätzlich ein zwei Nodes hohes
  Gitter auf der äußeren Höhen-12-Kante, `U`/`n` Tunnelweg/Tunnel-Passant,
  `d`/`e`/`f`/`g`/`i`/`j`/`q` überdeckte Tunnelzugänge unter den Stufen
  7–12, `Z` Zaun mit skin-abhängiger Höhe, `C` Polizist-Spawn, `N`/`n`
  Passant-Spawn, `P` Spieler-Spawn — der Boden aller Spawn-Zeichen wird aus
  den Nachbarzellen uebernommen (Issue #170), `K` Regierungs-Kubus, `I` Betonsäule, `W` Brunnenwasser,
  `B` Brunnenrand, `A` Regierungs-Warnschild, …). Level 1–6 sind 128×128,
  Level 7 bis 9 sind 192×192 und Level 10 ist 256×256.

`F`-Regionen werden als Fabrikhallen gebaut: kleine Hallen sind 8 Nodes
hoch, zusammenhängende Grundrisse ab 30×20 Nodes sind 10 Nodes hoch. Regionen
mit einem gültigen `S`-Tor werden hohl gebaut und erhalten eine drei Nodes
breite, vier Nodes hohe und zwei Nodes tiefe Öffnung; Regionen ohne gültiges
Tor bleiben massiv. Die `S`-Säule und ihre Gegenseite bilden beidseitige
Rahmen aus vier Nodes Höhe ab dem Boden; in der Industrie-Palette verwenden
beide durchgehend `gate_metal`, und die `S`-Säule bleibt Sprühfläche. Darauf
liegen eine durchgehende Dachplatte und zweistufige Dachstreifen; hohe
Fensterbänder sitzen nur an den
Aussenwänden.

`h` und `k` erzeugen gestufte Schotterhügel als Sichtschutz. Die Höhe
einer Zelle ist ihr Manhattan-Abstand zur nächsten Zelle, die weder `h` noch
`k` ist, für `h` auf sechs und für `k` auf vier Nodes begrenzt. Default-Skin
und Industrie-Skin verwenden `cobble` beziehungsweise `gravel`; die vier
großen Hügel der Industriebrache haben Radius 6, die zwei kleinen beim
Spawn Radius 4.

`R` erzeugt einen voxel-runden Schornstein mit Radius 3, 16 Nodes Schaft,
dunklem Band auf Node 17 und einem Kranz mit Radius 4 auf Node 18.
Materialien kommen aus der Level-Palette; ohne industrielle Palette
gelten die Bestandsmaterialien.

`H`-Gebäude haben ohne `house_floors` zwei bis vier zufällige Geschosse zu je
vier Nodes. Eine feste Angabe wird zusätzlich zum Zufallswert gelesen, sodass
die deterministische Folge für Wandfarben und Werbetafeln erhalten bleibt.
Level 6 setzt `house_floors: 2` und `skin: altstadt`: Außenwände tragen
Fachwerk, y=8 das Gesims, y=9/10 das Dach und y=11 ist wieder Luft. Die vier
Altstadt-Fensterarten sitzen auf y=3 und y=7; auch die S-Sprühwände verwenden
Fachwerk. Level 1–5 behalten ihre bisherigen Skins, Fensterraster und
Höhenlogik. Level 7 verwendet `skin: plattenbau` ohne feste Geschosszahl:
Wände und S-Sprühflächen tragen die reduzierte Plattenbaufassade über einem
rustizierten Sockel. Die Palette-Option `keep_doors_clear` nimmt die 25 offenen
Türzellen aus den Werbetafel-Kandidaten aus, damit kein Poster eine Tür auf
y=2 wieder verschließt; andere Skins behalten ihr bisheriges Verhalten.
Die Stadionzeichen `1`–`9` sowie `a`–`c` bauen Stufen mit exakt 1–12 Nodes
Höhe. Ihr Körper besteht aus `plattenbau`, die oberste Trittfläche aus
`concrete`. `Z` baut einen 12 Nodes hohen, voll kollisionsaktiven und nicht
kletterbaren Stadionzaun. Level 8 verwendet `skin: stadion`: Wege, Trittflächen
und Spraywände bestehen aus Beton, Rangkörper und SprühSockel aus der
reduzierten Plattenbau-Textur; `gravel` kommt im Stadion-Skin nicht mehr vor.
Ohne paletteigene `fence_height` bleibt `Z` zwölf Nodes hoch.
Da die Karte keine H-/F-Regionen enthält, laufen weder Fenster- und Tür- noch
Werbetafel-Logik. `U` und `n` bauen den begehbaren Tunnel zwischen den Rängen
mit fünf Nodes Luft und einer Betondecke auf y=6; `n` ist zusätzlich ein
Passanten-Spawn. `l` setzt `lantern_on` ohne Mast auf y=4 direkt an eine
massive Rangwand; y=1..3 und y=5 bleiben frei. Die Zeichen `d`, `e`, `f`, `g`, `i`, `j` und
`q` halten über acht radiale Zugänge den äußeren Rang oberhalb desselben
Tunnels aufrecht. `Q` und `q` setzen auf 628 Zellen der vollständigen äußeren
Höhen-12-Kante zwei weitere Nodes `fence` auf y=13–14; die Kette ist auch mit
strengen 4-Nachbarn zusammenhängend. Alle Wege enden am Zaun um den Rasen.
Für `skin: stadion` akzeptiert `patrol_route()` neben `-`, `C` und `N` auch
`,`-Platzzellen, passend zum Generator und dessen zusammenhängendem
Patrouillennetz. Eine isolierte Startzelle ohne erreichbare Nachbarzelle
liefert `nil`; `spawn_cops()` verwendet dann sein Quadrat-Fallback, statt zwei
identische Wegpunkte zu akzeptieren. Auch `skin: regierung` akzeptiert Platzzellen;
andere Skins erhalten keine zusätzlichen Platzzellen.
Die Mall-Zeichen `M`, `W`, `V`, `O`, `S` und `B` bauen massive Shop- und
Sprühwände bis y=10, normales beziehungsweise beleuchtetes Glas auf y=2..4,
Produkte auf y=1..4 und Bänke auf y=1. Aus den 6.576 Produkt-Node-Positionen
wählt der Mapgen ohne `math.random` sechs Produktsorten und vier ladengenaue
Plakate auf y=2: Rabe zu L03, Bäckerei zu L06, Lampen zu R03 und Lotterie zu
R09. L04 bleibt ohne Plakat; die Drogerie-Grafik wird nicht platziert. Jedes
Plakat liegt mittig unter seinem Schild und zeigt zur angrenzenden Glasfront.
`A` ist ein nicht begehbarer Flüssigkeits-Node auf y=-1 und y=0; `E` ergänzt
350 Zellen an den Wasserlängskanten. `u` ist begehbarer Brückenboden auf y=0.
Die 350 `E`- und 72 `G`-Zellen verwenden denselben kollisionsaktiven `fence`-Node wie das
Stadion, aber nur auf y=1..2; y=3..10 bleibt darüber frei. Gänge und Brücken
bleiben auf y=1..10 frei; y=11 ist durchgehend Mall-Decke. Glas ist transparent,
aber wie Shopwände, Produkte, Plakate und Zäune voll kollisionsaktiv; normales
Glas emittiert mit 3, beleuchtetes Glas mit 10, Plakate mit 6.

Die Lampen werden nicht in `level9.txt` gespeichert. Nach dem Deckenbau setzt
`build_level()` auf jeder Zelle mit `-`, `P`, `C`, `N` oder `u` und geradem `x`
und `z` ein Panel auf y=10. Ergibt `(floor(x/2)*3 + floor(z/2)*5) % 8 == 1`
wird `mall_light_flicker` statt `mall_light` eingesetzt. So entstehen 3.393
Lampen: 2.971 statische und 422 flackernde. Jede begehbare Zelle hat höchstens
zwei Nodes Manhattan-Abstand zur nächsten Lampe. Helle Panels bleiben bei 14
(Luanti-Maximum), das Flackerminimum und das Wasser bei 6. Level 9 verwendet
`skin: mall` und besitzt zwei breite Längsgänge auf x=60..89 und x=102..131, einen
Wasserstreifen auf x=90..101 sowie drei Querwege auf z=30..34, z=90..94 und
z=150..154. Die 180 Brückenstrukturzellen umfassen 108 begehbare Zellen; 422
Zaunzellen sichern Wasser und Brückenränder. Hinzu kommen 20 Shops, 822
Glasfronten, 1.644 Produktzellen, 30 Bench-Zellen und 32 S-Ziele. Der Spawn
liegt bei `(75,1)`; Patrouillen akzeptieren auf der Mall zusätzlich `u`, aber
nicht `E` oder `G`, als Wegzellen. An den 20 Hauptfronten ersetzt `build_level()`
außerdem Wandzellen durch 492 Schilder-Nodes. 20 Schilder liegen auf y=5..6;
das zusätzliche gelbe R11 mit `Schuster - Schustar` liegt über R06 auf y=7..8. Die generierte Datei
`mods/agitator_nodes/mall_schilder.lua` enthält Namen, Positionen, Atlasnamen,
Lichtwerte und Phasen. Siebzehn Schilder bleiben statisch; vier ABMs schalten
zwei Pulse und zwei Textwechsel deterministisch. Statische Schilder und
Textwechsel leuchten mit 7, Pulse zwischen 9 und 6. Entsprechend den UV-Achsen aus
Luanti 5.18.1 läuft die Kachelfolge bei `xp` mit z und bei `xn` entgegen z;
Bildoben liegt auf y=6, Bildunten auf y=5. Der gemeinsame `fence`-Node ist mit
`not_sprayable = 1` gegen Besprühen gesperrt. Beide Glasvarianten tragen
`shop_window = 1` für den stillen Ladenalarm in `tag_agitator`.
Die Regierungszeichen sind bewusst vom Skin `regierung` abhängig: Die
K-Außenhülle und alle H-Außenwände verwenden helle `government_wall`,
`government_stone`, `government_window`, `government_window_lit` und
`government_roof`; nur die eigentliche Levelbegrenzung bleibt aus `perimeter`
(Level-Mauer). Die K-Hülle reicht auf y=1..24 mit Dach auf y=25, H-Wände auf
y=1..12 mit durchgehendem Dach auf y=13 und zweitem Dachrand auf y=14. Die
Innenräume bleiben hohl und versiegelt. `I` baut 4×4-Säulen auf y=1..16 mit
Kappe auf y=17. An der Südseite z=46 sitzt die geschlossene Doppeltür aus Glas
auf y=1..7 mit Steinsturz auf y=8; direkt dahinter ist Luft. Zwei 2×4-Fahnenatlanten
sitzen auf y=7..10: von Süden aus gesehen schwarz links auf x=136..137 und
blau rechts auf x=120..121. Die zehn zwischenzeitlichen Wandlampen auf y=4
sind entfernt. `W` legt Brunnenwasser
auf y=-1..0 über Stein, `B` einen Steinrand auf y=1 und `Z` den gemeinsamen
unbesprühbaren Zaun dank `fence_height = 2` nur auf y=1..2. `A` setzt vier
Warnschildvarianten aus einem 2×2-Atlas auf y=1..2; weil die U-Achse der
+Z-Seite entgegen der Welt-X-Achse läuft, ist die Spaltenfolge umgekehrt.
`G` und `T` erhalten `government_lawn` mit `protected_lawn = 1` und
`npc_blocked = 1`: Spieler dürfen auf freie Rasenzellen eintreten, Passanten-
Navigation nicht. `T` baut zusätzlich einen 13 Nodes hohen Großbaum mit Stamm
auf y=1..10 und sieben Nodes breiter Krone auf y=7..13.
Level 10 enthält den Kubus `(104..153,8..46)`, zwei Kanzleramtsflügel und sechs
weitere H-Regionen mit `house_floors: 3` und `house_doors: closed`. An jeder
Straßenseite setzt der Regierungsskin ein geschlossenes Paar aus
`government_door_lower` und `government_door_upper`, insgesamt 22 Türen; die
Innenräume bleiben versiegelt. Werbetafeln werden weiterhin unterdrückt.
Automatische Bordsteine sind in diesem Skin aus, damit sie keine Rasenkanten
übermalen. Der Build-Bereich wächst nur
für Level 10 bis y=32; Bestandslevel behalten y=21. Der mittlere Längsrasen
ist entfernt; kreuzende Wege unterbrechen die übrigen sieben Rechtecke in elf
Bereiche mit 6.231 `G`-Zellen, acht `T`-Bäume stehen auf geschütztem Rasen.
Der Spawn `(128,244)` liegt südlich der vier verbleibenden Warnschilder bei
z=233. 30 C-, 40 N- und 24 S-Marker sind validiert; alle 24 S-Positionen
haben paarweise strikt mehr als 25 Nodes Abstand. Der Post-Build-BFS erreicht
52.633 Spielerzellen, während Baumstämme sowie geschlossene H- und
Kanzleramtsinnenräume unerreichbar bleiben.
- **Anordnung:** Level i liegt bei Origin `x = (i-1) * 300`;
  `agitator_mapgen.level_origin(i)` liefert den Origin und
  `agitator_mapgen.level_size(level)` Kartenbreite/-höhe. Level 7 beginnt
  daher bei x=1800 und endet bei x=1991; Level 8 liegt bei x=2100 bis 2291,
  Level 9 bei x=2400 bis 2591 und Level 10 bei x=2700 bis 2955. Level 6 endet
  bei x=1627, sodass trotz `LEVEL_SPACING = 300` nichts überlappt. Beim Laden
  assertet `init.lua` für jedes Paar `origin(i-1) + Breite(i-1) <= origin(i)`;
  der Behavior-Test wiederholt die Prüfung für alle zehn Level und die freie
  Reststrecke bis zum nächsten 300er-Raster nach Level 10.

## Regeneration

```bash
python3 tools/gen_industriebrache.py  # Level 1 "Industriebrache"
python3 tools/gen_level_maps.py       # Level 2 "Stadtviertel", Level 4 "Nachtlevel"
python3 tools/gen_level3.py           # Level 3 "Marktviertel"
python3 tools/gen_stadtpark.py        # Level 5 "Stadtpark"
python3 tools/gen_altstadt.py         # Level 6 "Altstadt"
python3 tools/gen_altstadt_texturen.py # Altstadt-Fachwerk, Fenster und Haustüren
python3 tools/gen_plattenbau.py       # Level 7 "Plattenbau-Siedlung" (192x192)
python3 tools/gen_plattenbau_texturen.py # reduzierte Plattenbaufassade
python3 tools/gen_stadion.py         # Level 8 "Stadion" (192x192)
python3 tools/gen_stadion_texturen.py # transparente Stadion-Zauntextur
python3 tools/gen_mall.py             # Level 9 "Shopping Mall" (192x192)
python3 tools/gen_mall_texturen.py    # elf eigene Mall-Materialtexturen
python3 tools/gen_mall_auslagen.py   # fuenf Produktauslagen und fuenf Plakate
python3 tools/gen_mall_schilder.py   # 21 Leuchtreklamen, Atlanten und Lua-Daten
python3 tools/gen_regierung.py        # Level 10 "Regierungsviertel" (256x256)
python3 tools/gen_regierung_texturen.py # elf Regierungstexturen inkl. Glas und Fahnen
python3 tools/gen_minimap.py          # Minimaps fuer Level 1 bis 10
```

Die Generatoren schreiben Meta + Karte deterministisch; Änderungen immer im
Generator machen, nicht von Hand in `levels/*.txt`. So erzeugt der
Reproduzierbarkeitstest die committeten Dateien weiterhin exakt. `gen_stadtpark.py`
schreibt ausschließlich die produktive `level5.txt`; `gen_altstadt.py` schreibt
`level6.txt`, schließt alle Ein-Zellen-Lücken zwischen H-Blöcken und erzeugt
16 H-Regionen mit 10.060 H-Zellen. `house_doors: closed` ersetzt die echten
Eingänge durch 16 solide, zweiteilige Türtexturen ohne `X`-Anflüge;
`house_floors: 2` und `skin: altstadt` erzeugen die zweigeschossige
Fachwerkbebauung. `gen_altstadt_texturen.py` reproduziert sieben PNGs aus
den eigenen SVG-Quellen. `gen_plattenbau.py` schreibt ausschließlich
`level7.txt`: 25 rechteckige H-Regionen mit 12.009 H-Zellen, 13.539
Platzzellen, 32 S-Ziele, 20 Laternen und 48 P/C/N-Marker auf 192×192.
`gen_plattenbau_texturen.py` reproduziert das 64×64-PNG aus dem committeten
PNG-Wrapper-SVG. `gen_stadion.py` schreibt ausschließlich `level8.txt`:
9.384 Stufen-Zellen in zwölf ovalen Ringen mit Höhen 1–6 und 7–12, 7.300
G-Innenraumzellen, 624 Z-Zaunzellen, 32 S-Ziele, 24 äußere `L`- und 16
Tunnel-`l`-Laternen sowie 1 P-, 15 C- und 50 N/n-Marker auf 192×192. Der Spawn
`(96,12)` liegt außerhalb; die Cops liegen ebenfalls außen mit mehr als 50
Nodes Abstand zum Spawn und mehr als 20 Nodes zueinander. 30 Passanten-Marker
liegen außen, 20 auf inneren Radial-/Tunnelwegen; 12 davon verwenden `n` im
Tunnel. Der Tunnel umfasst 1.640 Zellen, davon 1.612 `U`, 16 `l` und 12 `n`, sowie
200 überdeckte Zugänge. Weitere 628 `Q`/`q`-Zellen sichern die Außenkante.
16 S-Positionen bilden einen Kapazitätszeugen mit paarweise strikt mehr als 25
Nodes Abstand. `gen_stadion_texturen.py` reproduziert die transparente
Zauntextur. `gen_minimap.py` erzeugt die Minimaps aller zehn Level; Level 7
bis 9 haben 576×576 Pixel und Level 10 768×768 Pixel mit jeweils eigener
Palette. Die Stadion-Palette enthält zusätzlich `Q`/`q`, `l` und `n`. Die
Mall-Palette enthält die Boden-, Wasser-, Brücken- und Zaunzeichen; die
Regierungspalette zusätzlich `K`, `I`, `W`, `B`, `A` und die Baummarker `T`.
Deckenlampen werden in der Übersichtskarte bewusst nicht dargestellt; der Renderer verwendet ausschließlich diese
Zeichenpalette.
`gen_mall.py` schreibt ausschließlich `level9.txt` ohne Lampenzeichen: zwei 30
Nodes breite Längsgänge, drei fünf Nodes breite Querwege, 2.100 `A`/`E`-Wasser-
zellen, 180 Brückenstrukturzellen (108 begehbar) und 422 zweistöckige `E`/`G`-
Zaunzellen, 20 versiegelte Shops in zwei Reihen, 822 Glasfronten (548
beleuchtet), 1.644 Produktzellen, 30 Bench-Zellen, 10 C-, 60 N- und 32
S-Marker. Der Validator bestätigt 13.248 zusammenhängende begehbare Zellen und
16 Kapazitätszeugen bei `abstand: 25`. Der Mapgen erzeugt zusätzlich
3.393 Lampen (2.971 statisch, 422 flackernd) mit höchstens zwei Nodes Abstand.
`gen_mall_texturen.py` reproduziert elf originale 64×64-PNGs; die beiden
Glassorten leitet es aus ihren dokumentierten Original-Wrappern ab.
`gen_mall_auslagen.py` reproduziert fünf Produkte mit 64×64, fünf Plakate mit
256×256 und `mall_auslagen.lua`. `gen_mall_schilder.py` erzeugt zusätzlich 25
Schilder-Atlanten mit PNG-/SVG-Wrappern und die gemeinsame Lua-Datendatei; TXT
und Minimap bleiben davon unverändert.
`gen_regierung.py` schreibt ausschließlich `level10.txt` und validiert die
oben genannten Regierungsgeometrien, 46.402 zusammenhängende Wegzellen,
52.633 Spielerzellen inklusive freier Rasenzellen und acht Großbäume, 30 Cops mit
mehr als 40 Nodes Spawn-Abstand und mehr als 20 Nodes Paarabstand sowie 24
Kapazitätszeugen. `gen_regierung_texturen.py` schreibt elf PNG-/SVG-Paare;
Das Warnschild ist 128×128 und beide Fahnenatlanten 128×256 (2×4) groß, die
übrigen acht Texturen 64×64 und sämtliche Bilder auf höchstens 16 Farben reduziert. Der
gemeinsame PNG-Writer setzt die Rohdaten zeilenweise zusammen; dadurch rendert die 768×768-Minimap in der Sandbox in etwa 0,1 s,
ohne die PNG-Bytes der Bestandslevel zu verändern.
Beim damaligen Shift auf vier Level blieben Karten-Nutzdaten und Minimaps
byteidentisch. Industriebrache und Stadtviertel verwenden Seed 1,
Marktviertel Seed 2, Nachtlevel Seed 3, Stadtpark Seed 5, Altstadt Seed 6
Plattenbau-Siedlung Seed 7, Stadion Seed 8, Shopping Mall Seed 9 und
Regierungsviertel Seed 10;
dadurch sind auch
die normalisierten Node-Namen-Streams und Patrouillenrouten der Bestandslevel
unverändert.
Gegenüber den alten TXT-Dateien kam nur die jeweilige `! seed`-Kopfzeile hinzu.

## Sonstiges

- **Licht:** nach dem Kartenbau wird der Licht-Block neu berechnet, damit
  Laternen (`L`/`l`, `light_source = 14`) und erleuchtete Fenster leuchten.
- **Minimap-Texturen** pro Level: `textures/agitator_mapgen_minimap_level<N>.png`
  (erzeugt von `tools/gen_minimap.py`).
