# Quelle der Plattenbau-Fassade

## Upload

- Dateiname: `RibbedConcrete2.svg`
- Bereitstellung: vom User in diesem Projekt hochgeladen
- Originalgröße: 1024×1024 Pixel, 6.216.164 Bytes
- Originalelemente: 32.402 `<path>`-Elemente
- SHA-256: `58d570e07c9873a81714bc0e0edb99ad58ff7c68a4820617fd047cbe88f3dfb0`
- Lizenzmetadaten oder externe Quellen-URL: im Upload nicht enthalten

Es werden keine nicht belegten Angaben zu CC0, Public Domain, SharpNet oder
einem externen Urheber gemacht. Das 6,2-MB-Original ist nicht Bestandteil
dieses Repos. Diese Notiz dokumentiert stattdessen den vorhandenen Upload-
Hash und die Ableitung der committeten, stark reduzierten Fassung.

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
  – 14.210 Bytes, PNG-Wrapper ohne `<path>`-Elemente
  – SHA-256: `f967048a405bd58768667152dcaa84ac5ae846e20e85bb4bfa0117a4a2b79612`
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
