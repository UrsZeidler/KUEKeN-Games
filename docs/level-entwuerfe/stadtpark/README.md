# Level 5 „Stadtpark“

**Status:** produktiv als finales Level 5 eingebunden. Maßgeblich sind
`tools/gen_stadtpark.py` und `mods/agitator_mapgen/levels/level5.txt`.
Level-Menü, Minimap und Siegfolge erkennen das fünfte Level dynamisch; nach
Level 4 startet der Stadtpark automatisch, nach seinem Sieg endet die
Levelreihe.

![Stadtpark-Level](stadtpark_128.png)

## Dateien

- `../../../tools/gen_stadtpark.py` – deterministischer produktiver Generator,
  Validator und Preview-Renderer
- `mods/agitator_mapgen/levels/level5.txt` – produktive 128×128-Textkarte
- `mods/agitator_mapgen/textures/agitator_mapgen_minimap_level5.png` –
  produktive Minimap
- `stadtpark_128.txt` – byteidentische Doku-Kopie der produktiven Textkarte
- `stadtpark_128.png` – erzeugte Draufsicht mit Legende
- `README.md` – Konzept, Koordinaten und Grenzen

Neu erzeugen vom Repository-Root:

```sh
python3 tools/gen_stadtpark.py
python3 tools/gen_minimap.py
```

## Konzept

Der Stadtpark liegt innerhalb eines asphaltierten Stadtstraßenrings. Zwei
ebenfalls asphaltierte Hauptachsen kreuzen sich in der Mitte und halten das
Patrouillennetz zusammen. Dazwischen liegen Wiesen, Baumgruppen und ein
runder zentraler Platz. Kopfsteinwege führen diagonal in die vier Parkviertel
und als Ring um den Zentralplatz. So wechseln sich offene Sichtachsen und
Deckung durch Bäume ab, ohne die Polizei nur auf den Außenring zu beschränken.

Der Spielstart liegt südlich der Mitte auf der Nord-Süd-Achse. Café und
Pavillon flankieren den nördlichen Zugang, ein Gartenhaus ergänzt den
südwestlichen Parkbereich. Acht einzeln stehende Sprühwände und die
Hausfassaden bilden die Zielbereiche.

## Kartenaufbau

Alle Koordinaten sind nullbasiert als `(x,z)`; Rechtecke werden als
`(x0,z0,x1,z1)` einschließlich der Randzellen angegeben.

- **Perimeter und Patrouillenring:** `#` am Kartenrand; asphaltierter Ring in
  `x=8..15` und `x=112..119` sowie `z=8..15` und `z=112..119`.
- **Hauptachsen:** Asphalt in `x=60..67` über die gesamte Kartenhöhe und in
  `z=60..67` über die gesamte Kartenbreite.
- **Zentralplatz:** Kopfsteinpflaster bis Radius 18 um `(64,64)`, Platzrand
  `X` bis Radius 19. Der asphaltierte Kreuzungsbereich bleibt darin erhalten.
- **Rundweg:** weiterer Kopfsteinring mit Radius 24 bis 26 um das Zentrum.
- **Diagonalwege:** je drei Nodes breit von `(52,52)` nach `(16,16)`, von
  `(76,52)` nach `(111,16)`, von `(52,76)` nach `(16,111)` und von `(76,76)`
  nach `(111,111)`.
- **Café und Pavillon:** zwei `H`-Rechtecke `(38,20,50,28)` und
  `(78,20,90,28)` mit Kopfstein-Vorfeldern und Verbindung zur Nordachse.
- **Gartenhaus:** `H`-Rechteck `(38,93,50,103)` mit Südvorfeld
  `(36,104,52,107)`, Ostverbindung `(51,96,59,98)` zur Nord-Süd-Achse und
  Südverbindung `(44,108,46,111)` zum Patrouillenring.
- **Bäume:** 27 `T`-Zellen, davon zwei auf dem Zentralplatz und 25 in acht
  aufgelockerten Gruppen. Wege und Asphalt bleiben frei.
- **Spawn:** `P=(64,88)` auf Asphalt.

### Sprühziele

