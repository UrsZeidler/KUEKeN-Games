# Quelle der Hallentor-Texturen (hallentor_v2)

Die beiden Hallentor-Varianten verwenden eine fremde SVG-Vorlage als
Materialgrundlage. Die Quellenangabe muss bei jeder weiteren Verwendung,
auch bei der Integration ins Spiel im Rahmen von #103/#104, mitgefuehrt
werden.

## Original

- **Titel:** Ribbed concrete
- **Kuenstler:** Firkin — https://openclipart.org/artist/Firkin
- **Detailseite:** https://openclipart.org/detail/265263/ribbed-concrete
- **SVG-Download:** https://openclipart.org/download/265263/RibbedConcrete.svg
- **Plattform:** Openclipart (https://openclipart.org)
- **Datum:** 2016-10-29 (Angabe auf der Detailseite)
- **Lizenz:** CC0 1.0 / Public Domain —
  https://creativecommons.org/publicdomain/zero/1.0/
  (Angabe auf der Detailseite)
- **Weitere Quellenangabe auf der Detailseite:** "From an image on
  opengameart.org shared by scouser". Dort ist kein konkreter Link
  angegeben.

Das Original ist 1024x1024 gross, 2.521.730 Bytes schwer und besteht aus
10.867 Pfaden. Es liegt unveraendert als
`quelle_ribbed_concrete_original.svg` bei, damit die Ableitung offline
reproduzierbar ist.

## Ableitung

- `ableiten.py` rendert das Original mit dem Pfad-Parser aus
  `../beton_v2/ableiten.py` auf 1024x1024. Wie bei den frueheren
  Ableitungen ist der Hintergrund grau; der SVG-eigene Filter wird beim
  Preview-Rendering nicht ausgewertet. Alle 10.867 Pfade haben ein
  `fill`-Attribut.
- Die Rippenperiode wurde per Autokorrelation mit 113,5 Pixeln bestimmt.
  Der Crop `(39,60)` bis `(947,968)` ist 908x908 gross und umfasst damit
  exakt acht Perioden. Nach der Skalierung auf 64x64 entspricht das acht
  Pixeln pro Rippe.
- Ein Plateau-Offset-Blend aus `../sheddach_v2/ableiten.py` mit
  `inner=0.50` und `outer=0.90` glaettet nur die aeusseren Uebergaenge.
  Erst danach folgt die Skalierung auf 64x64 mit LANCZOS.
- **Hauptvariante:** `beispiel_hallentor_v2.png` und `.svg` ergaenzen das
  abgeleitete Material um eigene Torelemente: oben und unten liegende
  Rahmen, Paneelfugen bei y=16/32/48, Verschraubungen und dezente
  Schmutzlaeufer. Der fruehere gelb-schwarze Warnstreifen bei y=52..57 ist
  auf Nutzerwunsch entfernt. Diese Torelemente stammen nicht aus der
  Openclipart-Vorlage.
- **Alternative:** `alternativ_ohne_tor_elemente.png` und `.svg` zeigen
  ausschliesslich das abgeleitete RibbedConcrete-Material ohne zusaetzliche
  Torelemente.
- Beide SVGs sind Wrapper mit base64-eingettetem PNG. Sie sind keine
  reinen Vektorform-Nachbildungen.

## Reproduktion

Das Original ist committed, daher genuegt offline:

```sh
python3 ableiten.py
```

Falls die Originaldatei fehlt, kann sie mit `python3 ableiten.py
--download` nachgeladen oder ueber `HALLENTOR_SOURCE=/pfad/Datei.svg`
angegeben werden. Benoetigt wird Pillow.

## Dateien

- `beispiel_hallentor_v2.png` und `.svg` — Hauptvariante mit Torelementen.
- `alternativ_ohne_tor_elemente.png` und `.svg` — reines Material.
- `ableiten.py` — reproduzierbare Ableitung beider Varianten.
- `quelle_ribbed_concrete_original.svg` — unveraendertes Original.
- `original_vorschau.png` — 512x512-Vorschau des Originals.
- `ableitung_vorschau.png` und `alternativ_vorschau.png` — 8-fach
  vergrosserte Varianten.
- `kachelprobe.png` und `alternativ_kachelprobe.png` — 2x2-Proben.
- `vergleich.png` — Original, bisherige prozedurale Variante, neue
  Torvariante und reine Materialalternative nebeneinander.

## Hinweis fuer die Integration

CC0 erfordert rechtlich keine Namensnennung — wir fuehren die Quelle
trotzdem aus Respekt vor der Arbeit des Kuenstlers mit. Bei der Uebernahme
in die Spiel-Texturen (agitator_nodes) gehoert dieser Quellenverweis in die
dortige Doku/README, in `docs/TEXTURE_SOURCES.md` und in den Textur-Header.
Der Hinweis auf scouser/opengameart.org aus der Openclipart-Detailseite
sollte mitgefuehrt werden.
