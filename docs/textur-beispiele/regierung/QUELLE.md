# Quellen und Reproduktion: Regierungsviertel (Level 10)

## Eigene Grafiken

Alle elf produktiven Texturen sind originale, deterministische PIL-Zeichnungen
des KUEKeN-Projekts. Es wurden keine externen Bildpixel, Systemfonts oder
zusätzlichen Laufzeitabhängigkeiten verwendet. `tools/gen_regierung_texturen.py`
erzeugt jedes PNG und bettet es anschließend als base64 in einen eigenen
SVG-Wrapper ein. Die Wrapper enthalten keine `<path>`-Elemente und keine
externen Bild-URLs. Alle Bilder sind auf höchstens 16 Farben reduziert.

| Datei | Inhalt | PNG-SHA-256 | SVG-SHA-256 |
|---|---|---|---|
| `agitator_regierung_wall` | heller Sichtbeton mit Plattenfugen | `c4c42ac1117db592ad1bd4c68ccd7c56b0163b144705ff149b8217d40e58fcb2` | `5381c0202d96df0c33f0a1b2a25f88cc6bd3a5a2e8329ada36e631342a4518d1` |
| `agitator_regierung_window` | dunkles Glas mit horizontalen Bändern | `bb6306fc842439cddea21886a8fd45785a2757ca893f70676510457de95c2617` | `7499ee1c6801bc9d221ad4878d051460ac5726d239f63fe80e071c5302e3ad03` |
| `agitator_regierung_window_lit` | warm beleuchtete Glasvariante | `d4753f6b7ec45be329f43141dc109f6d0f7daa32038366b55094c97ce27be12d` | `3a29a9f13b291238dd17f3dc896f5627524dc8285b2a7c5927cc8aed494e9ddb` |
| `agitator_regierung_glass` | helles, transparentes Kanzleramtstürglas mit Reflexen | `7862e0358ffa78aa03777001379ce3600c23d1ad74e4a5e6fdc13ac97c97f358` | `ffa40e82edd131cebeecb703a5e9b421723ee15aa3a0e3e601f3a1f06eeed742` |
| `agitator_regierung_stone` | dunkler Betonsockel und Brunnenrand | `19eeac75dadcd1fc31b03b713a73b7c3e51b9f1a7ccfdc0002118e82d321c36a` | `2cb3098bd08e6b9a6574d380e1d98eecec383b62c671b9054268b0fcb92133f9` |
| `agitator_regierung_column` | Schalungsbeton mit vertikalen Brettern und Ankern | `82bd0f1c6984366fe2498d1d2ba606b447bfa675b22aa86cbad71fa7d0a1001e` | `7aca8f2486999bf4fe21b762e4a03d5a6e30d89539a9654256806b26e4d5c61e` |
| `agitator_regierung_roof` | dunkles Regierungsflachdach | `ce59a50e8f80d8d59f18597ab46df99981f2a18a3589b8e4abfd797fc1705350` | `1375fc1fecced239d30c90625864d4c54f181d5550ce058e8a6a0709daa92558` |
| `agitator_regierung_water` | blaues Brunnenwasser mit geometrischen Wellen | `336b49202da537cb1a8c16d438cf35b3b4b84a1f0b24c5a71933146795815d31` | `ae3d23f64c6822e8d08d21b8a2ddaa643e774a623671aaa5527920300a9401f1` |
| `agitator_regierung_flag_blue` | blaue Wandfahne ohne Emblem, 2×4-Atlas | `88f6161080d3077e5d111b093adf5d003b5d2ec83f1f99acab00dba42d436f5f` | `c30dfd6738a261becb34f4205febd378ff81f7ecf08958853895717bebbd2f2b` |
| `agitator_regierung_flag_black` | schwarze Wandfahne ohne Emblem, 2×4-Atlas | `a6c71370c254e834d76ff02b93221d7617d87741d7ed6ba3d9f223f1b64cf885` | `4152cb8de7ce1da13a013cb1899f34fa79539e5381f51f5c78e8e2662f6f7f20` |
| `agitator_regierung_warning` | 128×128-Warnschild, vier Textzeilen | `148f43959a3fe347b756a0914c8269d512bc67b46684db51f89bbc17e59d3063` | `63ed89b95db1d3b1c27b06bfaae73d5565f37bea1b7de72fce9e33cc632041d4` |

