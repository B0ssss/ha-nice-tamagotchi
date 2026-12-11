# Nice Tamagotchi

Ein virtuelles Haustier für Home Assistant. Auf der Übersicht siehst du die animierte Figur in einer Karte mit sechs Spalten und einer Zeile. Ein Klick öffnet die Pflegeansicht mit größerer Figur, Werten und Buttons.

## Installation und Updates

1. Öffne in Home Assistant ab Version 2026.11 **Einstellungen → Marketplace → Über Link hinzufügen** (*Add from link*). Füge `https://github.com/B0ssss/ha-nice-tamagotchi` ein und verbinde bei Bedarf deinen GitHub-Account.
2. Installiere **Nice Tamagotchi**. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und wähle **Nice Tamagotchi**. Gib dem Haustier einen Namen.
3. Das Ei erscheint als `sensor.nice_tamagotchi`. Die Pflegeaktionen findest du am selben Gerät als Button-Entitäten. Wenn die Entitäts-ID bereits vergeben ist oder du sie geändert hast, nutze die ID aus **Einstellungen → Geräte & Dienste → Entitäten**.

Der Marketplace zeigt neu verfügbare Versionen unter **Einstellungen → Updates**. Starte Home Assistant nach einem Update der Integration neu, um die neue Version zu laden.

## Dashboard einrichten

1. Bei über die Oberfläche verwalteten Ressourcen trägt die Integration ihr JavaScript-Modul automatisch ein. Bei Updates setzt sie die neue Version in der Ressourcen-URL. Lade ein bereits geöffnetes Dashboard nach dem Neustart einmal neu. Verwaltet dein Dashboard Ressourcen per YAML, pflege dort den Eintrag selbst (für diese Version `/nice_tamagotchi/nice-tamagotchi-card.js?v=0.15.0`, Typ `module`).
2. Füge eine Karte **Nice Tamagotchi** hinzu. Wähle im visuellen Editor **Kompakt**, als Klickaktion **Link oder Bubble-Popup öffnen** und als Ziel `#tamagotchi`. Auch ein Dashboard-Pfad oder **Keine Aktion** sind möglich.
3. Füge in derselben Ansicht eine **Bubble Card** vom Typ **Pop-up** hinzu und setze ihren Hash auf `#tamagotchi`. Füge darin eine **Nice Tamagotchi**-Karte hinzu und wähle im Editor **Detail**. Das [Dashboard-Beispiel](examples/dashboard.yaml) zeigt beide Karten für Bubble Card mit integrierter Kartenliste.

Wenn du Entitäten umbenennst, kannst du die Sensor-ID über `entity` in beiden Karten ändern. Geänderte Button-IDs setzt du in der Detailkarte unter `buttons`, zum Beispiel `buttons: {feed: button.tama_fuettern}`. Für das Zimmerlicht gibt es ab 0.12 den Schalter `switch.nice_tamagotchi_light`. Nutze in Automationen `switch.turn_on` oder `switch.turn_off`. Eine geänderte Schalter-ID hinterlegst du in der Karte unter `light_switch`. Der bisherige Lichtbutton entfällt. Die Button-Schlüssel lauten `feed`, `snack`, `play`, `clean`, `medicine`, `learn`, `rope`, `jump` und `new_egg`.

Im Editor der Detailkarte blendet **Nur Symbole** die Aktionsnamen aus. Die Pflegebuttons verteilen sich über die volle Kartenbreite. Ihre Tooltips zeigen die Aktionsnamen. Der Fußball steht für Spielen.

## Bedienung im Zimmer

Tippe auf Paul, wenn er Medizin braucht, auf den Napf zum Füttern oder auf ein Häufchen zum Aufräumen. Der Monitor startet dieselbe Computerrunde wie **Spielen**.

### Spielwerte im Zimmer

