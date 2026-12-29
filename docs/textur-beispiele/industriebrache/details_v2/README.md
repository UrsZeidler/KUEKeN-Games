# Fabrikfassade aus prozeduralen Details

Diese editierbare 64x64-Fabrikfassade aus Issue #103 ist eine eigene
Entwicklung ohne externe Bildquelle. Sie verwendet 229 Formen (Rechtecke, Kreise und Ellipsen) in elf
Fill-Farben für Farbvariation, Flecken, Kantenabnutzung,
ausgebrochene Ecken und unruhigere Mörtelfugen.

## Finale Dateien

- `beispiel_fabrikfassade_klinker.svg` — editierbare Quelle; sie ist
  byteidentisch mit `mods/agitator_nodes/textures/agitator_factory_wall.svg`.
- `beispiel_fabrikfassade_klinker.png` — gerenderte 64x64-Textur; ihre Pixel
  sind identisch mit der produktiven `agitator_factory_wall.png`.

## Prüfung

Die SVG wurde mit dem produktiven Renderer aus `tools/gen_industrie_texturen.py`
gerendert. XML, Elementzahlen und Randpixel sind in `tools/test_generators.py`
gepinnt. Frühe Vergleichsvarianten für Schotter, Sheddach und Hallentor sowie
alle Kontakt- und Kachelvorschaubilder sind entfernt; die finalen abgeleiteten
Texturen und ihre Quellen liegen in den benachbarten Ordnern `beton_v2`,
`schotter_v2`, `hallentor_v2`, `sheddach_v2` und `alte_mauer`.
