# Nice Tamagotchi

Ein virtuelles Haustier für Home Assistant. Auf der Übersicht siehst du die animierte Figur in einer Karte mit sechs Spalten und einer Zeile. Ein Klick öffnet die Pflegeansicht mit größerer Figur, Werten und Buttons.

## Installation

1. Öffne in Home Assistant ab Version 2026.11 **Einstellungen → Marketplace → Über Link hinzufügen** (*Add from link*). Füge `https://github.com/B0ssss/ha-nice-tamagotchi` ein und verbinde bei Bedarf deinen GitHub-Account.
2. Installiere **Nice Tamagotchi**. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und wähle **Nice Tamagotchi**. Gib dem Haustier einen Namen.
3. Das Ei erscheint als `sensor.nice_tamagotchi`. Die Pflegeaktionen findest du am selben Gerät als Button-Entitäten. Wenn die Entitäts-ID bereits vergeben ist oder du sie geändert hast, nutze die ID aus **Einstellungen → Geräte & Dienste → Entitäten**.

Der Marketplace zeigt neu verfügbare Versionen unter **Einstellungen → Updates**. Starte Home Assistant nach einem Update der Integration neu, um die neue Version zu laden.

## Dashboard

1. Aktiviere bei Bedarf den erweiterten Modus in deinem Home-Assistant-Profil. Öffne **Einstellungen → Dashboards → ⋮ → Ressourcen** und füge `/nice_tamagotchi/nice-tamagotchi-card.js` als **JavaScript-Modul** hinzu. Lade die Dashboard-Seite danach neu.
2. Füge eine Karte **Nice Tamagotchi** hinzu. Wähle im visuellen Editor **Kompakt**, als Klickaktion **Link oder Bubble-Popup öffnen** und als Ziel `#tamagotchi`. Auch ein Dashboard-Pfad oder **Keine Aktion** sind möglich.
3. Füge in derselben Ansicht eine **Bubble Card** vom Typ **Pop-up** hinzu und setze ihren Hash auf `#tamagotchi`. Füge darin eine **Nice Tamagotchi**-Karte hinzu und wähle im Editor **Detail**. Das [Dashboard-Beispiel](examples/dashboard.yaml) zeigt beide Karten für Bubble Card mit integrierter Kartenliste.

Wenn du Entitäten umbenennst, kannst du die Sensor-ID über `entity` in beiden Karten ändern. Geänderte Button-IDs setzt du in der Detailkarte unter `buttons`, zum Beispiel `buttons: {feed: button.tama_fuettern}`. Die Aktionsschlüssel lauten `feed`, `snack`, `play`, `clean`, `medicine`, `learn`, `light` und `new_egg`.

## Umgebung der Widgets

Unter **Einstellungen → Geräte & Dienste → Nice Tamagotchi → Konfigurieren** kannst du einen Temperaturfühler, einen Helligkeitssensor in Lux und eine Ein/Aus-Entität für Regen auswählen. Alle drei Felder sind optional und gelten für Kompakt, Minimal und Detail.

Unter 12 °C bekommt das Tier einen Schal. Ab 26 °C oder 20.000 Lux öffnet es einen Sonnenschirm. Regen hat Vorrang und öffnet einen blauen Regenschirm. Unter 50 Lux wird die Figur dunkler und trägt eine Laterne. Die Temperatur kann in °C, °F oder Kelvin gemeldet werden.

Im visuellen Editor jeder Karte kannst du den Rahmen ausblenden und für den Hintergrund Theme-Farbe, Transparenz oder eine eigene Farbe wählen.

## Spielregeln

Die Dauer wird beim Eintritt in jede Phase aus dem Zeitbereich gezogen und gespeichert.

| Phase | Dauer |
| --- | --- |
| Ei | 30 bis 90 Minuten |
| Baby | 5 bis 7 Stunden |
| Kind | 4 bis 6 Tage |
| Teenager | 4 bis 6 Tage |
| Erwachsen | 13 bis 17 Tage |
| Opa | 4 bis 6 Tage |

Hunger, Glück und Leben starten bei 10, Disziplin bei 0 und Gewicht bei 1. Ein höherer Hungerwert steht für ein satteres Haustier. Die vier Spielwerte bleiben zwischen 0 und 10. Das Gewicht wird separat geführt.

Im Wachzustand sinken Hunger und Leben um je 1 Punkt pro Stunde, Glück um 0,5. Die Werte werden anteilig berechnet und etwa jede Minute aktualisiert. Das Ei verliert keine Punkte. Schlaf pausiert Werteverlust und Verdauung. Die Entwicklungszeit läuft im Schlaf weiter. Nach einem Neustart wird die verstrichene Zeit nachgerechnet.

| Aktion | Wirkung |
| --- | --- |
| Füttern | Hunger +2, Gewicht +1 |
| Snack geben | Hunger +1, Glück +2, Leben −1, Gewicht +1 |
| Spielen | Glück +2, Gewicht −5 % |
| AA wegmachen | Entfernt das AA. Es entsteht nach zwei wachen Stunden Verdauungszeit nach dem Füttern oder einem Snack. |
| Medizin geben | Bei Krankheit Leben +2 und Disziplin +1. Bei 4 Lebenspunkten oder weniger ist das Haustier krank. Auch mit 0 Leben kann es sich mit Medizin erholen. |
| Lernen | Disziplin +1 |
| Licht an oder aus | Licht aus legt das Haustier schlafen. Licht an weckt es. |
| Neues Ei | Startet nach der Opa-Phase einen neuen Lebenszyklus. |

## Entwicklung

Die Spielregeln lassen sich ohne Home Assistant testen.

```sh
python -m unittest discover -s tests -v
node --check custom_components/nice_tamagotchi/frontend/nice-tamagotchi-card.js
```
