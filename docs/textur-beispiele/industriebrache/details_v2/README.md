# Detaillierte Varianten der Industrie-Texturen

Diese vier SVGs sind prozedurale Detailvarianten der bisherigen Beispiele
aus Issue #103. Die Originaldateien eine Ebene hoeher bleiben unveraendert.
Die alte Betonplatte ist durch `../beton_v2/` abgedeckt, die alte
Backsteinmauer durch `../alte_mauer/`.

Alle Varianten sind eigene Entwicklungen ohne externe Bildquelle. Sie
bleiben 64x64 gross, als SVG editierbar und verwenden nur Formen, die der
vorhandene Textur-Renderer verarbeiten kann.

| Textur | Formen bisher | Formen neu | Fill-Werte neu | Wesentliche Details |
|---|---:|---:|---:|---|
| Fabrikfassade/Klinker | 97 | 229 | 11 | Farbvariation pro Stein, Flecken, Kantenabnutzung, ausgebroeckelte Ecken und unruhigere Moertelfugen |
| Hallentor/Metall | 48 | 162 | 16 | Paneelfugen, zusaetzliche Verschraubungen, Rostfahnen, Kratzer und Schmutz; Warnstreifen bleibt erhalten |
| Boden/Schotter | 144 | 296 | 11 | Kantige gestufte Bruchsteine und wenige runde Kiesel mit Schatten, Facetten und Highlights statt achsenparallelem Pixelrauschen |
| Dach/Sheddach | 17 | 171 | 20 | Metallpaneele, vier Glasfelder mit Reflexen, Schrauben, Rostfahnen, Kratzer und Schmutzlaeufer |

"Formen" zaehlt `rect`-, `circle`- und `ellipse`-Elemente einschließlich der
Rechtecke in der Hallentor-Pattern-Definition.

## Übersichtsbilder

- `kontaktbogen_vorher_nachher.png` — alle vier Texturen paarweise alt/neu.
- `kontaktbogen_detailliert.png` — die vier neuen Texturen in grosser Ansicht.
- `kachelproben.png` — 2x2-Kachelproben aller vier neuen Texturen.
- `beispiel_*_vergleich.png` — einzelne Vergleiche in 8-facher Vergroesserung.

Die `beispiel_*.svg`-Dateien sind die editierbaren Quellen; die gleichnamigen
`beispiel_*.png`-Dateien sind die gerenderten 64x64-Texturen.

## Pruefung

- Alle vier SVGs wurden mit dem produktiven Renderer aus PR #105
  (`tools/gen_industrie_texturen.py`) gerendert; die committed PNGs sind
  pixelidentisch.
- XML und Elementzahlen wurden geprueft; keine Pfade oder Polylinien.
- Die 2x2-Kachelproben wurden visuell auf Nähte, Farbsprünge und Rahmenartefakte
  geprueft.

## Weitere Vorlagen

Fuer **Schotter** liegt inzwischen eine aus der Openclipart-Vorlage
"Stones" von Firkin abgeleitete Version unter `../schotter_v2/` vor.
Die prozedurale Datei in diesem Ordner bleibt als Vergleich erhalten.

Fuer **Sheddach** liegt inzwischen eine aus der Openclipart-Vorlage
"Corrugated asbestos" von Firkin abgeleitete Version unter
`../sheddach_v2/` vor: als Hauptvariante mit Plattennaht und als
Alternative mit reinem Sickenfeld. Auch hier bleibt die prozedurale
Datei als Vergleich erhalten.

Fuer **Hallentor** liegt inzwischen eine aus der Openclipart-Vorlage
"Ribbed concrete" von Firkin abgeleitete Version unter `../hallentor_v2/`
vor. Die Hauptvariante ergaenzt eigene Rahmen, Schrauben, Paneelfugen und
einen Warnstreifen; die Alternative enthaelt nur das abgeleitete Material.
Auch hier bleibt die prozedurale Datei als Vergleich erhalten.

Die **alte Backsteinmauer** ist separat unter `../alte_mauer/` aus
"Old brick wall 3" abgeleitet und mit 200 Rechtecken fertig. Davon
zu unterscheiden ist die **Klinker-Fabrikfassade** in diesem Ordner:
Auch sie ist bereits als prozedurale Detailversion mit 229 Formen
vorhanden. Eine weitere Ableitung der Fassade aus einer externen
Vorlage waere optional; es fehlt nicht die Klinkertextur selbst.
