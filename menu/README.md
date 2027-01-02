# Hauptmenü-Assets

Dieser Ordner gehört zum Spiel (neben `game.conf`) und wird von Luanti
direkt gelesen — kein Mod-Code nötig. Luanti 5.5+ (dieses Spiel verlangt
5.17), Doku: https://api.luanti.org/games/

## Musik

- `theme.ogg` — wird im Hauptmenü abgespielt, sobald dieses Spiel
  ausgewählt ist. **Ogg Vorbis** (Luanti spielt kein MP3/WAV).
- Optional: `theme.1.ogg`, `theme.2.ogg`, … — es wird zufällig eine der
  Dateien gewählt.

## Bilder

Alle Bilder heißen `$identifier.png` (auch `.jpg`/`.jpeg` möglich), optional
mehrere Varianten als `$identifier.1.png`, `$identifier.2.png`, …
(zufällige Auswahl):

| Datei            | Wirkung                                          |
| ---------------- | ------------------------------------------------ |
| `background.png` | Hintergrund des Hauptmenüs, wenn das Spiel aktiv ist |
| `overlay.png`    | wird über den Hintergrund gelegt                 |
| `header.png`     | oberer Streifen                                  |
| `footer.png`     | unterer Streifen                                 |
| `icon.png`       | Spielsymbol (bereits vorhanden)                  |

Außerdem: `screenshot.jpg` im Spiel-Hauptordner (eine Ebene höher) ist die
Vorschau-Kachel in der Spieleliste des Hauptmenüs — Luanti liest dort
`screenshot.png`/`.jpg`/`.jpeg` gleichermaßen, für die Engine entscheidet
nur der Dateiname, nicht die Endung.

## Aktueller Stand

- `theme.ogg` — vorhanden (Intro-Musik).
- `icon.png`, `header.png` — vorhanden.
- Hintergründe — vorhanden, als **JPG**: `background.jpg` bis
  `background.4.jpg`. Das sind fünf Screenshots aus dem nativen
  Luanti-Test (Issue #149, Quelle: `screenshots/` im Repo-Root).
  Die Engine sucht pro Endung lückenlos nummerierte
  Varianten und wählt zufällig; reine JPG-Varianten sind ausreichend,
  ein PNG wird nicht gebraucht.
- `screenshot.jpg` — vorhanden (Vorschau-Kachel, siehe oben).