Die ersten acht Texturen sind 64×64 groß. Das Warnschild ist ein 128×128-Atlas
über `[sheet:2x2:x,y]` auf vier Nodes; beide Fahnen sind 128×256-Atlanten über
`[sheet:2x4:x,y]` auf je acht Nodes. Auf der +Z-Seite läuft die Textur-U-Achse
entgegen der Welt-X-Achse; Mapgen und Tests kehren die Spaltenzuordnung dafür
um. Der Warntext lautet exakt `RASEN BETRETEN, STRENGSTENS VERBOTEN`.
Die PIL-Standardfont wird nur für ASCII verwendet; es ist keine Umlaut- oder
Systemfontabhängigkeit nötig.

Die Bildprüfung bestätigte alle vier Warnzeilen, die alte und neue
Schildzusammensetzung, helle Glasreflexe über Beton sowie eine schematische
Südansicht mit halb hoher Doppeltür, vier Nodes langen Fahnen, schwarz links
und blau rechts. Ein Tür-Querschnitt bestätigte die offene Nische hinter dem
Glas und die damalige durchgehende Level-Wand-Hülle. Alle Fahnen und Schilder
waren aufrecht, ungespiegelt und unzerschnitten.

Reproduktion aus dem Repo-Root:

```bash
python3 tools/gen_regierung_texturen.py
python3 tools/gen_regierung.py
python3 tools/gen_minimap.py
```

Die Unittests reproduzieren alle 22 PNG-/SVG-Dateien byteidentisch und prüfen
Größen, Farbzahl, Wrapper, Glasalpha, Fahnenfarben und Warntext. `level10.txt`
hat SHA-256 `f3b8e0a501ab64f01bc403fecdb2a6688641dbbd51482373c0f2509cae49d09e`;
`agitator_mapgen_minimap_level10.png` hat SHA-256
`64be78fcb5e0e566f84573423c3aee406644eb9efb88f0988efd0dd1cffa4be0`.

## User-Entwurf

Der vom User hochgeladene einfache Levelentwurf ist die Maßgabe für die fünf
Gebäudemassen, acht Rasenflächen, den zentralen Brunnen und den südlichen
Spawn. Upload-SHA-256:
`0024f82e30781ffaf0c7e2e0e41c2eee41b6504b1f8b50a61f28f50a74795160`.
Die Datei wird nicht als Spieltextur übernommen. Brunnenzaun, Säulen,
Straßenbreite, Warnschilder und die südliche Start-Esplanade wurden für die
256×256-Umsetzung ergänzt.

## Nachträgliche User-Korrektur

Der native Screenshot mit SHA-256
`a40ba948f0866750f4fd698a936815a5077602f54c7f3365394afe4d23f349ff` zeigte die
vertauschten Warnschildhälften. Die Luanti-Quelldatei
`src/client/content_mapblock.cpp` bestätigt für die +Z-Seite eine U-Achse
entgegen der Welt-X-Achse; die Mapgen-Spalten wurden deshalb umgekehrt, nicht die Atlas-
Syntax oder Pixelkoordinaten geändert. Der User wählte anschließend ausdrücklich
den mittleren Längsrasen zum Entfernen aus. Sein Warnschildpaar entfällt mit
diesem Rasen; die vier übrigen Längsrasen behalten je ein korrigiertes Schild.
Acht große Bäume, die geschlossene Doppelglastür und die wandbündigen Fahnen
wurden als eigene deterministische Geometrie beziehungsweise Texturen ergänzt.
Von Süden aus gesehen ist die schwarze Fahne links und die blaue rechts.

## Fassadenkorrekturen

