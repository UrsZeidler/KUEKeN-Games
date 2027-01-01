KLeinere änderungen, bitte jeden Punkt in einem einzelenen commit.
Bitte den commithash an den Punkt hängen damit man weiß das er erledigt ist. So können wir mir der Liste immer weiter arbeiten.

## Release v0.1.0 (BETA) — ContentDB-Release-Kandidat

* Paket ContentDB-fertig: Lizenzen in .cdb.json synchronisiert (MIT, CC-BY-SA-4.0, CC0-1.0, The Unlicense), englische Basissprache inkl. long_description, ai_disclosure=GENERATED, content_warnings=[], dev_state=BETA. (8fff940; .gitattributes mit export-ignore fuer Dev-Dateien; Archiv geprueft: 357 Dateien, keine Dev-Dateien)


* Wird der Polizist geschlagen, wird man sofort festgenommen. Der sound wird abgspielt, die Zeit als NPC ist eine minute läger. (ca10f86)
* Der Rote alert wird nicht aktualisiert wenn man geschnappt wurde. (3a6d612)
* Der sichtkegel der Polizisten muss überprüft werden, er sollte ungefäht 140° betragen. (70e006e)
* Wenn der Polizist dich erwisch hat sollen Symbole im Umkreis von 30 Nodes nicht verschwinden, nur wenn der Polizist den Maler ruft. Weil er das Symbol gesehen hat. (1d28cae)
* der Maler soll nicht einfach verschwinden wenn seine Arbeit fertig ist, sondern wieder weggehen, wie er gekommen ist (ccc21dc)
* Wenn der Spieler den Maler schlägt, ruft dieser die Polizei, die kommt aus allen Ecken zum Maler. (4095d23)
* Überprüfe noch einmal den Weg Algoritmus des Polizisten, dann und wann bleibt er hängen. (591042e)
* Commit (3a6d612) War nicht so gut, das Hud wird jetzt garnicht aktualisiert. Wenn man geschnappt worde sollt in blau stenen 'NPC - Sicher' das macht die aktualisierung einfacher. (7e1300e)
* Die Polizisten bleiben öfter hängen, die Passanten weniger, schau mal ob du da was von übernehmen kannst. (db9f02a)

* RNG-Fix (Issue #47): rng_for rechnet den LCG jetzt exakt (hi/lo-Split statt Double-Rundung ueber 2^53). sichtbar: Hausfarben/-hoehen, Fenster, Werbetafeln und Baeume sehen nach dem naechsten Levelbau anders aus; Level-.txt-Layouts bleiben gleich. (8b1563b)
* Cop-Modus (Issue #16): Der Spieler-Cop steht nicht mehr still am Schlagort, sondern wird von einer Cop-KI gefuehrt - patrouilliert, entdeckt Spieler im Sichtkegel (GELB-Alarm), verfolgt sie (ROT-Alarm) und verhaftet bei Kontakt; entkommt das Opfer, gibt er auf und ruft Verstaerkung. Der besitzende Spieler hat keine eigene Bewegung; die KI fuehrt den Charakter inkl. Blick, Springen bleibt moeglich. (1901df6)
