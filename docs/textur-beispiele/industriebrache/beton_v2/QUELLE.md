# Quelle der Beton-Textur (beton_v2)

Die Beton-Bodenplatte v2 wurde aus einem fremden SVG abgeleitet. Die
Quellenangabe muss bei jeder weiteren Verwendung (auch bei Integration
ins Spiel, z. B. im Rahmen von #103/#104) mitgefuehrt werden.

## Original

- **Titel:** Concrete texture
- **Kuenstler:** rejon — https://openclipart.org/artist/rejon
- **Quelle:** https://openclipart.org/detail/182001/concrete-texture
  (im SVG-Metadaten-Eintrag: https://openclipart.org/detail/182001/concrete-texture-by-rejon-182001)
- **Plattform:** Openclipart (https://openclipart.org)
- **Datum:** 2013-08-20
- **Lizenz:** Public Domain (Creative Commons Public Domain Dedication,
  http://creativecommons.org/licenses/publicdomain/) — laut den
  cc:license-Metadaten in der SVG-Datei selbst.

## Datei

- `quelle_beton_original.svg` — unveraendertes Original (1944x2592,
  8570 Pfade) inkl. der Original-Metadaten (dc:title, dc:creator,
  dc:source, cc:license).

## Ableitung

- `ableiten.py` rendert das Original (eigener Python-Rasterizer),
  skaliert einen 512x512-Crop (716,300 — Crop "oben", User-Wahl) auf
  64x64 (LANCZOS) und macht das Ergebnis per Offset-Blend nahtlos
  kachelbar.
- Ergebnis: `beispiel_boden_betonplatten_v2.png` (64x64) sowie der
  SVG-Wrapper `beispiel_boden_betonplatten_v2.svg` (bettet das PNG ein).
- Alternativ-Crops: `alternativ_mitte.png`, `alternativ_unten.png`
  (mit Kachelproben `alternativ_probe_*.png`).

## Hinweis fuer die Integration

Public Domain erfordert rechtlich keine Namensnennung — wir fuehren die
Quelle trotzdem aus Respekt vor der Arbeit des Kuenstlers mit. Bei der
Uebernahme in die Spiel-Texturen (agitator_nodes) gehoert dieser
Quellenverweis in die dortige Doku/README und in den Textur-Header.