| Ziel | Position | Anschluss |
|---|---|---|
| Café | `(44,31)` | Kopfstein-Vorfeld an der Nordachse |
| Pavillon | `(84,31)` | Kopfstein-Vorfeld an der Nordachse |
| Plaza Nordwest | `(54,54)` | Zentralplatz, ersetzt einen Plaza-Baum |
| Plaza Südost | `(74,74)` | Zentralplatz, ersetzt einen Plaza-Baum |
| Nordwest | `(24,48)` | Kurzer Parkweg zum Westring |
| Nordost | `(104,48)` | Kurzer Parkweg zum Ostring |
| Südwest | `(24,80)` | Kurzer Parkweg zum Westring |
| Südost | `(104,80)` | Kurzer Parkweg zum Ostring |

Die beiden anderen Plaza-Bäume bleiben bei `(74,54)` und `(54,74)` erhalten.
Der kleinste paarweise Abstand der acht `S`-Marker beträgt etwa **25,08 Nodes**
und erfüllt damit die strenge Regel **mehr als 24 Nodes**. Jede Sprühwand und
jede Laterne hat einen erreichbaren benachbarten Weg.

### Sprühflächen und Reserve

Die erste Fassung bot bei gut erreichbaren `S`- und Hauswandpositionen auf
gleicher Höhe maximal sechs paarweise gültige Symbole – genau den damaligen
Bedarf, aber keine Reserve. Die erweiterte Fassung hat:

- **8 `S`-Marker**, die bereits paarweise mehr als 24 Nodes Abstand haben;
- **9 nachgewiesene Wandpositionen** einschließlich dreier Haus-Eckzellen.

Der feste Kapazitätszeuge `CAPACITY_WITNESS` enthält:

```text
(24,48) (24,80) (50,28) (50,103) (54,54)
(74,74) (90,28) (104,48) (104,80)
```

Die Positionen `(50,28)` und `(90,28)` liegen an Café beziehungsweise
Pavillon, `(50,103)` am Gartenhaus. Der kleinste Abstand im Zeugen beträgt
etwa **24,41 Nodes**. Validator und ein eigener Test prüfen für alle neun
Positionen Wandmaterial, direkten erreichbaren Nachbar und paarweise einen
Abstand von strikt mehr als 24 Nodes. Bei `! symbole: 8` bleibt damit
**eine Reserve**.

Die separate Maximumsanalyse aller zugänglichen `S`- und Haus-Randzellen kam
für diese Variante ebenfalls auf **9 Positionen**. Das ist eine konservative
Betrachtung sichtbarer Wände auf gleicher Höhe, nicht die theoretische
Gesamtkapazität: Das Spiel erlaubt derzeit auch das Besprühen anderer Nodes
wie Boden oder Perimeter und unterschiedliche Höhen.

### Polizei, Passanten und Laternen

- `C`: 7 Marker – `(11,32)`, `(116,32)`, `(32,11)`, `(96,11)`, `(32,116)`,
  `(96,116)`, `(64,40)`
- `N`: 18 Marker – vier am West-/Ostring, vier am Nord-/Südring, vier an der
  Nord-Süd-Achse und sechs an der Ost-West-Achse; die vollständigen Koordinaten
  stehen in `tools/gen_stadtpark.py`
- `L`: 14 Laternen – vier an Café/Pavillon, vier am Zentralplatz, vier an den
  äußeren Sprühzielen und zwei am Gartenhaus

Alle `C`-, `N`- und `P`-Marker besitzen eine vollständig asphaltierte 5×5-
Umgebung. Die Marker-Anzahlen entsprechen genau den Metadaten.

## Metadaten

| Parameter | Wert | Begründung |
|---|---:|---|
| `zeit` | 420 | 7 Minuten für die größeren Wege |
| `symbole` | 8 | acht Ziele, neunter Wandplatz als Reserve |
| `cops` | 7 | Patrouillen auf Ring und beiden Achsen |
| `passanten` | 18 | belebter Park, weniger als im Nachtlevel |
| `abstand` | 24 | Verteilung über den ganzen Park; genau 24 zählt nicht |
| `spieler_min` / `spieler_max` | 2 / 6 | kooperatives Level für mittlere Gruppen |
| `seed` | 5 | stabiler kartenspezifischer Zufallsseed |
| `tageszeit` | 0.5 | Mittag, gute Lesbarkeit von Wegen und Deckung |
| `polizei_tempo` | 2.0 | wie der globale Default, hier explizit am Level fixiert |
| `skin` | default | vorhandene Stadtmaterialien |

