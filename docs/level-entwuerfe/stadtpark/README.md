# Level 5 „Stadtpark“ – Kartenvorschlag

**Status:** eigenständiger Entwurf auf `main` `e70f6fe` (Merge von PR #106).
Die Karte ist noch **nicht** als produktives `level5.txt` eingebunden. Ziel
dieses Vorschlags ist zuerst die Abstimmung von Layout und Spielgefühl.

![Stadtpark-Kartenvorschlag](stadtpark_128.png)

## Dateien

- `gen_stadtpark.py` – deterministischer Generator, Validator und Preview-Renderer
- `stadtpark_128.txt` – erzeugte 128×128-Textkarte mit Metadaten
- `stadtpark_128.png` – erzeugte Draufsicht mit Legende
- `README.md` – Konzept, Koordinaten und bewusst offene Entscheidungen

Neu erzeugen vom Repository-Root:

```sh
python3 docs/level-entwuerfe/stadtpark/gen_stadtpark.py
```

## Konzept

Der Stadtpark liegt innerhalb eines asphaltierten Stadtstraßenrings. Zwei
ebenfalls asphaltierte Hauptachsen kreuzen sich in der Mitte und halten das
Patrouillennetz zusammen. Dazwischen liegen Wiesen, Baumgruppen und ein
runder zentraler Platz. Kopfsteinwege führen diagonal in die vier Parkviertel
und als Ring um den Zentralplatz. So wechseln sich offene Sichtachsen und
Deckung durch Bäume ab, ohne die Polizei nur auf den Außenring zu beschränken.

Der Spielstart liegt südlich der Mitte auf der Nord-Süd-Achse. Café und
Pavillon flankieren den nördlichen Zugang. Sechs einzeln stehende Sprühwände
sind über den Park verteilt und bilden die vorgeschlagenen Zielbereiche.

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
- **Bäume:** 29 `T`-Zellen, davon vier auf dem Zentralplatz und der Rest in
  acht aufgelockerten Gruppen. Wege und Asphalt bleiben frei.
- **Spawn:** `P=(64,88)` auf Asphalt.

### Sprühziele

| Ziel | Position | Anschluss |
|---|---|---|
| Café | `(44,31)` | Kopfstein-Vorfeld an der Nordachse |
| Pavillon | `(84,31)` | Kopfstein-Vorfeld an der Nordachse |
| Nordwest | `(24,48)` | Kurzer Parkweg zum Westring |
| Nordost | `(104,48)` | Kurzer Parkweg zum Ostring |
| Südwest | `(24,80)` | Kurzer Parkweg zum Westring |
| Südost | `(104,80)` | Kurzer Parkweg zum Ostring |

Der kleinste paarweise Abstand beträgt etwa **26,25 Nodes** und erfüllt damit
das vorgeschlagene `! abstand: 24`. Jede Sprühwand und jede Laterne hat einen
erreichbaren benachbarten Weg.

### Polizei, Passanten und Laternen

- `C`: 7 Marker – `(11,32)`, `(116,32)`, `(32,11)`, `(96,11)`, `(32,116)`,
  `(96,116)`, `(64,40)`
- `N`: 18 Marker – vier am West-/Ostring, vier am Nord-/Südring, vier an der
  Nord-Süd-Achse und sechs an der Ost-West-Achse; die vollständigen Koordinaten
  stehen in `gen_stadtpark.py`
- `L`: 12 Laternen – je vier an Café/Pavillon und Zentralplatz sowie vier
  an den äußeren Sprühzielen

Alle `C`-, `N`- und `P`-Marker besitzen eine vollständig asphaltierte 5×5-
Umgebung. Die Marker-Anzahlen entsprechen genau den Metadaten.

## Vorgeschlagene Metadaten

| Parameter | Wert | Begründung |
|---|---:|---|
| `zeit` | 420 | 7 Minuten für die größeren Wege |
| `symbole` | 6 | sechs verteilte Sprühziele |
| `cops` | 7 | Patrouillen auf Ring und beiden Achsen |
| `passanten` | 18 | belebter Park, weniger als im Nachtlevel |
| `abstand` | 24 | Verteilung über den ganzen Park |
| `spieler_min` / `spieler_max` | 2 / 6 | kooperatives Level für mittlere Gruppen |
| `seed` | 5 | stabiler kartenspezifischer Zufallsseed |
| `tageszeit` | 0.5 | Mittag, gute Lesbarkeit von Wegen und Deckung |
| `polizei_tempo` | 2.0 | Vorschlag zwischen Stadtviertel und Nachtlevel |
| `skin` | default | vorhandene Stadtmaterialien |

Diese Werte sind Teil des Entwurfs und noch nicht durch einen Spieltest
abgestimmt.

## Verwendete Kartenzeichen

| Zeichen | Bedeutung |
|---|---|
| `#` | unüberwindbarer Perimeter |
| `-` | Asphalt für Patrouillen und Marker |
| `,` | Kopfstein-Parkwege und Platzflächen |
| `X` | Platzrand |
| `G` | Wiese |
| `T` | Baum und Sichtschutz |
| `H` | Café/Pavillon über den vorhandenen Haus-Builder |
| `S` | vier Nodes hohe Sprühwand |
| `L` | Laterne |
| `P` | Spieler-Spawn |
| `C` | Polizei-Spawn |
| `N` | Passanten-Spawn |

## Validierung

Der Generator prüft bei jedem Lauf:

- 128×128-Maße, geschlossener Perimeter und ausschließlich bekannte Zeichen;
- exakte Marker-, Gebäude-, Laternen- und Sprühzielpositionen;
- zwei `H`-Komponenten und mindestens 24 Bäume;
- freie 5×5-Umgebung für alle `C`-, `N`- und `P`-Marker;
- zusammenhängendes Asphalt-Netz und zusammenhängende begehbare Parkflächen;
- erreichbare Nachbarn für alle Sprühwände und Laternen;
- paarweisen Mindestabstand der sechs Sprühziele.

Aktueller Stand: **4.800 zusammenhängende asphaltierte Zellen**, **15.595
zusammenhängend begehbare Zellen**, **29 Bäume**, **234 `H`-Zellen** in zwei
Gebäuden und **6 Sprühziele**.

Die Tests in `tools/test_generators.py` prüfen zusätzlich die reproduzierbare
TXT, die pixelidentische Preview und die Verarbeitung durch den produktiven
Minimap-Renderer (384×384 Pixel). Die Preview verwendet ausschließlich die
von Pillow mitgelieferte Schrift und hängt damit nicht von Systemfonts ab.
Gesamtlauf aktuell: **46/46 Unittests**.

## Bewusst offen

- **Kein produktiver Level-5-Eingriff:** keine Datei unter
  `mods/agitator_mapgen/levels/`, keine produktive Minimap und keine Änderung
  an Level-Menü oder Siegfolge in diesem Vorschlag.
- **Keine neuen Builder:** Wasser, Spielplatzgeräte, Bänke, Beete und ein
  eigene Café-/Pavillon-Builder sind nicht enthalten, weil dafür derzeit
  keine Kartenzeichen bzw. Builder existieren. Café und Pavillon nutzen
  bewusst die vorhandenen `H`-Häuser.
- **Kein nativer Luanti-Lauf:** Geometrie und Erreichbarkeit wurden mit dem
  Python-Validator und dem produktiven Minimap-Renderer geprüft, nicht mit
  einem nativen Collision-, Lighting- oder Gameplay-Test.

Nach Rückmeldung zum Layout wären die nächsten Schritte ein produktiver
Generator, `level5.txt`, die Level-5-Minimap sowie Menu-, Doku- und
Gameplay-Tests.
