# Quelle der Schotter-Textur (schotter_v2)

Die Schotter-Textur v2 wurde aus einem fremden SVG abgeleitet. Die
Quellenangabe muss bei jeder weiteren Verwendung (auch bei Integration
ins Spiel, z. B. im Rahmen von #103/#104) mitgefuehrt werden.

## Original

- **Titel:** Stones
- **Kuenstler:** Firkin — https://openclipart.org/artist/Firkin
- **Detailseite:** https://openclipart.org/detail/264715/stones
- **SVG-Download:** https://openclipart.org/download/264715/Stones.svg
- **Plattform:** Openclipart (https://openclipart.org)
- **Datum:** 2016-10-22 (Angabe auf der Detailseite)
- **Lizenz:** CC0 1.0 / Public Domain —
  https://creativecommons.org/publicdomain/zero/1.0/
  (Angabe auf der Detailseite)
- **Weitere Quellenangabe auf der Detailseite:** "From an image on
  opengameart.org shared by Scouser". Dort ist kein konkreter
  Link angegeben.

Das Original ist 1024x1024 gross, 13.258.915 Bytes schwer und besteht aus
73.106 Pfaden. Es wird wegen dieser Groesse nicht ins Repository kopiert;
der Download-Link oben ist die Referenz.

## Ableitung

- `ableiten.py` rendert das Original mit dem Pfad-Parser aus
  `../beton_v2/ableiten.py` auf 1024x1024.
- Verwendet wird der mittige 512x512-Crop `(256,256)` bis `(768,768)`.
- Ein Offset-Blend mit Smoothstep-Maske wird bereits auf 512x512
  angewendet; erst danach folgt die Skalierung auf 64x64 mit LANCZOS.
  Diese Variante wurde gegen vollstaendige und staerkere Crops sowie
  gegen eine ungeblendete Fassung verglichen.
- Neun Pfade ohne `fill`-Attribut werden SVG-konform schwarz gerendert.
  Der SVG-eigene Filter wird beim Preview-Rendering nicht ausgewertet.
- `beispiel_boden_schotter_v2.svg` ist wie bei `beton_v2` ein
  SVG-Wrapper mit eingebettetem PNG. Er reproduziert die 64x64-Textur
  in jedem SVG-Renderer exakt; es ist keine reine Vektorform-Nachbildung.

## Reproduktion

Das Original wird nicht committed. Entweder automatisch laden:

```sh
python3 ableiten.py --download
```

oder eine vorhandene Datei angeben:

```sh
STONES_SOURCE=/pfad/Stones.svg python3 ableiten.py
```

Das Skript erzeugt PNG, SVG-Wrapper, Original- und Ableitungsvorschau,
Kachelprobe und Vergleichsbild deterministisch neu.

## Dateien

- `beispiel_boden_schotter_v2.png` — gerenderte 64x64-Textur.
- `beispiel_boden_schotter_v2.svg` — SVG-Wrapper mit ebendiesem PNG.
- `ableiten.py` — reproduzierbare Ableitung inklusive Optional-Download.
- `original_vorschau.png` — 512x512-Vorschau des Originals.
- `ableitung_vorschau.png` — 8-fach vergrosserte neue Textur.
- `kachelprobe.png` — nahtlose 2x2-Kachelprobe.
- `vergleich.png` — Original, bisherige prozedurale Variante und neue
  Ableitung nebeneinander.

## Hinweis fuer die Integration

CC0 erfordert rechtlich keine Namensnennung — wir fuehren die Quelle
trotzdem aus Respekt vor der Arbeit des Kuenstlers mit. Bei der Uebernahme
in die Spiel-Texturen (agitator_nodes) gehoert dieser Quellenverweis in die
dortige Doku/README, in `docs/TEXTURE_SOURCES.md` und in den Textur-Header.
Der Hinweis auf Scouser/opengameart.org aus der Openclipart-Detailseite
sollte mitgefuehrt werden.
