<div align="center">

<img src="../kodi/plugin.video.tv.pdc/icon.png" alt="PDC.tv für Kodi" width="120" height="120" />

# PDC.tv für Kodi

**Tritt vom Sofa aus ans Oche.**  
Das inoffizielle PDC.tv-Video-Add-on für Kodi 19 (Matrix) und neuer.

[![Kodi](https://img.shields.io/badge/Kodi-19%2B%20(Matrix%20%7C%20Nexus%20%7C%20Omega)-17B2E7?style=flat-square&logo=kodi&logoColor=white)](https://kodi.tv/)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Lizenz](https://img.shields.io/badge/License-GPL--3.0--only-blue?style=flat-square)](../LICENSE)
[![GitHub-Release](https://img.shields.io/github/v/release/IDzOR/plugin.video.tv.pdc?style=flat-square&color=f0b90b)](../../../releases)

[English](../README.md) · [Čeština](README.cs.md) · [Slovenčina](README.sk.md) · **Deutsch** · [Nederlands](README.nl.md)

[Website](https://www.idzor.eu/pdctv/) • [Installation](#schnellinstallation) • [Funktionen](#was-das-add-on-bietet) • [Katalog](#zugriffsstufen-im-überblick) • [Unterstützung](#projekt-unterstützen) • [Hinweis](#datenschutz-hinweis-und-lizenz)

</div>

---

![PDC.tv für Kodi Banner](../kodi/plugin.video.tv.pdc/fanart.jpg)

**PDC.tv für Kodi** ist für eingefleischte Dartsfans gemacht, die native Wiedergabe ohne Browser-Ballast wollen. Das Add-on bringt gestochen scharfe Live-Action, riesige Archive und flüssige Wiedergabe direkt auf den größten Bildschirm im Haus. Es ist schlank in Python geschrieben, spricht direkt mit der PDC.tv-API und unterstützt adaptives HLS vollständig (optional mit `InputStream Adaptive`). So wird dein Mediacenter zum Platz in der ersten Reihe im Ally Pally.

> **Kompatibilität:** Entwickelt nach der Standardspezifikation von Kodi 19 und neuer. Nicht jedes Gerät und nicht jede angepasste Kodi-Variante wurde getestet.

## Was das Add-on bietet

* **Live-Action und kompletter Sendeplan:** Verpasse keinen Walk-on und kein Sudden-Death-Leg. Durchsuche Livestreams und kommende Events mit klaren Zugriffskennzeichen.
* **Archiv mit über 8.600 Videos:** Tauche in die Dartsgeschichte ein. Tausende Matches, Highlights, Interviews und Neun-Darter nach Kategorie, Spieler, Jahr oder per Suche.
* **Intelligenter Zugriffsfilter:** Standardmäßig siehst du nur, was dein Konto abspielen kann (**Nach meinem Konto**), oder du filterst nach **Alle**, **Free**, **Freemium** oder **Premium**. Kennzeichen lassen sich als farbige Tags, kompakte Markierung anzeigen oder ganz ausblenden.
* **Volle Kontrolle über den Stream:** Lege eine feste Auflösung fest oder überlasse es dem Auto-Modus. Streamdetails siehst du direkt im Kodi-Fenster **Info** *(im Auto-Modus wird das höchste Profil des HLS-Manifests angezeigt, nicht die aktuell gemessene Bitrate)*.

## Zugriffsstufen im Überblick

| Kennzeichen | Benötigtes&nbsp;Konto | Videos&nbsp;im&nbsp;Archiv | Was du bekommst |
| :--- | :--- | ---: | :--- |
| `[FREE]`&nbsp;*(grün)* | Kein&nbsp;Konto | 197 | Ausgewählte kostenlose Clips und Livestreams |
| `[FREEMIUM]`&nbsp;*(blau)* | Kostenloses&nbsp;Konto | 6.730 | Match-Highlights, Spielerinterviews und legendäre Neun-Darter |
| `[PREMIUM]`&nbsp;*(gold)* | Kostenpflichtiges&nbsp;Abo | 1.755 | Komplette Liveübertragungen und vollständige Match-Aufzeichnungen *(abhängig von den regionalen Übertragungsrechten)* |

<sub>*Katalogstand: 11. Dezember 2026. Die Zahlen gelten je Kennzeichen und sind nicht kumulativ (der Katalog meldete insgesamt 8.683 Einträge). Verfügbarkeit und Anzahl können sich bei PDC.tv ändern.*</sub>

## Schnellinstallation

**PDC.tv ist im [XBMC-Kodi-CZ/SK-Repository](https://repo.xbmc-kodi.cz) verfügbar.** Wenn du es von dort installierst, hält Kodi das Add-on automatisch aktuell.

### Option A: XBMC-Kodi-CZ/SK-Repository (empfohlen, automatische Updates)

1. **Unbekannte Quellen erlauben:** Öffne in Kodi **Einstellungen → System → Add-ons** und aktiviere **Unbekannte Quellen**.
2. **Quelle hinzufügen:** Öffne **Einstellungen → Dateimanager → Quelle hinzufügen**, wähle `<Keine>`, gib `https://repo.xbmc-kodi.cz` ein und benenne die Quelle, zum Beispiel `xbmc-kodi`.
3. **Repository installieren:** Öffne unter **Add-ons → Aus ZIP-Datei installieren** die Quelle `xbmc-kodi`, wähle den Ordner für deine Kodi-Version und dann das ZIP `repository.xbmc-kodi.cz`.
4. **PDC.tv installieren:** Wähle **Add-ons → Aus Repository installieren → XBMC-Kodi CZ/SK repozitář → Video-Add-ons → PDC.tv** und dann **Installieren**.

Eine bebilderte Anleitung (auf Tschechisch) findest du auf [repo.xbmc-kodi.cz](https://repo.xbmc-kodi.cz).

### Option B: ZIP von GitHub (manuelle Updates)

1. **Add-on herunterladen:** Lade die neueste `plugin.video.tv.pdc-<Version>.zip` unter [**Releases**](../../../releases) herunter.  
   *(Verwende nicht das automatisch erzeugte „Source code“-ZIP von GitHub – Kodi lehnt es ab.)*
2. **In Kodi installieren:** Öffne **Add-ons → Aus ZIP-Datei installieren** und wähle das heruntergeladene Archiv. Aktiviere **Unbekannte Quellen** in den Kodi-Einstellungen, falls danach gefragt wird. Neue Versionen musst du auf die gleiche Weise installieren.

### Anmelden und schauen

**Free**-Inhalte kannst du sofort ohne Konto ansehen. Für Freemium oder die kostenpflichtige Premium-Bibliothek öffnest du die Add-on-Einstellungen, gibst deine Zugangsdaten ein und wählst **Anmelden**.

## Projekt unterstützen

Du schaust gern Darts in Kodi? Entwicklung, Tests und Wartung kosten viele Stunden (und viel Kaffee). Wenn das Add-on deine Matchabende besser macht, kannst du das Projekt unterstützen:

<p align="left">
  <a href="https://github.com/sponsors/IDzOR">
    <img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4%20IDzOR-ea4aaa?style=for-the-badge&logo=github" alt="IDzOR über GitHub Sponsors unterstützen" />
  </a>
  &nbsp;
  <a href="https://buymeacoffee.com/idzor">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-idzor-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=white" alt="Buy Me a Coffee" />
  </a>
</p>

<sub>*Spenden unterstützen ausschließlich die Entwicklung des Open-Source-Add-ons und schalten keine kostenpflichtigen PDC.tv-Streams frei.*</sub>

## Fehlerbehebung und Fehlermeldungen

Fehler oder seltsames Wiedergabeverhalten entdeckt? Eröffne in diesem Repository ein [**Issue**](../../../issues) und gib Folgendes an:

* Deine Kodi-Version sowie Gerät bzw. Betriebssystem.
* Klare Schritte, mit denen sich der Fehler nachstellen lässt.
* **Sicherheit zuerst:** Entferne vor dem Veröffentlichen immer E-Mail-Adressen, Passwörter, Sitzungstoken und signierte Wiedergabe-URLs aus Debug-Logs und Screenshots.

## Datenschutz, Hinweis und Lizenz

* **Inoffizielles Add-on:** Dieses Projekt ist ein unabhängiges Community-Add-on und steht weder in Verbindung mit der Professional Darts Corporation noch wird es von ihr unterstützt.
* **Direkt und transparent:** Das Add-on kommuniziert ohne zwischengeschaltete Proxys direkt mit den offiziellen PDC.tv-Servern. Serverseitige Anmeldung, Abostufen und Geo-Beschränkungen werden strikt respektiert. Dein Passwort wird nur zur Anmeldung verwendet und nie gespeichert; im lokalen Kodi-Profil bleibt nur ein Sitzungstoken. Hier kannst du die [Nutzungsbedingungen von PDC.tv](https://www.pdc.tv/terms-and-conditions) lesen.
* **Open Source:** Der Code steht unter [GPL-3.0-only](../LICENSE). Die Lizenz gilt ausschließlich für den Code des Add-ons, nicht für PDC.tv-Streams, Marken oder Grafiken Dritter.
* **Rechtliche Hinweise:** Was das Add-on tut und nicht tut und was als PDC.tv-Nutzer in deiner Verantwortung bleibt: [Rechtliche Hinweise (Englisch)](LEGAL.md).

<details>
<summary><strong>🛠️ Aus dem Quellcode bauen und testen (für Entwickler)</strong></summary>

<br />

Der Branch `main` enthält nur das installierbare Add-on. Quellcode, Tests und Build-Skripte liegen im Branch [`dev`](../../../tree/dev). Führe in dessen Stammverzeichnis die Unit-Tests aus und baue das installierbare Kodi-ZIP:

```bash
python3 -m unittest discover -s tests -v
python3 runs/build_kodi_zip.py
```

Das installationsfertige Kodi-Archiv wird im Verzeichnis `dist/` erzeugt.

</details>

---

<div align="center"><sub>© 2026 IDžOR · <a href="https://www.idzor.eu/pdctv/">www.idzor.eu/pdctv</a></sub></div>
