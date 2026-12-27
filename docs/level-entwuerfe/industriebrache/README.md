# Industriebrache – generierter 128×128-Entwurf

Dieser Entwurf konkretisiert den Level-Vorschlag „Industriebrache –
Schichtwechsel“ aus Issue #103. **Er ist noch nicht produktiv spielbar:**
`F` (Fabrikhalle) und `R` (runder Schornstein) sind vorgeschlagene neue
Kartenzeichen und haben im aktuellen Mapgen noch keine Builder. Die TXT-Datei
liegt absichtlich nicht unter `mods/agitator_mapgen/levels/`.

## Draufsicht

![Generierte Draufsicht des 128×128-Entwurfs](industriebrache_128.png)

Die Vorschau zeichnet den Schornstein bereits als Kreis mit Radius 3 Nodes.
In der TXT-Datei steht dazu nur ein `R` in der Mitte des 9×9-Betonpads; ein
künftiger Builder soll daraus den vollständigen Kreis erzeugen.

## Dateien

- `industriebrache_128.txt` – vollständige Karte mit Meta-Zeilen und 128
  Kartenzeilen à 128 Zeichen.
- `industriebrache_128.png` – farbige Draufsicht mit Markern und Legende.
- `gen_industriebrache.py` – deterministischer Generator für TXT und PNG;
  validiert die Karte bei jedem Lauf.

## Legende

| Zeichen | Bedeutung im Entwurf |
|---|---|
| `#` | Perimeter-Mauer |
| `-` | Asphaltstraße und Patrouillenroute |
| `.` | Beton-/Industriefläche |
| `,` | Gepflasterter Hof oder Schornsteinpad |
| `G` | Kleine Grünfläche |
| `F` | Grundriss einer Fabrikhalle; Builder und Dach sind noch offen |
| `S` | Sprühziel an einer Hallenwand, genau drei Ziele |
| `P` | Spieler-Spawn |
| `C` | Cop-Spawn, genau drei Marker |
| `N` | Passanten-Spawn, genau sechs Marker |
| `L` | Laterne |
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
| `tageszeit` | 0.5 |
| `polizei_tempo` | 1.8 |

## Marker-Koordinaten

Alle Koordinaten sind nullbasiert als `(x, z)` von oben links.

- `P`: `(64,104)`
- `R`: `(64,20)`; Betonpad von `(60,16)` bis `(68,24)`
- `S`: `(64,74)`, `(22,60)`, `(80,47)`
- `C`: `(29,20)`, `(98,20)`, `(84,110)`
- `N`: `(40,40)`, `(88,40)`, `(40,80)`, `(88,80)`, `(45,110)`, `(64,92)`

## Aufbau und Validierung

Die zentrale Fabrikhalle liegt zwischen Westwerk und Ostwerk. Eine
Straßen-Schleife um die zentrale Halle sowie die südliche Spawn-Achse
ermöglichen zwei Umgehungsrouten. Der Schornstein steht nördlich der Halle
auf einem eigenen Pad und blockiert weder Straßen noch NPC-Spawns.

Der Generator prüft bei jedem Lauf:

- exakt 128 Zeilen mit je 128 Zeichen und geschlossener Perimeter;
- genau `1 P`, `1 R`, `3 S`, `3 C`, `6 N` und `8 L`;
- NPC-Marker auf Straßen, Sprühziele an Hallen mit begehbarer Nachbarzelle;
- freies 9×9-Schornsteinpad ohne Straßen oder Marker;
- zusammenhängende begehbare Fläche von `P` zu allen NPCs und Sprühzielen;
- zusammenhängendes Straßennetz;
- Erreichbarkeit des nördlichen Schornsteinzugs bei separat blockierter
  West- beziehungsweise Ostroute.

Reproduktion mit Pillow:

```sh
python3 gen_industriebrache.py
```

## Nächste Schritte vor einer produktiven Leveldatei

1. `F`-Builder für Fabrikhallen mit Toren, flacher Halle oder Sheddach.
2. `R`-Builder für Kreisgrundriss, Höhe, Rußkranz, Kollision und Minimap.
3. Industrie-Böden über die Level-Skin-/Palettenzuordnung auflösen.
4. Generator in die produktiven Generator-Tests aufnehmen und die Karte erst
   danach als neues `level1.txt` mit dem geplanten Nummerierungs-Shift
   integrieren.
