# K-Agitator (KUEKeN Agitator) – Ein Luanti-Spiel

[![ContentDB](https://content.luanti.org/packages/UrsZeidler/k_agitator/shields/title/)](https://content.luanti.org/packages/UrsZeidler/k_agitator/)
[![ContentDB](https://content.luanti.org/packages/UrsZeidler/k_agitator/shields/downloads/)](https://content.luanti.org/packages/UrsZeidler/k_agitator/)

**Kooperatives Mehrspieler-Spiel:** Untergrund-Agitatoren in einer überwachten
Stadt. Sprüht gemeinsam mit den Spraydosen die Symbole an Wände, ohne euch von
den Polizisten erwischen zu lassen. Spieler können einander helfen – absprechen,
Zeiten und Orte teilen, sich Deckung geben oder ablenken. Gewonnen (oder
verloren) wird **gemeinsam**: Es gibt keinen individuellen Score, nur den
gemeinsamen Level-Fortschritt. Wer geschnappt wird, wird selbst zum Passanten –
Mitspieler können ihn befreien, indem sie ein Symbol neben ihn sprühen.
Passanten laufen traurig durch die Straßen –
kommen sie an einem Symbol vorbei, werden sie aufgehellt und glücklich.
Sie spawnen und wandern nur auf Flächen mit Boden, die vom Level-Spawn aus
erreichbar sind.

![K-Agitator – Screenshot](screenshot.jpg)

### Eindrücke aus dem nativen Luanti-Test (Issue #149)

**Level-Menü mit Minimap und Start-Button:**
![Level-Menü](screenshots/level-menu.jpg)

**Level 1 – Industriebrache bei Tag:**
![Level 1](screenshots/level1-industriebrache.jpg)

**Level 3 – Marktviertel mit Propagandaplakat und Graffiti:**
![Level 3](screenshots/level3-marktviertel-graffiti.jpg)

**Level 3 – nächtliche Gasse mit Passant:**
![Level 3 bei Nacht](screenshots/level3-passant-nacht.jpg)

**Level 4 – Nachtlevel mit gesprühtem Symbol:**
![Level 4 bei Nacht](screenshots/level4-nacht-graffiti.jpg)

Das Spiel ist als eigenständiges Luanti-**Game** (5.17+) gebaut, angelehnt an
das Amenaza-Beispiel aus dem Luanti Game Jam 2026. Es nutzt die Mod
`agitator_tag` (Dose, Graffiti, Polizei), die als Kopie unter
`mods/agitator_tag/` mitgeliefert wird.

## Installation

1. **Über ContentDB (empfohlen):** Im Luanti-Hauptmenü auf den Reiter
   **ContentDB** gehen, nach **„K-Agitator"** suchen und installieren —
   Paketseite: <https://content.luanti.org/packages/UrsZeidler/k_agitator/>
2. Alternativ manuell: dieses Verzeichnis (Repo-Root, mit `game.conf`) als
   Ganzes ins `games/`-Verzeichnis der Luanti-Installation kopieren
   (z. B. `~/.minetest/games/k_agitator`).
3. Luanti neu starten, neues Spiel „K-Agitator" anlegen (Mapgen wird vom Spiel
   vorgegeben: `singlenode`, Schaden an, kein Kreativmodus).
4. Losspielen – die Spraydose bekommt jeder Spieler automatisch. Vor dem
   ersten Level starten alle Spieler auf der **Lobby** (eine Plattform
   abseits der Level); mit `/agitator start <n>` (Privileg `server`)
   beginnt das Level und alle werden auf die Karte teleportiert. Im
   Server-Betrieb öffnet sich das Level-Menü für privilegierte Spieler
   beim Beitreten auch automatisch (kein Kommando nötig).
5. **Koop:** das Spiel ist für mehrere Spieler gebaut – als Netzwerk-/Server-
   Spiel hosten und Freunde einladen. Alle kämpfen im selben Level um das
   gemeinsame Ziel; gegenseitiges Helfen (Zeiten und Orte absprechen,
   ablenken, Deckung geben) ist der Kern.

   **Hinweis für öffentliche Server:** `minetest.conf` setzt bewusst
   `movement_anticheat = false` – die Engine-Anticheat verträgt sich nicht
   mit dem Speed-0-Sprühen und der Gefangenenschaft und löste Endlos-
   Positions-Resets aus. Auf öffentlichen Servern heißt das: Flight-/Speed-
   Cheats sind serverseitig nicht unterbunden. Also nur auf
   vertrauenswürdigen Runden hosten.

## Steuern

- **Sprühdose benutzen** (Linksklick): erst schütteln (Hand wackelt,
  `shake_can.ogg`), dann sprühen (`spray_hiss.ogg`).
- **Ducken (Sneak, Shift):** hinter soliden Blöcken verstecken; die Polizei
  sieht geduckte Spieler nur noch mit reduzierter Sichtweite.
- **Sprint (E):** gedrückt halten, um schneller zu laufen und wegzukommen
  (Geschwindigkeit: `agitator_tag.sprint_speed`, Default 1.6×).
- **Übersichtskarte (oben rechts):** Grundriss des Levels aus derselben
  Textkarte wie das Level (von `tools/gen_minimap.py` erzeugt), die Karte
  folgt dem Spieler. Polizisten (rote Punkte) und andere Spieler (blaue
  Punkte) erscheinen nur im Wahrnehmungsradius, die eigene Position ist
  der weiße Punkt. Gesprühte Symbole erscheinen als magentafarbene Punkte
  im ganzen Kartenfenster — so sieht man, wo man schon war. Radius:
  `agitator_minimap_range` (Default 24 Nodes, begrenzt auf 8–64), Auflösung:
  `agitator_minimap_ppn` (Default 3 px/Node, begrenzt auf 1–8), Update-Intervall:
  `agitator_minimap_update` (Default 0.4 s). Achsen, die kleiner als das
  Kartenfenster sind, werden zentriert statt fehlerhaft geklemmt. Die
  eingebaute Luanti-Minimap ist ausgeblendet.
- **Laufen/Springen:** wie üblich; Wände blockieren die Sichtlinie.

### Wie die Polizei dich bemerkt

- **Sehen:** Polizisten sehen **15 Nodes** weit in einem **140°-Sichtkegel**
  vor sich. Solide Wände blockieren die Sichtlinie – hinter einer Ecke bist
  du sicher, egal wie nah du bist.
- **Geduckt (Sneak):** geduckte Spieler werden erst ab ca. **6 Nodes**
  Entfernung entdeckt (Sichtweite × 0,4).
- **Hören:** das Schütteln der Dose hören Polizisten im Umkreis von
  **12 Nodes** – sie drehen sich dann kurz zur Schallquelle. Das reine
  Sprüh-Zischen hören sie nicht.
- **Verdacht → Verfolgung:** hältst du **1,5 s** im Blickfeld, beginnt die
  Verfolgung (Tempo 3,5 – mit Sprint (1,6×) kannst du sie auslaufen). Die
  direkte Verfolgung bricht sie ab, wenn sie dich **mehr als 20 Nodes**
  entfernt hält. Nach **5 s** ohne Sichtkontakt ruft sie bei freiem
  Cooldown stattdessen zunächst Verstärkung und sucht weiter; gerufene
  Polizisten suchen ab dem Ruf etwa 15 s, bevor die Abbruchbedingungen
  erneut geprüft werden.
- **Verstärkung:** verliert dich ein Verfolger aus den Augen, ruft er
  „Ich rufe meine Kollegen!" – Patrouillen im Umkreis von **30 Nodes**
  brechen auf, bekommen aber je einen eigenen Suchpunkt, verteilt im
  Umkreis von **10 Nodes** um deine letzte bekannte Position, und
  suchen von dort aus weiter (der Rufer inklusive; Cooldown 15 s pro
  Polizist). Am Suchpunkt angekommen, schlendern die Polizisten eine
  Weile in kleinen Schleifen um die Stelle herum, bevor sie zur
  Patrouille zurückkehren.
- **Verhaftung:** bei Kontakt wirst du zum Start teleportiert (siehe
  Spielbeschreibung). Deine gesprühten Symbole bleiben bestehen – sie
  verschwinden nur, wenn ein Polizist sie sieht und den Maler ruft.
- Details und alle einstellbaren Werte: `docs/TECHNISCHES_SPEC.md`,
  Abschnitt 18 (Polizei-Verhalten: Wahrnehmung).

- **Hauptmenü-Musik:** Luanti spielt `menu/theme.ogg` ab, sobald das Spiel
  im Hauptmenü ausgewählt ist (Details siehe `menu/README.md`).

## Level

Die Level werden aus Textkarten gelesen: `mods/agitator_mapgen/levels/level<N>.txt`
beschreibt die Sicht von oben (1 Zeichen = 1 Node, Legende siehe Kopf von
`mods/agitator_mapgen/init.lua`). Spawn-Zeichen (`P`/`C`/`N`/`n`) übernehmen den
Boden aus ihren Nachbarzellen statt eines festen Defaults (Issue #170). Zeitlimit, Symbole, Cops, Passanten, die
Spielzahl, für die die Karte ausgelegt ist (`! spieler_min` / `! spieler_max`),
und die Tageszeit des Levels (`! tageszeit`, 0–1, 0.5 = Mittag; Level 4
spielt bei Nacht) sowie das Patrouillen-Tempo der Polizei
(`! polizei_tempo`, Nodes/s; Level 1 fährt mit 1,8, Level 4 mit 2,6 und
Level 6 mit 3,0 statt der globalen Config-Vorgabe) sowie der Material-Skin (`! skin`, z. B.
`industrie` – nur die Node-Auswahl ändert sich, die Karten-Zeichen behalten
ihre Funktion; Issue #104) stehen als `!-Zeilen` im Kopf der Datei. Der optionale
Eintrag `! seed` hält die prozedurale Zufallsfolge einer Karte auch bei einer
verschobenen Level-Nummer stabil. `! house_doors: closed` ersetzt offene
Haustür-Öffnungen durch solide, zweiteilige Türtexturen; ohne den Eintrag bleibt
der bisherige offene Tür-Modus aktiv. `! house_floors: 2` legt zwei Geschosse
zu je vier Nodes fest; ohne den Eintrag bleiben zwei bis vier zufällige
Geschosse. Neue Level werden in den Generatoren gepflegt und als Textkarte
plus Minimap erzeugt.
Die Level 1–6 sind je 128×128 Nodes groß, Level 7 bis 9 sind 192×192 Nodes
groß und Level 10 ist 256×256 Nodes groß;
alle sind von einer unüberwindbaren Perimeter-Mauer umgeben: Level 1 ist die
Industriebrache mit Fabrikhallen, rundem Schornstein und wenigen Gegnern zum
Üben; Level 2 das Stadtviertel, Level 3 das Marktviertel, Level 4 das
Nachtlevel, Level 5 der Stadtpark mit Café, Pavillon, Gartenhaus, Baumgruppen
und acht Sprühwänden sowie Level 6 die Altstadt mit verwinkelten Gassen, 16
zusammengezogenen H-Blöcken ohne Ein-Zellen-Lücken, 28 S-Fassaden, 14 Laternen
und 16 geschlossenen Haustüren. Ihre Häuser haben zwei Fachwerk-Geschosse und
vier Altstadt-Fensterarten. Level 7 ist die Plattenbau-Siedlung mit 25
rechteckigen H-Blöcken, engen Höfen, 13.539 Platzzellen, 32 S-Fassaden,
20 Laternen und 25 offenen, von Werbetafeln freigehaltenen Haustüren.
Level 8 ist das Stadion mit zwei durch einen begehbaren Tunnel getrennten
ovalen Treppenrändern: Der innere Rang steigt von 1 auf 6 Nodes, der äußere von
7 auf 12 Nodes. Der Tunnelweg umfasst 1.640 Zellen. Die Gehwege bieten fünf
Nodes lichte Höhe und eine Betondecke auf y=6; 200 überdeckte Zellen führen
unter dem äußeren Rang hindurch. 16 `l`-Laternen sitzen ohne Mast wandnah an
der inneren Rangwand unter der Decke. Rangkörper und SprühSockel verwenden die
reduzierte Plattenbau-Textur, Wege, Trittflächen und Sprühwände das vorhandene
Betonmaterial; Fenster, Türen und Werbetafeln entfallen. Der Spawn `(96,12)`
liegt außerhalb. Die 15 Cops verteilen sich außerhalb mit mehr als 50 Nodes
Spawn-Abstand und mehr als 20 Nodes zueinander. Sie patrouillieren über die
verbundenen Straßen- und Platzzellen.
Ein durchgehender 12 Nodes hoher Zaun mit 624 Zellen schirmt den Rasen mit
7.300 Zellen vollständig ab. Weitere 628 `Q`/`q`-Zellen sichern die gesamte
äußere Rangkante mit zwei Nodes Gitter auf y=13–14 gegen Abstürze. Die 50
Passanten-Marker verteilen sich mit 30 außen und 20 auf inneren
Radial-/Tunnelwegen, davon 12 als `n`-Marker im Tunnel. Neben 32 S-Zielen
gibt es 24 äußere `L`- und 16 Tunnel-`l`-Laternen.
Level 9 ist die Shopping Mall mit zwei breiten Längsgängen auf x=60..89 und
x=102..131. Ein zwölf Nodes breiter Wasserstreifen auf x=90..101 trennt sie;
drei fünf Nodes breite Querwege auf z=30..34, z=90..94 und z=150..154
verbinden beide Seiten über 180 Brückenstrukturzellen, davon 108 begehbar.
350 `E`-Wasserzaunzellen und 72 `G`-Brückengeländerzellen verwenden denselben
kollisionsaktiven Stadionzaun auf y=1..2; y=3..10 bleibt darüber frei. In den
Shopblöcken links und rechts liegen 20 nicht betretbare Geschäfte mit 822 großen
Schaufenstern, davon 548 beleuchtet, und 1.644 O-Produktzellen dahinter. Deren
6.576 Node-Positionen zeigen deterministisch sechs Produktsorten und vier
ladengenaue Werbeplakate unten auf y=2; L04 bleibt ohne Plakat. `level9.txt`
und die Minimap bleiben dafür unverändert. Beide Glasscheiben sind klar und
ohne Rahmen, Kreuz oder Reflexionen, aber voll kollisionsaktiv; normales Glas leuchtet mit 3,
beleuchtetes Glas mit 10. 30 Bench-Zellen lockern die breiten
Längsgänge auf. Shopwände reichen bis y=10, die durchgehende Decke liegt auf
y=11. Die Lampen stehen nicht in der Kartendatei: `build_level()` setzt auf
jeder begehbaren Zelle mit geradem `x` und `z` automatisch ein Panel auf y=10.
Das 2er-Raster erzeugt 3.393 Lampen, davon 2.971 statische und 422 flackernde;
jede begehbare Zelle ist höchstens zwei Nodes von einer Lampe entfernt. Helle
Panels nutzen mit 14 das Luanti-Maximum; `mall_light_dim` und das Wasser
emittieren mit 6. Die Übersichtskarte zeigt bewusst keine Deckenlampen oder
Leuchtreklamen. Über den 20 Shops sitzen 21 prozedural platzierte Schilder:
17 leuchten statisch mit 7, zwei Pulse wechseln zwischen 9 und 6, zwei
Textwechsel bleiben bei 7. Das zusätzliche gelbe R11 mit `Schuster - Schustar`
sitzt über R06 auf y=7..8; R06 bleibt auf y=5..6 erhalten. 25 Atlanten
versorgen über `[sheet]` 582 registrierte Node-Varianten; 492 Basis-Nodes
werden platziert. Die UV-Zuordnung folgt auf `xp` mit z und auf `xn` entgegen
z; sechs Namen verwenden echte Umlaute, deren Punkte der Generator selbst
zeichnet. `level9.txt` bleibt dafür unverändert. 32 S-Ziele liegen an den Shopfronten. Der Spawn `(75,1)` steht am
oberen Ende des linken Längsgangs; 13.248 Wegezellen sind zusammenhängend
erreichbar.

Der gemeinsame Stadion- und Mall-Zaun ist über `not_sprayable` sowohl beim
Sprühstart als auch bei der Direktplatzierung gesperrt. Ein Sprühstart auf
`mall_glass` oder `mall_glass_lit` löst dagegen einen stillen Ladenalarm aus:
Nur die nächste freie Patrouille im Zustand `PATROL` läuft zur Gangzelle vor
dem Fenster und sucht dort; ein Telefon- oder Alarmsound wird nicht abgespielt.
Cops in Verdacht, Verfolgung, Positionssuche oder Rückkehr werden nicht
umgeleitet. Ein weiterer Alarm wählt daher gegebenenfalls einen anderen freien
Cop; Ziel und HUD eines Verdachtsfalls bleiben unverändert.

Level 10 ist das Regierungsviertel mit eigenem Skin `regierung`. Der Norden
wird vom Kanzleramt mit 24 Nodes hohem Mittelkubus, zwei zwölf Nodes hohen
Flügeln und vier 4×4 Nodes großen, 16 Nodes hohen Betonsäulen geprägt; vier
weitere Gebäude bleiben geschlossen. Der Kanzleramtskubus und die übrigen
H-Gebäude verwenden helle `government_*`-Materialien mit Sockel, Fenstern und
eigenem Dach; ihre Außenhüllen bleiben durchgehend und kollisionsaktiv. Nur
die eigentliche Levelbegrenzung verwendet `perimeter` (Level-Mauer). Alle
Innenräume bleiben hohl und durch geschlossene Hüllen und Türen unbetretbar.
An jeder Straßenseite der sechs H-Gebäude sitzt ein geschlossenes,
unzerstörbares Türpaar, insgesamt 22. Die Südseite bei z=46 enthält eine
doppelte Glasfront auf y=1..7 mit Steinsturz auf y=8. Das Glas bleibt kollisionsaktiv und
unzerstörbar, direkt dahinter ist Luft statt Wand. Von Süden aus gesehen
hängen links eine schwarze und rechts eine blaue vier Nodes lange 2×4-Fahne
auf y=7..10 an der Wand. Die zehn zuvor verstreuten Wandlampen sind entfernt.
Der Brunnen bei `(128,88)` besitzt 613
Wasserzellen, 184 Steinrandzellen und einen geschlossenen Zaunring aus 212
Zellen auf y=1..2. Der mittlere Längsrasen ist entfernt; kreuzende Wege
unterbrechen die sieben verbleibenden Rasenrechtecke in elf Bereiche mit
6.231 `G`-Zellen. Acht `T`-Marker bauen auf ebenfalls geschütztem Rasen je
einen 13 Nodes hohen Großbaum mit zehn Nodes Stamm und sieben Nodes breiter
Krone auf y=7..13.
Beim Betreten oder gültigen Sprühstart auf geschütztem Rasen alarmiert
`agitator.grass_alarm_at()` stumm nur die nächste freie Patrouille. Beide
Auslöser teilen denselben Acht-Sekunden-Cooldown pro Spieler; ein erneuter
Alarm ist erst danach und bei erneutem Betreten oder Sprühstart möglich.
Gewöhnliches Gras und gefangene Spieler lösen keinen Alarm aus. Vier je zwei Nodes breite und hohe Warnschilder stehen bei z=233 vor den
verbleibenden Längsrasen und tragen „RASEN BETRETEN, STRENGSTENS VERBOTEN“;
die +Z-Kachelfolge läuft entgegen der Welt-X-Achse, die Schilder leuchten
mit 4 und sind unbesprühbar. Der Spawn `(128,244)` liegt südlich davor.
30 Cops patrouillieren mit Tempo 3,4 über das verbundene Straßen- und
Platznetz, 40 Passanten bleiben auf Nicht-Rasen-Wegen. 24 S-Ziele haben
paarweise mehr als 25 Nodes Abstand; der Post-Build-BFS erreicht 52.633
Spielerzellen und lässt die geschlossenen H- und Kanzleramtsinnenräume
unerreichbar. Level 10 verwendet 720 Sekunden,
zwölf Symbole, fünf bis zwölf Spieler und die 768×768-Minimap. Nach Level 9
folgt Level 10 automatisch; nur Level 10 endet mit dem finalen Sieg. #92
„Showdown“ bleibt separat.

Sie lassen sich mit `python3 tools/gen_industriebrache.py` (Level 1),
`python3 tools/gen_level_maps.py` (Level 2 und 4),
`python3 tools/gen_level3.py` (Level 3), `python3 tools/gen_stadtpark.py`
(Level 5), `python3 tools/gen_altstadt.py` (Level 6),
`python3 tools/gen_plattenbau.py` (Level 7), `python3 tools/gen_stadion.py`
(Level 8), `python3 tools/gen_mall.py` (Level 9) sowie
`python3 tools/gen_regierung.py` (Level 10) neu erzeugen;
`python3 tools/gen_altstadt_texturen.py` erzeugt Fachwerk-, Fenster- und
Türtexturen der Altstadt, `python3 tools/gen_plattenbau_texturen.py` die
reduzierte Plattenbaufassade, `python3 tools/gen_stadion_texturen.py` die
transparente Stadion-Zauntextur, `python3 tools/gen_mall_texturen.py` die
elf Mall-Materialtexturen, `python3 tools/gen_mall_auslagen.py` fünf
Produktauslagen und fünf Werbeplakate samt Lua-Daten und
`python3 tools/gen_mall_schilder.py` die 25 Schilder-Atlanten samt
Lua-Platzierungsdaten und `python3 tools/gen_regierung_texturen.py` die elf
Regierungstexturen einschließlich Glas, Fahnen und Warnschild; anschließend
schreibt `python3 tools/gen_minimap.py` alle zehn Minimaps.
Änderungen gehören in die Generatoren.

| Level | Zeitlimit | Symbole | Cops | Passanten | Spieler (Min–Max) |
|-------|-----------|---------|------|-----------|-------------------|
| 1 (Industriebrache) | 8:00 | 3 | 3  | 6         | 1–4               |
| 2 (Stadtviertel) | 5:00  | 4       | 5    | 15        | 1–4               |
| 3 (Marktviertel) | 6:00 | 5  | 6    | 20        | 2–6               |
| 4 (Nachtlevel) | 7:00    | 6       | 10   | 28        | 3–8               |
| 5 (Stadtpark) | 7:00    | 8       | 7    | 18        | 2–6               |
| 6 (Altstadt) | 7:00    | 7       | 8    | 25        | 3–8               |
| 7 (Plattenbau-Siedlung) | 9:00 | 9       | 12   | 35        | 4–10              |
| 8 (Stadion) | 10:00 | 10 | 15 | 50 | 5–12 |
| 9 (Shopping Mall) | 8:00 | 8 | 10 | 60 | 4–10 |
| 10 (Regierungsviertel) | 12:00 | 12 | 30 | 40 | 5–12 |

Beim Levelstart wird angezeigt, für wie viele Spieler die Karte ausgelegt ist;
weicht die anwesende Spielerzahl ab (zu wenige oder zu viele), gibt es zusätzlich
eine Warnung – gespielt werden kann trotzdem.

Ziel: gemeinsam die geforderte Anzahl Symbole sprühen, bevor die Zeit abläuft –
der Zähler ist ein Team-Fortschritt, jeder gesprühte Symbolpunkt zählt für
alle. In **Level 1–4 und 6** zählt ein Symbol nur, wenn kein anderes gezähltes
Symbol in 20 Nodes Umkreis liegt; **Level 5** verwendet 24 Nodes, **Level 7**
15 Nodes, **Level 8 bis 10** je 25 Nodes (`! abstand` in der jeweiligen
Karten-Datei). Der Abstand muss echt größer als der Eintrag sein – genau 24
Nodes zählen im Stadtpark, genau 20 in Level 1–4 und 6, genau 15 in der
Plattenbau-Siedlung und genau 25 im Stadion, in der Mall und im Regierungsviertel
nicht; 26 Nodes zählen dort.
Symbole müssen über die Karte verteilt werden. Zu nah gesprühte Symbole
bleiben sichtbar (Passanten, Maler, Befreiung), zählen aber nicht.
Bei einem normalen Levelsieg und bei einer Niederlage werden Polizei, Passanten
und Maler entfernt, Gefangene freigelassen, Alarme zurückgesetzt und alle Spieler
auf die Lobby teleportiert. Nach einem normalen Sieg startet das nächste Level
automatisch nach 4 s. Alle zehn Level geschafft → gemeinsamer Sieg; dann
bleiben die Spieler in der Stadt und können risikofrei weiter sprühen.
Erwischt → Rückteleport zum Spawnpunkt, Absitzenzeit als
Passant – die gesprühten Symbole bleiben erhalten, die anderen können
weiterkämpfen (Symbole verschwinden nur, wenn ein Polizist sie sieht und
den Maler ruft).

**Gefangen = Passant:** Ein geschnappter Spieler verliert die Steuerung und
wird als Passanten-NPC (in Passanten-Optik, mit gefangen-Balken im HUD) durch
die Straßen geführt. Befreit wird er, sobald er **an einem gesprühten Symbol
vorbeikommt** (Radius 3 Blöcke, `agitator_tag.captured_symbol_radius`) –
Mitspieler sprühen also gezielt ein Symbol in seine Nähe, um ihn sofort
freizupumpen. Sonst endet die Absitzzeit von selbst
(`agitator_tag.captured_time`, Default 3 Minuten).

**Polizist geschlagen = selbst Cop:** Wer eine Patrouille **oder einen
Spieler-Polizisten** schlägt (Issue #84), wird nicht festgenommen,
sondern selbst zum Polizisten (Cop-Optik, „Dienst"-Countdown, Dauer
Absitzzeit + 60 s). Eine Cop-KI führt den Charakter dann:
Sie patrouilliert, wird bei Sichtkontakt verdächtig (GELB), verfolgt (ROT)
und verhaftet bei Kontakt; entkommt das Opfer, ruft sie Verstärkung. Eigene
Bewegung ist in der Zeit gesperrt (die KI dreht auch den Blick, Springen
bleibt möglich) – vorbei ist der Dienst nur nach Zeitablauf oder Level-Reset.

## Chatcommands

**Server-Betrieb:** Das Level-Menü öffnet sich für Spieler mit Privileg
`server` beim Beitreten automatisch (solange kein Level läuft) – das
Kommando ist dann nicht nötig. Bei der ersten Anmeldung erscheint es
direkt nach der Charakter-Wahl. Beide Dialoge (Charakter-Wahl und
Level-Menü) schließen nach der Auswahl von selbst.

- `/agitator` oder `/agitator menu` – **Level-Menü** öffnen (Privileg `server`):
  Level per Dropdown auswählen, dazu Meta-Infos (Zeitlimit, Symbole, Cops,
  Passanten, Spielerzahl) und die Minimap-Karte des Levels; Startknopf unten
  links startet das gewählte Level
- `/agitator start <n>` – Level direkt starten
- `/agitator restart` – aktuelles Level neu bauen
- `/agitator status` – Symbole und Restzeit anzeigen
- `/agitator lightdebug [Spielername]` – Licht- und Positions-Diagnose: ohne
  Name die eigene Position, mit Name exakte Server-Position + Boden-Node
  des Ziels (aktuelles Licht, künstlicher Anteil per Nacht-Simulation,
  Tageszeit)

## Sprachen

Das Spiel ist zweisprachig: Englisch und Deutsch. Die Quelltexte im Code
sind Englisch (ContentDB-Konvention); die Sprache folgt der in Luanti
eingestellten Sprache (`Einstellungen → Allgemeine Einstellungen →
Sprache`): auf Deutsch greifen die Übersetzungen aus den
`locale/*.de.tr`-Dateien der Mods (`agitator_core`, `agitator_nodes`,
`agitator_tag`). Mit `/agitator status` lässt sich die vom Client
gemeldete Sprache prüfen (`Client-Sprache: ...`). Details: Abschnitt 19
im `docs/TECHNISCHES_SPEC.md`.

## Dokumentation im Repo

Jeder Baustein hat ein eigenes README:

- [docs/README.md](docs/README.md) – Übersicht der Dokumentation
  ([TECHNISCHES_SPEC](docs/TECHNISCHES_SPEC.md),
  [WISSEN](docs/WISSEN.md), [TEXTURE_SOURCES](docs/TEXTURE_SOURCES.md),
  [CODEREVIEW](docs/CODEREVIEW.md))
- [mods/README.md](mods/README.md) – die fünf Mods im Überblick
  (Lade-Reihenfolge, Dependencies)
  - [mods/agitator_nodes/README.md](mods/agitator_nodes/README.md) – Stadt-Bausteine
  - [mods/agitator_mapgen/README.md](mods/agitator_mapgen/README.md) – Level-Generator, Kartenformat
  - [mods/agitator_tag/README.md](mods/agitator_tag/README.md) – Kern-Gameplay: Dose, Graffiti, Polizei, Settings
  - [mods/agitator_npcs/README.md](mods/agitator_npcs/README.md) – Passanten
  - [mods/agitator_core/README.md](mods/agitator_core/README.md) – Level-Zustandsmaschine, Menü, HUD
- [tools/README.md](tools/README.md) – Generatoren und Tests
- [menu/README.md](menu/README.md) – Hauptmenü-Assets (Musik, Hintergrund)

`screenshot.jpg` im Root ist die Vorschau-Kachel in der Spieleliste des
Luanti-Hauptmenüs (und oben der Screenshot im Spiel) — die Engine liest
dafür `screenshot.png`/`.jpg`/`.jpeg` gleichermaßen; die JPG-Variante
gewann die Wahl wegen der kleineren Dateigröße.

## Aufbau

```
game.conf                     – Spielname, Mindestversion
minetest.conf                 – singlenode, enable_damage, kein Kreativmodus
menu/icon.png                 – Menü-Icon
mods/agitator_nodes/          – Stadt-Nodes (asphalt, facade, perimeter, ...)
mods/agitator_mapgen/         – Level-Bau (VoxelManip), LEVELS-Tabelle, Seeds
mods/agitator_npcs/           – Passanten (person.b3d, sad -> happy nahe Graffiti)
mods/agitator_core/           – Level-Zustandsmaschine, Timer, HUD, Commands
mods/agitator_tag/            – Kopie des Mods (Dose, Graffiti, Polizei)
tools/upgrade_city_textures.py – erzeugt die Stadt-Node-Texturen (64px)
tools/gen_textures.py         – erzeugt Passanten-/Spieler-/Maler-Skins (256px)
tools/render_police_hires.py  – rendert Polizei-Skin und -Sprite (256px)
tools/gen_billboards.py       – erzeugt die Propaganda-Werbetafeln (256px)
```

## Hinweis zur Mod-Kopie

Die eigenstaendige Mod-Kopie im Repo-Wurzel (`agitator_tag/`, fuer
Mineclonia-Tests) ist mit dem ContentDB-Umzug entfernt worden – sie lebt im
Git-Verlauf weiter. `mods/agitator_tag/` im Spiel ist jetzt die einzige
gepflegte Fassung; Aenderungen nur noch dort – siehe
`docs/TECHNISCHES_SPEC.md`.

## Lizenz

Code: **MIT**, Medien (Texturen, Skins, Sounds, Musik): **CC BY-SA 4.0**,
die SharpNet-uebernommenen Node-Texturen: **Unlicense**, die von Openclipart
abgeleiteten Texturen (u. a. Plattenbaufassade): **CC0-1.0**.
Details und Volltexte: `LICENSE.md` im Repo-Root; alle Lizenz-IDs auch in
`.cdb.json`.

**KI-Offenlegung:** Signifikanter Anteil von Code/Doku wurde mit **Vibe
(Vibe Code Agent, Mistral AI)** erstellt (ContentDB `ai_disclosure:
GENERATED`). Menschliches Team: ein technischer Leiter und zwei CEOs
(7 und 9 Jahre). Generierter Code ist nach unserer Auffassung Code der
Gemeinschaft — er fußt auf dem Trainingsmaterial der Menschen (Details in
`LICENSE.md`).

## Grafiken & Credits

Genutzte externe Grafikquellen (Pflichtangabe):

- **[SharpNet Photo-Realism-Texturenpack](https://github.com/Sharpik/Minetest-SharpNet-Photo-Realism-Texturespack)**
  (64px) von Sharpik – Lizenz: **Public Domain (Unlicense)**. Daraus stammen
  (teils direkt kopiert, teils als getönte/abgeleitete Varianten) die
  Stadt-Node-Texturen in `mods/agitator_nodes/textures/`: Asphalt,
  Kopfsteinpflaster, Bürgersteig, Gras, Baumstamm, Laub sowie die
  Ziegel-Wand-Paletten, Fassaden, Dach, Fenster, Laternen und Straßenmarkierung.
  Details und Regeneration: `docs/TEXTURE_SOURCES.md`,
  `tools/upgrade_city_textures.py`.

- **[Openclipart](https://openclipart.org/)** – Lizenz: **CC0-1.0**. Daraus
  abgeleitet: Beton (`agitator_concrete.png`, „Concrete texture" von rejon),
  Schotter/Kies (`agitator_gravel.png`, „Stones" von Firkin), Plattenbaufassade,
  Hallentor, Sheddach, alte Mauer (jeweils Firkin). Pro Datei mit Quelle,
  Autor und Lizenz gemappt in `docs/TEXTURE_SOURCES.md`.

- **[Suno](https://suno.com/@derkueken)** – Musik (`menu/theme*.ogg`,
  `mods/agitator_core/sounds/win_theme*.ogg`) und der Ruf-Sound
  `ich_ruf_den_maler.ogg`, erstellt mit Suno (Premier Plan von
  UrsZeidler, kommerzielle Nutzung gedeckt). Lizenz der übrigen Medien:
  CC BY-SA 4.0.

Alles andere ist selbst generiert und benötigt keine Fremdquellen: die
Propaganda-Werbetafeln (Texturen aus `tools/gen_billboards.py`: drei
staatliche Poster plus Holz-Rahmen; platziert werden sie zufällig vom
Mapgen an Hauswänden) und die Charakter-Skins (Passanten, Spieler, Maler,
Polizei, jeweils 256×256) kommen aus `tools/gen_textures.py` und
`tools/render_police_hires.py` (Polizei-SVGs liegen in
`mods/agitator_tag/textures/`). Altstadt-Fachwerk, vier Fensterarten und die
Haustüren kommen aus `tools/gen_altstadt_texturen.py`, die reduzierte
Plattenbaufassade aus `tools/gen_plattenbau_texturen.py`, Minimap-Texturen aus
`tools/gen_minimap.py`, Graffiti-Decal/HUD/Spray-Dose im Repo. Die 3D-Modelle
(`mods/agitator_tag/models/police.b3d`/`.obj`, `mods/agitator_npcs/models/person.b3d`,
`mods/agitator_core/models/agitator_player.b3d`, `mods/agitator_nodes/models/lobby_banner.obj`) sind eigene Erstellung und
unterliegen wie der Code der MIT-Lizenz.
