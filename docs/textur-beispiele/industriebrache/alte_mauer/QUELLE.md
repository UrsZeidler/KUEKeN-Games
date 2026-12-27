# Quelle der alten Backsteinmauer (alte_mauer)

Die Mauer-Textur wurde aus einem fremden SVG abstrahiert. Die
Quellenangabe muss bei jeder weiteren Verwendung (auch bei Integration
ins Spiel, z. B. im Rahmen von #103/#104) mitgefuehrt werden.

## Original

- **Titel:** Old brick wall 3
- **Kuenstler:** Firkin — https://openclipart.org/artist/Firkin
- **Detailseite:** https://openclipart.org/detail/264781/old-brick-wall-3
- **SVG-Download:** https://openclipart.org/download/264781/OldBrickWall3.svg
- **Plattform:** Openclipart (https://openclipart.org)
- **Datum:** 2016-10-24 (Angabe auf der Detailseite)
- **Lizenz:** CC0 1.0 / Public Domain —
  https://creativecommons.org/publicdomain/zero/1.0/
  (Angabe auf der Detailseite)

Das Original ist 1024x1024 gross, 5.586.840 Bytes schwer und besteht aus
28.348 Pfaden mit 25.536 verschiedenen `fill`-Werten. Es wird wegen dieser
Groesse nicht ins Repository kopiert; der Download-Link oben ist die
Referenz.

## Abstraktion fuer Issue #103

- `beispiel_mauer_alte_backsteine.svg` — editierbare 64x64-Fassung mit
  200 Rechtecken und 12 Fill-Farben statt 28.348 Pfaden.
- Uebernommen wurden Laeuferverband, warme Rost-/Brauntoene, heller
  Mörtel sowie wenige Risse, Ausbroeckelungen und Salzausbluehungen.
- Kanten, Flecken und Mörtelvariationen nutzen einzelne halbtransparente
  Rechtecke; es gibt keine Filter, eingebetteten Bitmaps oder Pfade.
- Die aktuelle Detailstufe ergaenzt 83 kleine Rechtecke fuer Materialflecken,
  1-Pixel-Kantenabnutzung, kuerzere Moertelabschnitte, zwei feine Risse und
  zwei schwache Salzausbluehungen. `vergleich_detailstufen.png` zeigt den
  Vorher/Nachher-Vergleich (117 vs. 200 Rechtecke).
- Formen an den Kachelrändern werden auf der gegenueberliegenden Seite
  fortgesetzt. `kachelprobe.png` zeigt die 2x2-Kachelprobe ohne Naht.
- Die Quelle steht zusaetzlich im XML-Kommentar und in `title`/`desc`
  der SVG-Datei.

## Vorschau-Dateien

- `beispiel_mauer_alte_backsteine.png` — gerenderte 64x64-Textur.
- `abstrakt_vorschau.png` — 8-fach vergroesserte Einzelkachel.
- `original_vorschau.png` — 512x512-Vorschau der Originalgeometrie; der
  SVG-eigene Filter wurde beim Preview-Rendering nicht ausgewertet.
- `vergleich_original_abstrakt.png` — Original und Abstraktion nebeneinander.
- `vergleich_detailstufen.png` — bisherige und erweiterte Detailstufe.
- `kachelprobe.png` — 2x2-Kacheln, jeweils 8-fach vergrossert.

## Hinweis fuer die Integration

CC0 erfordert rechtlich keine Namensnennung — wir fuehren die Quelle
trotzdem aus Respekt vor der Arbeit des Kuenstlers mit. Bei der Uebernahme
in die Spiel-Texturen (agitator_nodes) gehoert dieser Quellenverweis in die
dortige Doku/README, in `docs/TEXTURE_SOURCES.md` und in den Textur-Header.
