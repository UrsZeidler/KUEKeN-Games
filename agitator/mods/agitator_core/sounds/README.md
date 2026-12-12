# Sounds (agitator_core)

Hier liegen die Sounds des Spiels (Ogg Vorbis, `.ogg` – Luanti spielt kein MP3).

- `intro_music.ogg` – Intro-Musik: wird beim Join eines Spielers abgespielt
  (sofern vorhanden) und gestoppt, sobald ein Level startet. Lautstärke und
  Ein/Aus über die Settings `agitator_intro_music_gain` (Default 0.8) und
  `agitator_intro_music` (Default true).

Die Datei `intro_music.ogg` einfach in diesen Ordner legen (neben dieser
README) und committen – der Code erkennt sie automatisch, ob sie da ist
oder nicht.