| Spielwert | Woran du ihn erkennst |
| --- | --- |
| Energie | Unter 3 Energie werden die Augen beim wachen Tier kleiner. Im Schlaf bleiben sie geschlossen. |
| Disziplin | Jeder begonnene Punkt stellt ein Buch ins Regal. Bei 0 bleibt es leer, über 9 stehen alle zehn Bücher darin. |
| Glücklich | Das gerahmte Kleeblatt an der Wand füllt sich über zehn grüne Abschnitte. |
| Leben | Das Herz unten links füllt sich von unten nach oben. Bei 0 bleibt der Umriss stehen. |
| Hunger | Mit jedem Punkt steigt der Futterhaufen im Napf rechts vor dem Teppich. Bei 0 ist der Napf leer. |

Im visuellen Editor jeder Karte kannst du den Rahmen ausblenden und für den Hintergrund Theme-Farbe, Transparenz oder eine eigene Farbe wählen.

### Signale im Widget

- Ein **Fieberthermometer im Mund** zeigt Krankheit an.
- **Geschlossene Augen und drei zum Mund ausgerichtete Z** zeigen Schlaf an. Bei automatischem Schlaf durch leere Energie erscheint daneben ein Wecker. Sein Zeiger zählt die zweistündige Erholung rückwärts herunter. Nach einer Stunde zeigt er nach unten.
- Das wache Tier grüßt zwischen 05:00 und 10:00 Uhr mit **„Moin“**, bis du zum ersten Mal in diesem Zeitfenster eine Pflegeaktion ausführst. Von 21:00 Uhr bis Mitternacht sagt es **„gn8“**. Es gilt die in Home Assistant eingestellte Zeitzone.
- Ein **Buch an der Vorderkante des Teppichs** in der Detailkarte bedeutet, dass bereits zwei Lektionen in den letzten 60 Minuten liegen. Eine weitere Lektion macht das Tier krank. Sobald die ältere Lektion 60 Minuten zurückliegt, verschwindet das Buch.

### Wetter, Licht und Weihnachten

Unter **Einstellungen → Geräte & Dienste → Nice Tamagotchi → Konfigurieren** kannst du einen Temperaturfühler, einen Helligkeitssensor in Lux und eine Ein/Aus-Entität für Regen auswählen. Alle drei Felder sind optional und gelten für Kompakt, Minimal und Detail.

Unter 12 °C bekommt das Tier einen Schal. Ab 26 °C oder 20.000 Lux öffnet es einen Sonnenschirm. Regen hat Vorrang. In der Kompaktansicht trägt das Tier einen blauen Regenschirm. Im Zimmer laufen stattdessen Tropfen an der Scheibe herunter, und Wolken verdecken Sonne oder Mond. In klaren Nächten funkeln Sterne im Fenster. In der Kompakt- und Minimalansicht trägt das wache Tier nachts eine Laterne. Beim Einschlafen legt es sie ab. In der Detailkarte scheint das Licht durch das Fenster des Pixelzimmers. Mit steigenden Luxwerten wird der Himmel heller (bis 2.000 Lux). Die Katzenlampe auf dem Regal leuchtet bei weniger als 50 Lux, sofern das Spiellicht eingeschaltet ist. Ab 50 Lux oder bei ausgeschaltetem Spiellicht erlischt sie. Tag und Nacht richten sich nach `sun.sun`. Ist diese Entität nicht verfügbar, gilt von 07:00 bis vor 20:00 Uhr Ortszeit als Tag. Ohne gültigen Luxwert richtet sich auch die Fensterhelligkeit danach. Die Regel schaltet ausschließlich die Lampe im Widget. Die Temperatur kann in °C, °F oder Kelvin gemeldet werden.

Mit dem Schalter **Feste feiern** im Editor der Detailkarte erscheint vom **1. bis einschließlich 26. Dezember** ein Tannenbaum mit warmweiß funkelnden Lichtern. Die Option ist anfangs ausgeschaltet. Neben dem Namen steht die Lebensphase. Ein Gewichtssymbol kennzeichnet die Kilogrammangabe. Bei Dunkelheit und ausgeschaltetem Spiellicht liegt das Zimmer im Halbdunkel.

