# Agitator — Lizenzen

Das Spiel „K-Agitator" (KUEKeN Agitator, Repo-Root) besteht aus Code und Medien mit getrennten
Lizenzen (Pflicht bei ContentDB: Code und Kunst trennen, CC nur für Medien).

## Code: MIT License

Gilt für alle Lua-/Python-/Shell-Skripte und Konfigurationsdateien
(`init.lua`, `*.py`, `game.conf`, `mod.conf`, `minetest.conf`, `*.tr`-Struktur).

```
MIT License

Copyright (c) 2026 UrsZeidler

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Medien: CC BY-SA 4.0

Gilt für alle Bilder, Texturen (soweit nicht unten genannt), Skins, Sounds,
Musik und Sprachaufnahmen (`.png`, `.ogg`, `screenshot.png`, `menu/*`):

Creative Commons Attribution-ShareAlike 4.0 International
(https://creativecommons.org/licenses/by-sa/4.0/).

Urheber: UrsZeidler (eigene Aufnahmen und generierte Grafiken, siehe
`docs/TEXTURE_SOURCES.md` und `README.md`).

## Ausnahme: SharpNet-Texturen (Unlicense)

Die aus dem Texturenpack **SharpNet Photo-Realism** von Sharpik übernommenen
bzw. davon abgeleiteten Node-Texturen in
`mods/agitator_nodes/textures/` stehen unter der
**Unlicense** (Public-Domain-Äquivalent, https://unlicense.org/):
freie Kopie, Veränderung und Weiterverwendung ohne Bedingungen.
Vollständige Herkunftsliste: `docs/TEXTURE_SOURCES.md`.

## Ausnahme: Openclipart-Texturen (CC0-1.0)

Die von Openclipart-Quellen abgeleiteten Texturen (Beton
`agitator_concrete.png` aus „Concrete texture" von rejon, Schotter/Kies
`agitator_gravel.png` aus „Stones" von Firkin, die Plattenbaufassade
`agitator_plattenbau.png` aus „Ribbed concrete 2" von Firkin sowie Hallentor,
Sheddach und alte Mauer) stehen unter **CC0-1.0**
(https://creativecommons.org/publicdomain/zero/1.0/). Quellen und Ableitungen:
`docs/TEXTURE_SOURCES.md`.

## Modelle

Die 3D-Modelle (`police.b3d`/`.obj`, `person.b3d`, `agitator_player.b3d`,
`lobby_banner.obj`) sind eigene Erstellung von UrsZeidler und stehen wie der
Code unter **MIT**.

## Musik-Credit (Suno)

Die Menü-Musik (`menu/theme.ogg`, `theme.1.ogg`, `theme.2.ogg`), die
Sieg-Musik (`mods/agitator_core/sounds/win_theme.ogg`, `win_theme_1.ogg`,
`win_theme_2.ogg`) und der Ruf-Sound `ich_ruf_den_maler.ogg` wurden mit **Suno** erstellt
(Account: https://suno.com/@derkueken, Premier Plan — kommerzielle Nutzung
gedeckt). Alle übrigen Medien stehen unter CC BY-SA 4.0 (siehe oben).

## KI-Offenlegung (ContentDB ai_disclosure: GENERATED)

Signifikanter Anteil von Code und Dokumentation wurde mit dem KI-Werkzeug
**Vibe (Vibe Code Agent, Mistral AI)** erstellt bzw. generiert.

**Menschliches Team:** Wir sind wie eine echte KI-Butze — ein technischer
Leiter (UrsZeidler) und zwei CEOs im Alter von 7 und 9 Jahren. Review und
Verantwortung liegen beim menschlichen Team.

**Auffassung zu generiertem Code:** Generierter Code ist nach unserer
Auffassung immer Code der Gemeinschaft. Er fußt auf dem Trainingsmaterial der
Menschen — wir Menschen haben die Gewichtungen der Vektoren der Welt
abgerungen. Der KI-generierte Anteil steht daher der Gemeinschaft zu.