Diese Werte sind produktiv eingestellt und vom User als spielbar bestätigt;
weiteres Feintuning bleibt möglich.

## Verwendete Kartenzeichen

| Zeichen | Bedeutung |
|---|---|
| `#` | unüberwindbarer Perimeter |
| `-` | Asphalt für Patrouillen und Marker |
| `,` | Kopfstein-Parkwege und Platzflächen |
| `X` | Platzrand |
| `G` | Wiese |
| `T` | Baum und Sichtschutz |
| `H` | Café, Pavillon und Gartenhaus über den vorhandenen Haus-Builder |
| `S` | vier Nodes hohe Sprühwand |
| `L` | Laterne |
| `P` | Spieler-Spawn |
| `C` | Polizei-Spawn |
| `N` | Passanten-Spawn |

## Validierung

Der Generator prüft bei jedem Lauf:

- 128×128-Maße, geschlossener Perimeter und ausschließlich bekannte Zeichen;
- exakte Marker-, Gebäude-, Laternen- und Sprühzielpositionen;
- drei `H`-Komponenten und mindestens 24 Bäume;
- freie 5×5-Umgebung für alle `C`-, `N`- und `P`-Marker;
- zusammenhängendes Asphalt-Netz und zusammenhängende begehbare Parkflächen;
- erreichbare Nachbarn für alle Sprühwände und Laternen;
- paarweise Abstände von strikt mehr als 24 Nodes bei allen `S`-Markern;
- den neunpositionigen Kapazitätszeugen mit einer Reserve über den Metadaten.

Aktueller Stand: **4.800 zusammenhängende asphaltierte Zellen**, **15.450
zusammenhängend begehbare Zellen**, **27 Bäume**, **377 `H`-Zellen** in drei
Gebäuden, **8 Sprühziele** und **14 Laternen**.

Vier Tests in `tools/test_generators.py` prüfen die reproduzierbare produktive
TXT und Doku-Kopie, die Sprühflächen-Reserve, die pixelidentische Preview und
die Verarbeitung durch den produktiven Minimap-Renderer (384×384 Pixel).
Sechs Behavior-Checks decken zusätzlich Meta, Marker und Patrouillenroute,
gebauten Spawn und Sprühwände, Gebäude und Gartenhausweg, Level-Menü sowie den
Auto-Advance von Level 4 zu Level 5 ab. Die Preview verwendet ausschließlich
die von Pillow mitgelieferte Schrift und hängt damit nicht von Systemfonts ab.
Gesamtlauf aktuell: **742/742 Behavior-Checks und 47/47 Unittests**.

## Einbindung und Grenzen

- **Produktiv eingebunden:** `level5.txt` und `agitator_mapgen_minimap_level5.png`
  liegen in `mods/agitator_mapgen/`; das dynamische Level-Menü bietet Level 5
  an und die Siegfolge endet nach diesem Level.
- **Keine neuen Builder:** Wasser, Spielplatzgeräte, Bänke, Beete und eigene
  Café-/Pavillon-/Gartenhaus-Builder sind nicht enthalten, weil dafür derzeit
  keine Kartenzeichen bzw. Builder existieren. Alle drei Gebäude nutzen
  bewusst die vorhandenen `H`-Häuser.
- **User-Playtest:** Der User hat den Stadtpark als spielbar bestätigt.
  Zusätzliche native Collision-, Lighting- oder automatisierte Gameplay-Tests
  wurden nicht von mir durchgeführt; Geometrie und Erreichbarkeit sind mit dem
  Python-Validator, den Lupa-Behavior-Checks und dem produktiven Minimap-Renderer
  geprüft.

Kartenänderungen gehören ausschließlich in `tools/gen_stadtpark.py`. Der
Generator schreibt Produktiv- und Doku-TXT gemeinsam; `tools/gen_minimap.py`
erzeugt danach alle fünf produktiven Minimaps.