### Bewegung im Zimmer

In ruhigen Wachphasen kann die sichtbare Detailkarte etwa alle 30 Sekunden eine Animation abspielen. Beim Gehen und Staubsaugen startet das Tier auf dem Teppich, bewegt sich links etwas nach vorne und kehrt auf seinen Platz zurück. Bei einem Ausflug verlässt es das Zimmer links und kommt nach 6 bis 8 Sekunden zurück. Diese Animationen verändern keine Werte und sperren keine Aktionen.

## Spielregeln

### Lebensphasen

Die Dauer wird beim Eintritt in jede Phase aus dem Zeitbereich gezogen und gespeichert.

| Phase | Dauer |
| --- | --- |
| Ei | 30 bis 90 Minuten |
| Baby | 5 bis 7 Stunden |
| Kind | 4 bis 6 Tage |
| Teenager | 4 bis 6 Tage |
| Erwachsen | 13 bis 17 Tage |
| Opa | 4 bis 6 Tage |

Hunger, Glücklich, Leben und Energie starten bei 10, die Disziplin bei 0 und das Gewicht bei 1 kg. Ein höherer Hungerwert steht für ein satteres Haustier. Die fünf Spielwerte bleiben zwischen 0 und 10. Das Gewicht wird separat geführt.

Die Entwicklungszeit läuft auch im Schlaf weiter. Nach einem Neustart wird die verstrichene Zeit nachgerechnet.

### Aktionen

| Aktion | Wirkung |
| --- | --- |
| Füttern | Hunger +2, Gewicht +0,1 kg. Nur bei Hunger unter 8,0. |
| Snack geben | Hunger +1, Glücklich +2, Gewicht +0,3 kg. Leben bleibt gleich. Nur bei Hunger unter 9. |
| Spielen | Glücklich +2 (+3 beim Tagestrick), Energie −0,5, Gewicht −5 %. Die Energie sinkt laufend. Glücksgewinn und Gewichtsverlust werden beim Spielende einmalig nach der tatsächlichen Spielzeit gebucht. Erfordert positive Energie, Glücklich unter 9 und ein gesundes, waches Tier. |
| Aufräumen | Entfernt Häufchen oder Papiertüte, auch während das Tier schläft. Es schläft dabei weiter. Nach der Opa-Phase entfernt ein Klick den Grabstein und startet mit einem neuen Ei. |
| Medizin geben | Bei Krankheit Leben +2, ab Disziplin 8 Leben +3 (maximal 10). Behandelt Krankheit durch Überlernen oder Kot. Bei 4 Lebenspunkten oder weniger ist das Haustier krank. Auch mit 0 Leben kann es sich mit Medizin erholen. |
| Lernen | Disziplin +1, Energie −0,5, Glücklich zufällig −1 oder −2. Möglich bei mindestens 1 Energie, mindestens 3 Glücklich, unter 10 kg und unter 10 Disziplin. Die dritte Lektion innerhalb von 60 Minuten macht krank. |
| Licht an oder aus | Licht aus legt das Haustier schlafen. Mit Licht an wacht es frühestens nach zwei Stunden auf. Nach erholsamem Schlaf kann es beim Aufwachen 1 Leben zurückgewinnen. |

Beim Lernen liest Paul fünf Sekunden lang. Währenddessen sind Pflege- und Spielaktionen einschließlich des Lichtschalters auch über Home Assistant gesperrt. Nach der zweiten Lektion erscheint das Warnbuch erst am Ende der Animation auf dem Teppich.

### Werteverlust und Verdauung

