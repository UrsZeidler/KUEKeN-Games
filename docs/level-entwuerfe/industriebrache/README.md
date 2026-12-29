# Industriebrache – 128×128-Entwurf und produktive Vorlage

Die freigegebene Industriebrache ist jetzt als **Level 1 produktiv
integriert**. Dieses Verzeichnis hält die besprochene Draufsicht und eine
TXT-Kopie fest. Maßgeblich sind der produktive Generator
`tools/gen_industriebrache.py` und die Datei
`mods/agitator_mapgen/levels/level1.txt`; beide TXT-Fassungen sind
byteidentisch.

## Draufsicht

![Generierte Draufsicht des Industriebrachen-Levels](industriebrache_128.png)

Die Vorschau wird direkt aus dem produktiven Generator erzeugt. Der
Schornstein hat einen Schaft mit Radius 3 und einen Kranz mit Radius 4.
In der TXT-Datei steht nur ein `R` in der Mitte des 9×9-Betonpads; der
Mapgen-Builder erzeugt daraus Schaft, Band und Kranz.

## Dateien

- `industriebrache_128.txt` – byteidentische Kopie des produktiven Level 1
  einschließlich `! skin: industrie`.
- `industriebrache_128.png` – farbige Draufsicht mit Markern und Legende.
- `gen_industriebrache.py` – schlanker Preview-Renderer; Kartenlogik und
  Validierung kommen aus `tools/gen_industriebrache.py`.

## Legende

| Zeichen | Bedeutung |
|---|---|
| `#` | Unzerstörbare Backstein-Perimetermauer |
| `-` | Asphaltstraße und Patrouillenroute |
| `.` | Betonplatten, auch Schornsteinpad |
| `,` | Schotterhof |
| `G` | Kleine Grünfläche |
| `h` | Großer Schotterhügel als Sichtschutz, maximal 6 Nodes hoch |
| `k` | Kleiner Schotterhügel als Sichtschutz, maximal 4 Nodes hoch |
| `F` | Fabrikhalle mit Sheddach (mit gültigem S-Tor hohl, sonst massiv) |
| `S` | Sprühfläche am Tor-Rahmen, genau drei Ziele; Rahmen beidseitig ab Boden |
| `P` | Spieler-Spawn |
| `C` | Cop-Spawn, genau drei Marker |
| `N` | Passanten-Spawn, genau sechs Marker |
| `L` | Laterne, genau acht Marker |
| `R` | Auslöser für den runden Schornstein |

## Meta

| Parameter | Wert |
|---|---:|
| `zeit` | 480 |
| `symbole` | 3 |
| `cops` | 3 |
| `passanten` | 6 |
| `abstand` | 20 |
| `spieler_min` | 1 |
| `spieler_max` | 4 |
| `seed` | 1 |
| `tageszeit` | 0.5 |
| `polizei_tempo` | 1.8 |
| `skin` | industrie |

## Marker-Koordinaten

Alle Koordinaten sind nullbasiert als `(x, z)` von oben links.

- `P`: `(64,104)`
- `R`: `(64,20)`; Betonpad von `(60,16)` bis `(68,24)`
- `S`: `(64,74)`, `(22,60)`, `(80,47)`
- `C`: `(29,20)`, `(98,20)`, `(84,110)`
- `N`: `(40,40)`, `(88,40)`, `(40,80)`, `(88,80)`, `(45,110)`, `(64,92)`
- `h`: Hügelzentren `(14,18)`, `(114,18)`, `(14,110)`, `(114,110)`;
  Radius 6 und 113 Zellen je Hügel
- `k`: Hügelzentren `(46,95)` und `(82,95)`; Radius 4 und 49 Zellen je Hügel

## Umsetzung und Validierung

