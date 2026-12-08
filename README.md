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

Hunger, Glück und Leben starten bei 10, Disziplin bei 0 und Gewicht bei 1. Ein höherer Hungerwert steht für ein satteres Haustier. Die fünf Spielwerte bleiben zwischen 0 und 10. Das Gewicht wird separat geführt.

### Werteverlust und Verdauung

| Phase oder Vorgang | Hunger pro Wachstunde | Glück pro Wachstunde | Leben pro Wachstunde bei leerem Hunger | Disziplin |
| --- | ---: | ---: | ---: | --- |
| Ei | 0 | 0 | 0 | 0 |
| Baby | −2 | −0,5 | −0,5 | −1 je 10 Wachstunden bei vorhandener Disziplin |
| Kind und Teenager | −1,5 | −0,5 | −0,5 | wie beim Baby |
| Erwachsen und Opa | −1 | −0,5 | −0,5 | wie beim Baby |
| Schlaf | 0 | 0 | 0 | kein Verlust |

| Vorgang | Zeitpunkt |
| --- | --- |
| Kot absetzen | Zwei Wachstunden nach einer Mahlzeit oder einem Snack. Weitere Mahlzeiten während der Verdauung starten keinen zweiten Timer. |
| Nächster Kot | Nach dem Entfernen beginnt mit der nächsten Mahlzeit eine neue Verdauung. |
| Krankheit durch Kot | Nach zufällig 5–6 Stunden mit liegendem Kot, auch im Schlaf. Kot entfernen beugt vor. Nach Ausbruch hilft Medizin. |

Die Entwicklungszeit läuft im Schlaf weiter. Nach einem Neustart wird die verstrichene Zeit nachgerechnet. Im Editor der Detailkarte aktiviert **Debug-Protokoll anzeigen** eine ausklappbare Liste der letzten zehn Ereignisse. Laufende Wertverluste innerhalb derselben Uhrstunde werden zwischen Pflegeaktionen zusammengefasst.

| Aktion | Wirkung |
| --- | --- |
| Füttern | Hunger +2, Gewicht +0,1 kg |
| Snack geben | Hunger +1, Glück +2, Leben −1, Gewicht +0,25 kg |
| Spielen | Glück +2, Gewicht −5 % |
| Aufräumen | Entfernt den Haufen oder entsorgt die gepackte Mülltüte. |
| Medizin geben | Bei Krankheit Leben +2. Behandelt Krankheit durch Überlernen oder Kot. Bei 4 Lebenspunkten oder weniger ist das Haustier krank. Auch mit 0 Leben kann es sich mit Medizin erholen. |
| Lernen | Disziplin +1, Glück zufällig −1 oder −2. Möglich bei mindestens 3 Glück, unter 10 kg und unter 10 Disziplin. Die dritte Lektion innerhalb von 60 Minuten macht krank. |
| Licht an oder aus | Licht aus legt das Haustier schlafen. Mit Licht an wacht es frühestens nach zwei Stunden auf. |
| Neues Ei | Startet nach der Opa-Phase einen neuen Lebenszyklus. |

### Energie und Disziplin-Vorteile

Energie startet bei 10. Das wache Tier verbraucht 0,5 Energie pro Stunde sowie je 0,5 beim Spielen oder Lernen. Bei 0 schläft es automatisch. Nach zwei Stunden ist es wieder vollständig erholt. Bei eingeschaltetem Licht wacht es dann selbst auf, bei ausgeschaltetem Licht schläft es bis zum Einschalten weiter.

Bei gefülltem Hunger bleibt das Leben im Alltag stabil. Bei leerem Hunger verliert das wache Tier 0,5 Leben pro Stunde. Beim Ausbruch einer Krankheit durch Kot oder Überlernen verliert es einmalig 3 Leben. Krankwerden senkt die Energie auf höchstens 2.

| Disziplin | Vorteil |
| --- | --- |
| 5–7 | Pro neuem Haufen 25 % Chance, ihn nach einer Wachstunde selbst in eine Mülltüte zu packen. |
| 8–10 | 50 % Chance aufs Selbstaufräumen. Die Tüte ist hygienisch und wartet auf **Aufräumen**. |
| Ab 6 | Beim ersten Spiel des Tages (Home-Assistant-Zeitzone) zeigt das Tier einen Hüpfer und bekommt +3 Glück. |
| Ab 8 | Medizin gibt +3 Leben bis maximal 10. |

Im Editor der Detailkarte blendet **Namen neben den Pflege-Symbolen anzeigen** die Beschriftung ein oder aus. Die Symbolansicht bietet Tooltips.

## Entwicklung

Die Spielregeln lassen sich ohne Home Assistant testen.

```sh
python -m unittest discover -s tests -v
node --check custom_components/nice_tamagotchi/frontend/nice-tamagotchi-card.js
```