| Phase oder Vorgang | Hunger pro Wachstunde | Glücklich pro Wachstunde | Leben pro Wachstunde bei leerem Hunger | Disziplin |
| --- | ---: | ---: | ---: | --- |
| Ei | 0 | 0 | 0 | 0 |
| Baby | −2 | −0,3 | −0,5 | gestaffelt nach aktuellem Wert |
| Kind und Teenager | −1,5 | −0,3 | −0,5 | wie beim Baby |
| Erwachsen und Opa | −1 | −0,3 | −0,5 | wie beim Baby |
| Schlaf | 0 | 0 | 0 | kein Verlust |

Pro Wachstunde sinkt Disziplin unter 3 um 0,025, ab 3 um 0,05, ab 6 um 0,1 und ab 8 um 0,15 Punkte. Herumliegender Kot kostet zusätzlich 0,2 Glücklich pro Wachstunde.

| Vorgang | Zeitpunkt |
| --- | --- |
| Kot absetzen | Zwei Wachstunden nach einer Mahlzeit oder einem Snack. Weitere Mahlzeiten während der Verdauung starten keinen zweiten Timer. |
| Nächster Kot | Nach dem Entfernen beginnt mit der nächsten Mahlzeit eine neue Verdauung. |
| Krankheit durch Kot | Nach zufällig 5–6 Stunden mit liegendem Kot, auch im Schlaf. Kot entfernen beugt vor. Nach Ausbruch hilft Medizin. |

### Erholsamer Schlaf

Geht das Tier mit mindestens **5 von 10 Hungerpunkten** schlafen und schläft **6 Stunden ohne Unterbrechung**, erhält es beim Aufwachen **+1 Leben**. Dafür muss es beim Aufwachen gesund sein. Der Bonus erhöht das Leben auf höchstens 10. Zwischen zwei erhaltenen Boni müssen mindestens 24 Stunden liegen. Für eine lange Nacht kannst du das Licht ausschalten und es morgens wieder einschalten.

### Gewicht

Das Tier schlüpft mit **1 kg**. Jede Mahlzeit erhöht sein Gewicht um **0,1 kg**, jeder Snack um **0,3 kg**. In einer vollen Computerrunde verliert es **5 % seines Gewichts bei Spielbeginn**. Ab **10 kg** ist Lernen gesperrt. Sobald das Gewicht wieder unter 10 kg liegt, kann es bei ausreichend Energie und Glücklich sowie Disziplin unter 10 wieder lernen.

Im Widget wächst die Körperbreite mit dem Gewicht. Bei **1 kg** ist das Tier am dünnsten, bei **10 kg** am dicksten. Außerhalb dieses Bereichs bleibt die Figur an der jeweiligen Darstellungsgrenze. Das tatsächliche Gewicht siehst du in der Detailkarte.

### Energie und Disziplin-Vorteile

Energie startet bei 10. Das wache Tier verbraucht 0,5 Energie pro Stunde sowie zusätzlich 0,5 pro voller Computerrunde oder Lernaktion. Bei 0 schläft es automatisch. Nach zwei Stunden ist es wieder vollständig erholt. Bei eingeschaltetem Licht wacht es dann selbst auf, bei ausgeschaltetem Licht schläft es bis zum Einschalten weiter.

Bei gefülltem Hunger bleibt das Leben im Alltag stabil. Bei leerem Hunger verliert das wache Tier 0,5 Leben pro Stunde. Beim Ausbruch einer Krankheit durch Kot oder Überlernen verliert es einmalig 3 Leben. Krankwerden senkt die Energie auf höchstens 2.

| Disziplin | Vorteil |
| --- | --- |
| 5 bis unter 8 | Pro neuem Haufen 25 % Chance, ihn nach einer Wachstunde selbst in eine Papiertüte zu packen. |
| 8–10 | 50 % Chance aufs Selbstaufräumen. Die Tüte ist hygienisch und wartet auf **Aufräumen**. |
| Ab 6 | Beim ersten Spiel des Tages (Home-Assistant-Zeitzone) zeigt das Tier einen Hüpfer und bekommt +3 Glücklich. |
| Ab 8 | Medizin gibt +3 Leben bis maximal 10. |