Der User wählte zunächst ausdrücklich nur die Außenhülle aus Level-Wand,
nicht eine massive Füllung der Gebäude. Die Glastür wurde auf y=1..7 mit
Sturz auf y=8 halbiert; direkt dahinter ist Luft. Beide Fahnenatlanten wurden
von 2×2 auf 2×4 mit acht Nodes pro Farbe verlängert und sitzen auf y=7..10.
Die dabei ebenfalls ergänzten zehn Wandlampen und die dunkle `perimeter`-Optik
des Kanzleramts wurden anschließend wieder zurückgenommen: Der Kubus und
später auf ausdrücklichen User-Wunsch auch alle H-Gebäude verwenden wieder
`government_wall`, `government_stone`, `government_window`,
`government_window_lit` und `government_roof` an ihren Außenhüllen. Nur die
eigentliche Levelbegrenzung bleibt aus `perimeter`. Alle
Innenräume bleiben hohl und versiegelt; Türkollision, offene Nische und lange
Fahnen bleiben unverändert. Die PNG-Dateien wurden bei keiner dieser
Materialumstellungen verändert.

Die 22 geschlossenen H-Haustüren verwenden ebenfalls keine neuen Bilder:
`government_door_lower` und `government_door_upper` nutzen die vorhandenen
`agitator_door_lower.png` und `agitator_door_upper.png` aus den eigenen
Altstadt-Vektorquellen. Neu sind nur die unzerstörbaren Node-Definitionen und
ihre straßenseitige Platzierung.

## Architektur- und Bildreferenzen

Diese Seiten dienten nur der gestalterischen Recherche. Ihre Bilder wurden
nicht heruntergeladen oder in produktive Texturen übernommen:

- [Bundesregierung: Geschichte und Architektur des Kanzleramts](https://www.bundesregierung.de/breg-de/bundesregierung/bundeskanzleramt/geschichte-bundeskanzleramt-975040):
  mittlerer Kubus 36 m, Seitenzeilen 18 m.
- [Schultes Frank Architekten: Bundeskanzleramt Berlin](https://www.schultesfrank.de/portfolio_page/bundeskanzleramt-berlin/):
  Proportionen und Konstruktion Stahlbeton/Sichtbeton; Fotos auf der Seite
  sind mit Urheberrechtshinweisen versehen und werden nicht übernommen.
- [Wikimedia Commons: Bundeskanzleramt 2015.jpg](https://commons.wikimedia.org/wiki/File:Bundeskanzleramt_2015.jpg):
  Autor Perituss, **CC0 1.0**. Die Dateiseite und Lizenz wurden geprüft. Das
  Panorama bleibt eine optionale freie Sichtreferenz; keine Bildpixel sind in
  den Generatoren enthalten.
- [Wikimedia Commons: Brunnen vor dem Kanzleramt 01.jpg](https://commons.wikimedia.org/wiki/File:Brunnen_vor_dem_Kanzleramt_01.jpg):
  Autorin Kritzolina, **CC BY-SA 4.0**. Die Dateiseite und Lizenz wurden
  geprüft. Das Foto wird nur als Referenz genannt und nicht abgeleitet;
  dadurch entstehen keine Share-Alike-Verpflichtungen für die eigenen
  Brunnen- und Wassertexturen.

Der User-Wunsch nach vier wuchtigen eckigen Betonsäulen und einem deutlich
überhöhten Kanzleramt hat Vorrang vor einer detailgenauen realen Kopie.

## Vorhandene Materialien

Gras verwendet weiterhin `agitator_grass.png` aus dem Public-Domain-/Unlicense-
Pack SharpNet Photo Realism. Straßen, Pflaster, Betonboden und der gemeinsame
Zaun verwenden die bereits in `docs/TEXTURE_SOURCES.md` dokumentierten
Bestandsmaterialien. `government_lawn` ist ein eigener funktionaler Node mit
der vorhandenen Grastextur; `government_water` verwendet dagegen die neue
eigene Wassertextur und nicht den mall-spezifischen Wasser-Node.