Die zentrale Fabrikhalle ist 10 Nodes hoch, West- und Ostwerk sind 8 Nodes
hoch. Alle Hallen haben eine durchgehende Dachplatte und Dachstaffeln. Die
zentrale Halle und das Westwerk werden an ihren gültigen `S`-Toren hohl
gebaut; das Ostwerk ohne `S`-Tor bleibt massiv. Jedes der drei Tore hat eine
drei Nodes breite, vier Nodes hohe und zwei Nodes tiefe Öffnung mit Sturz ab
Node 5. Die `S`-Säulen `(64,74)`, `(22,60)` und `(80,47)` sowie ihre
Gegenseiten `(60,74)`, `(22,64)` und `(84,47)` bestehen in der Industrie
auf `y=1..4` durchgehend aus `gate_metal`; die `S`-Säulen bleiben
Sprühflächen. Die Öffnungen liegen bei Süd `(61..63, 73..74)`,
West `(21..22, 61..63)` und Nord `(81..83, 47..48)`.
In den vier äußeren Kartenecken liegen große Schotterhügel als
Sichtschutz. Ihre Mittelpunkte sind `(14,18)`, `(114,18)`, `(14,110)` und
`(114,110)`; jeder `h`-Kegel hat Radius 6 und 113 Zellen, insgesamt 452.
In den beiden Betonflächen links und rechts von `P=(64,104)` liegen
zusätzlich zwei kleine `k`-Kegel um `(46,95)` und `(82,95)` mit Radius 4 und 49 Zellen
je Hügel, zusammen 98. Alle sechs Hügel umfassen damit 550 Zellen. Die
Zeichen werden nur auf bisherigen `.`-Zellen gesetzt. Die Höhe entspricht
dem Manhattan-Abstand zur nächsten Zelle, die weder `h` noch `k` ist, und ist
für `h` auf 6 sowie für `k` auf 4 begrenzt. Spawn, Straßen, Grünflächen,
Marker und Perimeter bleiben unverändert.

Der Schornstein besitzt 16 Nodes Schaft, ein dunkles Band auf Node 17 und
einen Kranz auf Node 18. Die übrigen Level liegen als Level 2
(Stadtviertel), Level 3 (Marktviertel), Level 4 (Nachtlevel), Level 5
(Stadtpark), Level 6 (Altstadt), Level 7 (Plattenbau-Siedlung) und Level 8
(Stadion) vor. Beim damaligen Shift der Bestandslevel auf Level 2–4 blieben
Karten-Nutzdaten und Minimaps byteidentisch, die normalisierten Node-Namen-
Streams und Patrouillenrouten unverändert; in den TXT-Dateien kam nur die
jeweilige `! seed`-Kopfzeile hinzu. Auch die Level-5-Aktivierung ließ die
vier Bestands-TXTs und Minimaps byteidentisch; die Level-6-Aktivierung ließ
alle fünf Bestands-TXTs und Minimaps byteidentisch.

Der produktive Generator prüft Dimensionen, Marker, Schornsteinpad,
zusammenhängende begehbare Flächen, das Straßennetz, beide Umgehungsrouten
und alle 18 Tor-/Durchgangszellen sowie sechs Rahmenzellen. Zusätzlich
werden vier große und zwei kleine Hügelkomponenten getrennt, die exakten
Fussabdrücke mit insgesamt 550 Zellen und die Höhenlimits 6 beziehungsweise
4 geprüft. Behavior-Tests prüfen die gebauten Nodes, die Durchgänge, die
beidseitigen Rahmen ab Boden, alle vier großen Hügelzentren bis y=6, beide
kleinen Zentren bis y=4 sowie Kanten und die Luft darüber; die Generator-Tests
die Reproduzierbarkeit aller neun Level und Minimaps. Invalid-Grid-Tests
sichern Schornsteinpad, Sprühziele, Straßennetz, beide Umgehungen,
Toröffnungen, Torrahmen, die spezifische Tor-Erreichbarkeitsdiagnose sowie
fehlende große und kleine Hügel, zu hohe kleine Hügel und einen verschobenen
Hügel mit unveränderten Zell- und Komponentenzahlen ab. Die Validator-,
Höhen-, Material-, Bau- und Fussabdruck-Gegenproben haben jeweils genau den
zugehörigen Check getroffen; alle Restores waren byteidentisch und grün.

Reproduktion vom Repository-Root:

```sh
python3 tools/gen_industriebrache.py
python3 tools/gen_level_maps.py
python3 tools/gen_level3.py
python3 tools/gen_stadtpark.py
python3 tools/gen_altstadt.py
python3 tools/gen_plattenbau.py
python3 tools/gen_stadion.py
python3 tools/gen_minimap.py
python3 docs/level-entwuerfe/industriebrache/gen_industriebrache.py
```

Offen ist nur noch das Feintuning nach einem echten Spieltest.