## Computerspielen und Seilspringen

### Computer

Rechts im Zimmer steht ein Computer. Im Regal darüber zeigt jedes Buch einen Disziplinpunkt. Beim Spielen sitzt das Tier 30 Minuten am Rechner. Spielen und Lernen sind währenddessen gesperrt. Füttern, Snacks und Aufräumen sind nach den üblichen Regeln möglich. Häufchen landen auf dem Teppich. Bei Krankheit oder Schlaf endet die Runde vorzeitig. Ein Neustart erhält die verbleibende Spielzeit.

Bei der Einrichtung und danach alle sieben Tage lädt Home Assistant die Gold-Auswahl des neuesten veröffentlichten Monats der Steam Top Monthly Releases samt offiziellen Spielgrafiken. Jede Runde zeigt einen zufälligen Titel auf dem Monitor. Bei einem Steam-Ausfall bleibt die letzte gespeicherte Auswahl verfügbar. Vor dem ersten erfolgreichen Abruf kann das Tier bereits ohne Spielgrafik spielen. Zwischen den Runden ist der Monitor aus.

### Springseil

Das aufgerollte Seil rechts vom Fenster startet das Seilspringen. Tippe auf den Sprungbereich, wenn das Seil vollständig geöffnet und grün ist. Jeder Treffer zählt einen Punkt und beschleunigt das Seil. Ein zu früher oder verpasster Sprung beendet die Runde. Zehn Treffer bringen zusammen +0,2 Glücklich (höchstens +1 pro Runde), −0,2 Energie und −0,05 kg. Der normale Hunger läuft weiter. Der Rekord bleibt über neue Eier hinweg erhalten und steht im Bilderrahmen sowie als Sensor **Seilsprungrekord** zur Verfügung.

## Letzte Ereignisse

Im Editor der Detailkarte öffnet **Debug-Protokoll anzeigen** die Liste der letzten zehn Ereignisse. Jede Zeile zeigt die Uhrzeit. Hinter einer Wertänderung steht der damalige Gesamtwert in Klammern.

- **Zeit** fasst zur vollen Stunde die zeitbedingten Änderungen der vergangenen Stunde zusammen. Pflegeaktionen erscheinen sofort mit ihren eigenen Änderungen.
- **Computer** meldet den Start und die Abrechnung am Ende der Runde.
- **Seilspringen** meldet nur das Ende mit der Trefferzahl und den gesamten sprungbedingten Änderungen an Glücklich, Energie und Gewicht.

## Spielwerte anpassen

Die vollständigen Standardwerte stehen in [game_rules.yaml](custom_components/nice_tamagotchi/game_rules.yaml). Für eigene Einstellungen lege im Home-Assistant-Konfigurationsordner neben der `configuration.yaml` die Datei `nice_tamagotchi.yaml` an. Du kannst einzelne Felder überschreiben. Eine angegebene Liste ersetzt die jeweilige Standardliste vollständig. Beispiel:

```yaml
hunger_per_awake_hour:
  baby: 1.5
learn:
  duration_seconds: 8
play:
  duration_minutes: 20
rope:
  initial_interval_seconds: 2.5
  tolerance_seconds: 0.4
```

Lade nach Änderungen den Integrationseintrag neu oder starte Home Assistant neu. Die Integration liest die Datei beim Laden ein. Unbekannte Schlüssel oder ungültige Werte führen zu einem Einrichtungsfehler. Startwerte gelten für neue Eier. Beim Laden vorhandener Spielstände begrenzt das konfigurierte Maximum die fünf Spielwerte. Die Zahlen in den Spielbeschreibungen entsprechen den Standardwerten.

## Entwicklung

Die Spielregeltests benötigen Python und PyYAML.

```sh
python -m unittest discover -s tests -v
node --check custom_components/nice_tamagotchi/frontend/nice-tamagotchi-card.js
```
