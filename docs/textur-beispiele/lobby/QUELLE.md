# Quelle des Lobby-Banners (Issue #83)

## Upload

- Dateiname: `grafik.png`
- Bereitstellung: vom User in diesem Projekt hochgeladen
- Originalgröße: 618×139 Pixel, 36.417 Bytes, RGBA
- SHA-256: `da975cd4ef76458924f406a562c0f6cffe4904f0852b8a3a8e23f8293caf56c3`
- Lizenz: eigene Erstellung des Users (Projektlizenz CC BY-SA 4.0, siehe LICENSE.md)

## Ableitung

1. Seitenverhältnis erhalten („letterbox“): passend mit LANCZOS skalieren und zentriert auf 128×32 einpassen (Hintergrund schwarz; die Quelle ist voll deckend, Alpha überall 255).
2. `on`-Variante: GaussianBlur(2) als Glow, per `alpha_composite` unter das Original gelegt, dann Sharpness 1.6.
3. `off`-Variante: gleiche Geometrie, auf 12 % Helligkeit reduziert (fast aus, fuer deutliches Blinken).
4. Rahmen `agitator_banner_frame.png`: 16×16, dunkel mit heller Kante (eigene Zeichnung).
5. Mesh `lobby_banner.obj`: 4-seitiger Kasten 5.0×1.25×0.02 Nodes (4:1), Vorder-/Rückseite mit Banner-Textur, Kanten mit Rahmen (eigene Geometrie).
5. Als PNG in `mods/agitator_nodes/textures/` ablegen.

## Produktive Dateien und Reproduktion

- `mods/agitator_nodes/textures/agitator_lobby_banner_on.png`
- `mods/agitator_nodes/textures/agitator_lobby_banner_off.png`
- `mods/agitator_nodes/textures/agitator_banner_frame.png`

Vom Repo-Root reproduziert mit:

```bash
python3 tools/gen_lobby_banner.py
```

Reproduzierbarkeit, Bildgröße und Helligkeitsunterschied on/off sind in
`tools/test_generators.py` getestet.
