# Quelle der Plattenbau-Fassade

## Upload

- Dateiname: `RibbedConcrete2.svg`
- Bereitstellung: vom User in diesem Projekt hochgeladen
- Originalgröße: 1024×1024 Pixel, 6.216.164 Bytes
- Originalelemente: 32.402 `<path>`-Elemente
- SHA-256: `58d570e07c9873a81714bc0e0edb99ad58ff7c68a4820617fd047cbe88f3dfb0`
- Lizenzmetadaten oder externe Quellen-URL: im Upload nicht enthalten

Die fehlenden Lizenzmetadaten wurden nicht aus dem Upload abgeleitet. Der
User hat anschließend die folgende OpenClipart-Seite ausdrücklich als externe
Quelle des Uploads identifiziert.

## Externe Quelle und Lizenz

- **Titel:** Ribbed concrete
- **Künstler:** Firkin — https://openclipart.org/artist/Firkin
- **Detailseite:** https://openclipart.org/detail/265263/ribbed-concrete
- **SVG-Download:** https://openclipart.org/download/265263/RibbedConcrete.svg
- **Datum:** 2016-10-29 (Angabe auf der Detailseite)
- **Lizenz:** CC0 1.0 — https://creativecommons.org/publicdomain/zero/1.0/
  (Angabe auf der Detailseite)
- **Weitere Quellenangabe auf der Detailseite:** "From an image on
  opengameart.org shared by scouser". Dort ist kein konkreter Link angegeben.

Der Download ist 2.521.730 Bytes groß, enthält 10.867 Pfade und hat SHA-256
`a63fe3b9a0927e79a57eb3abed96c4378a8c793a354461c5a8f75fd3356ea0af`.
Er ist byteidentisch mit dem bereits vorhandenen Original
`../industriebrache/hallentor_v2/quelle_ribbed_concrete_original.svg`; eine
zweite Kopie wird nicht committed.

Upload und OpenClipart-Download sind **nicht byteidentisch**: Dateigröße,
Pfadzahl und SHA-256 unterscheiden sich. Da der Upload nicht im Repo
vorliegt, ist keine vollständige Bearbeitungskette oder Pixelidentität
belegt. Die Zuordnung beruht auf der ausdrücklichen Nutzerangabe; der
Bildabgleich zeigt ein ähnliches Rippenmotiv, beweist aber keine identische
Bearbeitungskette.
CC0 1.0 wird für das so identifizierte OpenClipart-Material dokumentiert,
keine SharpNet-Herkunft angenommen.

## Ableitung „Fugen dezent“

1. 1024×1024 mit LANCZOS auf 64×64 skalieren.
2. `UnsharpMask(radius=1.0, percent=60, threshold=2)` anwenden.
3. Dezente Plattenfugen alle 16 Pixel ergänzen: dunkle Fuge mit Alpha 55,
   helle Kante mit Alpha 27.
4. Mit `Image.Quantize.MEDIANCUT` auf 16 Farben quantisieren, ohne Dithering.
5. Als PNG-Wrapper-SVG wie bei den anderen abgeleiteten Stadt-Texturen
   ablegen; keine Originalpfade übernehmen.

Die Bildprüfung einer 2×2-Kachel der finalen Fassung ergab keine konkreten
Renderingfehler. Frühere stärkere Schärfungs-, Weichzeichnungs- und
Rechteckvarianten sind nicht produktiv.

## Produktive Dateien und Reproduktion

- `mods/agitator_nodes/textures/agitator_plattenbau.svg`
  – 14.491 Bytes, PNG-Wrapper ohne `<path>`-Elemente
  – SHA-256: `237b8be11c2f251819afd3869bb197f773c4ab41e7b795877ec1967070951783`
- `mods/agitator_nodes/textures/agitator_plattenbau.png`
  – 64×64 Pixel, 16 Farben, 3.423 Bytes
  – SHA-256: `40be26acddc6e0be063651ae5474f1d760dd428d6e4557c209fdb4edb583962e`

Vom Repo-Root reproduziert

```bash
python3 tools/gen_plattenbau_texturen.py
```

das PNG deterministisch aus dem committeten SVG-Wrapper. Dabei wird der
vorhandene `gen_industrie_texturen.generate`-Rasterizer beziehungsweise
PNG-Decoder mit `gen_textures.write_png` verwendet. Die Reproduzierbarkeit,
Bildgröße, Farbzahl und das Fehlen der Originalpfade sind in
`tools/test_generators.py` getestet. Level 7 nutzt die Textur im Skin
`plattenbau` für H-Außenwände und S-Sprühflächen.
