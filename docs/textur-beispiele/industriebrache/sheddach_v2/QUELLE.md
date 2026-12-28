# Quelle der Sheddach-Texturen (sheddach_v2)

Die beiden Sheddach-Texturen wurden aus einem fremden SVG abgeleitet.
Die Quellenangabe muss bei jeder weiteren Verwendung (auch bei Integration
ins Spiel, z. B. im Rahmen von #103/#104) mitgefuehrt werden.

## Original

- **Titel:** Corrugated asbestos
- **Kuenstler:** Firkin — https://openclipart.org/artist/Firkin
- **Detailseite:** https://openclipart.org/detail/264812/corrugated-asbestos
- **SVG-Download:** https://openclipart.org/download/264812/CorrugatedAsbestos.svg
- **Plattform:** Openclipart (https://openclipart.org)
- **Datum:** 2016-10-24 (Angabe auf der Detailseite)
- **Lizenz:** CC0 1.0 / Public Domain —
  https://creativecommons.org/publicdomain/zero/1.0/
  (Angabe auf der Detailseite)
- **Weitere Quellenangabe auf der Detailseite:** "From an image on
  opengameart.org shared by Scouser". Dort ist kein konkreter Link
  angegeben.

Das Original ist 1024x672 gross, 1.947.769 Bytes schwer und besteht aus
9.434 Pfaden. Es liegt als `quelle_corrugated_asbestos_original.svg` bei,
damit die Ableitung offline reproduzierbar ist.

## Ableitung

- `ableiten.py` rendert das Original mit dem Pfad-Parser aus
  `../beton_v2/ableiten.py` auf 1024x672.
- Die Sickenperiode wurde mit etwa 37 Pixeln bestimmt. Beide Crops sind
  296x296 gross und umfassen damit acht Perioden.
- **Haupttextur:** Crop `(32,172)` bis `(328,468)` mit der Plattennaht in
  der Mitte; Ergebnis `beispiel_dach_sheddach_v2.png` und zugehoeriger
  SVG-Wrapper.
- **Alternative:** sauberes Sickenfeld, Crop `(32,340)` bis `(328,636)`;
  Ergebnis `alternativ_ohne_naht.png` und zugehoeriger SVG-Wrapper.
- Ein Plateau-Offset-Blend mit `inner=0.50` und `outer=0.90` glaettet nur
  die aeusseren Uebergaenge und laesst die Bildmitte unveraendert. Diese
  Einstellung wurde gegen den vollstaendigen Standard-Blend und gegen
  ungeblendete Crops verglichen.
- Erst nach dem Blend folgt die Skalierung auf 64x64 mit LANCZOS.
- Ein Pfad ohne `fill`-Attribut wird SVG-konform schwarz gerendert. Der
  SVG-eigene Filter wird beim Preview-Rendering nicht ausgewertet.
- Beide SVGs sind Wrapper mit eingebettetem PNG wie bei `beton_v2` und
  `schotter_v2`; sie sind keine reinen Vektorform-Nachbildungen.

## Reproduktion

Das Original ist committed, daher genuegt offline:

```sh
python3 ableiten.py
```

Falls die Originaldatei fehlt, kann sie mit `python3 ableiten.py
--download` nachgeladen oder ueber `SHEDDACH_SOURCE=/pfad/Datei.svg`
angegeben werden.

## Dateien

- `beispiel_dach_sheddach_v2.png` und `.svg` — Haupttextur mit Plattennaht.
- `alternativ_ohne_naht.png` und `.svg` — reines Sickenfeld.
- `ableiten.py` — reproduzierbare Ableitung beider Varianten.
- `quelle_corrugated_asbestos_original.svg` — unveraendertes Original.
- `original_vorschau.png` — 512x336-Vorschau des Originals.
- `ableitung_vorschau.png` und `alternativ_vorschau.png` — 8-fach
  vergrosserte Varianten.
- `kachelprobe.png` und `alternativ_kachelprobe.png` — 2x2-Proben.
- `vergleich.png` — Original, bisherige prozedurale Variante, neue
  Haupttextur und Alternative nebeneinander.

## Hinweis fuer die Integration

CC0 erfordert rechtlich keine Namensnennung — wir fuehren die Quelle
trotzdem aus Respekt vor der Arbeit des Kuenstlers mit. Bei der Uebernahme
in die Spiel-Texturen (agitator_nodes) gehoert dieser Quellenverweis in die
dortige Doku/README, in `docs/TEXTURE_SOURCES.md` und in den Textur-Header.
Der Hinweis auf Scouser/opengameart.org aus der Openclipart-Detailseite
sollte mitgefuehrt werden.
