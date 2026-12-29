# Quelle der Sheddach-Textur (sheddach_v2)

Die Sheddach-Textur wurde aus einem fremden SVG abgeleitet. Die Quellenangabe
muss bei jeder weiteren Verwendung, auch bei der Integration ins Spiel im
Rahmen von #103/#104, mitgeführt werden.

## Original

- **Titel:** Corrugated asbestos
- **Künstler:** Firkin — https://openclipart.org/artist/Firkin
- **Detailseite:** https://openclipart.org/detail/264812/corrugated-asbestos
- **SVG-Download:** https://openclipart.org/download/264812/CorrugatedAsbestos.svg
- **Plattform:** Openclipart (https://openclipart.org)
- **Datum:** 2016-10-24 (Angabe auf der Detailseite)
- **Lizenz:** CC0 1.0 / Public Domain —
  https://creativecommons.org/publicdomain/zero/1.0/
  (Angabe auf der Detailseite)
- **Weitere Quellenangabe auf der Detailseite:** "From an image on
  opengameart.org shared by scouser". Dort ist kein konkreter Link angegeben.

Das Original ist 1024x672 gross, 1.947.769 Bytes schwer und besteht aus
9.434 Pfaden. Es liegt als `quelle_corrugated_asbestos_original.svg` bei,
damit die Ableitung offline reproduzierbar ist.

## Ableitung

- `ableiten.py` rendert das Original mit dem Pfad-Parser aus
  `../beton_v2/ableiten.py` auf 1024x672.
- Die Sickenperiode wurde mit etwa 37 Pixeln bestimmt. Der 296x296-Crop
  umfasst damit acht Perioden.
- **Finale Textur:** Crop `(32,172)` bis `(328,468)` mit der Plattennaht in
  der Mitte; Ergebnis `beispiel_dach_sheddach_v2.png` und zugehöriger
  SVG-Wrapper.
- Ein Plateau-Offset-Blend mit `inner=0.50` und `outer=0.90` glättet nur die
  äußeren Übergänge und lässt die Bildmitte unverändert. Erst danach folgt
  die Skalierung auf 64x64 mit LANCZOS.
- Ein Pfad ohne `fill`-Attribut wird SVG-konform schwarz gerendert. Der
  SVG-eigene Filter wird beim Rendering nicht ausgewertet.
- Der SVG-Wrapper mit eingebettetem PNG entspricht den Wrappern bei
  `beton_v2` und `schotter_v2`; er ist keine reine Vektorform-Nachbildung.

## Reproduktion

Das Original ist committed, daher genügt offline:

```sh
python3 ableiten.py
```

Falls die Originaldatei fehlt, kann sie mit `python3 ableiten.py --download`
nachgeladen oder über `SHEDDACH_SOURCE=/pfad/Datei.svg` angegeben werden.
Das Skript erzeugt ausschließlich das finale PNG und den SVG-Wrapper.

## Dateien

- `beispiel_dach_sheddach_v2.png` und `.svg` — finale Textur mit Plattennaht.
- `ableiten.py` — reproduzierbare Ableitung genau dieser finalen Dateien.
- `quelle_corrugated_asbestos_original.svg` — unverändertes Original.

Frühere Sickenfeld-Alternativen und Vorschaubilder sind entfernt.

## Hinweis zur Integration

CC0 erfordert rechtlich keine Namensnennung — wir führen die Quelle trotzdem
aus Respekt vor der Arbeit des Künstlers mit. Bei der Übernahme in die
Spiel-Texturen (agitator_nodes) gehört dieser Quellenverweis in die dortige
Doku/README, in `docs/TEXTURE_SOURCES.md` und in den Textur-Header. Der Hinweis
auf Scouser/opengameart.org aus der Openclipart-Detailseite sollte mitgeführt
werden.
