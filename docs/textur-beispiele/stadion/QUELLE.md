# Stadionzaun – Quelle und Reproduktion

## Herkunft

`agitator_fence.png` ist eine originale, für das KUEKeN-Projekt erstellte
geometrische Metallgittertextur. Es gibt keine externe Bildquelle, keine
übernommene Bildpixel und keine externen Lizenzmetadaten. Beton und Schotter
kommen dagegen aus den bereits dokumentierten Industrie-Texturen.

## Datei-Hashes

- `mods/agitator_nodes/textures/agitator_fence.png`: 64×64 RGBA, 204 Bytes,
  SHA-256 `bb6170c8b44ad7feacad643fac00041f74d9e9f081c16b640b936251514dea54`.
- `mods/agitator_nodes/textures/agitator_fence.svg`: 646 Bytes, SHA-256
  `462dbf4902a57da174a2e77e68b93c6a46b60ef18c75d13b43e69d44a0325a7b`.

## Transformationskette

1. Transparente 64×64-RGBA-Fläche mit `PIL.ImageDraw` erzeugen.
2. Drei vertikale Streben bei x=4/28/52 und drei horizontale Streben bei
   y=8/34/58 zeichnen; Dunkelgrau `(82,90,99)` und Highlight
   `(154,164,173)`, übrige Pixel transparent.
3. PNG deterministisch mit `gen_textures.write_png` schreiben.
4. Das PNG base64 in den committeten SVG-Wrapper einbetten.
5. `python3 tools/gen_stadion_texturen.py` dekodiert den Wrapper über
   `gen_industrie_texturen.generate` und schreibt das PNG mit `write_png`
   byte-identisch neu.

Die Tests pinnen Reproduktion, 64×64-Größe, transparente und deckende Pixel,
die eigene Quellenangabe und das Fehlen von `<path>`-Elementen. Die Textur
wurde bildlich geprüft. Der Node verwendet `glasslike`, voller Kollision und
`climbable = false`; der Mapgen baut die `Z`-Zellen zwölf Nodes hoch.
