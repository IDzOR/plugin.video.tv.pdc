<div align="center">

<img src="../kodi/plugin.video.tv.pdc/icon.png" alt="PDC.tv voor Kodi" width="120" height="120" />

# PDC.tv voor Kodi

**Stap vanuit je luie stoel naar de oche.**  
De onofficiële PDC.tv-video-add-on voor Kodi 19 (Matrix) en hoger.

[![Kodi](https://img.shields.io/badge/Kodi-19%2B%20(Matrix%20%7C%20Nexus%20%7C%20Omega)-17B2E7?style=flat-square&logo=kodi&logoColor=white)](https://kodi.tv/)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Licentie](https://img.shields.io/badge/License-GPL--3.0--only-blue?style=flat-square)](../LICENSE)
[![GitHub-release](https://img.shields.io/github/v/release/IDzOR/plugin.video.tv.pdc?style=flat-square&color=f0b90b)](../../../releases)

[English](../README.md) · [Čeština](README.cs.md) · [Slovenčina](README.sk.md) · [Deutsch](README.de.md) · **Nederlands**

[Website](https://www.idzor.eu/pdctv/) • [Installatie](#snelle-installatie) • [Functies](#wat-de-add-on-biedt) • [Catalogus](#toegangsniveaus-in-één-oogopslag) • [Steun](#steun-het-project) • [Disclaimer](#privacy-disclaimer-en-licentie)

</div>

---

![PDC.tv voor Kodi banner](../kodi/plugin.video.tv.pdc/fanart.jpg)

**PDC.tv voor Kodi** is gemaakt voor echte dartsfans die native weergave willen zonder overbodige browserrompslomp. De add-on brengt haarscherpe live-actie, enorme archieven en soepele weergave rechtstreeks naar het grootste scherm in huis. Hij is licht, geschreven in Python, praat rechtstreeks met de PDC.tv-API en ondersteunt adaptieve HLS volledig (met optioneel `InputStream Adaptive`). Zo wordt je mediacenter een plek op de eerste rij in Ally Pally.

> **Compatibiliteit:** Gebouwd volgens de standaardspecificatie van Kodi 19 en hoger. Niet elk apparaat en niet elke aangepaste Kodi-versie is getest.

## Wat de add-on biedt

* **Live-actie en volledig uitzendschema:** Mis geen enkele walk-on of beslissende leg. Bekijk livestreams en komende evenementen met duidelijke toegangslabels.
* **Archief met meer dan 8.600 video's:** Duik in de dartsgeschiedenis. Duizenden wedstrijden, hoogtepunten, interviews en negendarters op categorie, speler, jaar of via zoeken.
* **Slim toegangsfilter:** Standaard zie je alleen wat je account kan afspelen (**Op basis van mijn account**), of filter op **Alles**, **Free**, **Freemium** of **Premium**. Toon labels als gekleurde tags of compacte markering, of zet ze helemaal uit.
* **Volledige controle over de stream:** Kies een vaste resolutie of laat de stand Auto het werk doen. Streamgegevens zie je direct in het Kodi-venster **Info** *(in de stand Auto zie je het hoogste profiel uit het HLS-manifest, niet de actueel gemeten bitrate)*.

## Toegangsniveaus in één oogopslag

| Label | Vereist&nbsp;account | Video's&nbsp;in&nbsp;het&nbsp;archief | Wat je krijgt |
| :--- | :--- | ---: | :--- |
| `[FREE]`&nbsp;*(groen)* | Geen&nbsp;account | 197 | Geselecteerde gratis clips en livestreams |
| `[FREEMIUM]`&nbsp;*(blauw)* | Gratis&nbsp;account | 6.730 | Wedstrijdhoogtepunten, spelersinterviews en iconische negendarters |
| `[PREMIUM]`&nbsp;*(goud)* | Betaald&nbsp;abonnement | 1.755 | Volledige live-uitzendingen en complete wedstrijdherhalingen *(afhankelijk van de uitzendrechten in je regio)* |

<sub>*Stand van de catalogus op 11 december 2026. De aantallen gelden per label en zijn niet cumulatief (de catalogus meldde in totaal 8.683 items). Beschikbaarheid en aantallen kunnen door PDC.tv worden gewijzigd.*</sub>

## Snelle installatie

**PDC.tv staat in de [XBMC-Kodi CZ/SK-repository](https://repo.xbmc-kodi.cz).** Installeer je de add-on daarvandaan, dan houdt Kodi hem automatisch up-to-date.

### Optie A: XBMC-Kodi CZ/SK-repository (aanbevolen, automatische updates)

1. **Sta onbekende bronnen toe:** Open in Kodi **Instellingen → Systeem → Add-ons** en zet **Onbekende bronnen** aan.
2. **Voeg de bron toe:** Open **Instellingen → Bestandsbeheer → Bron toevoegen**, kies `<Geen>`, vul `https://repo.xbmc-kodi.cz` in en geef de bron een naam, bijvoorbeeld `xbmc-kodi`.
3. **Installeer de repository:** Open via **Add-ons → Installeren vanuit zipbestand** de bron `xbmc-kodi`, kies de map voor jouw Kodi-versie en selecteer het ZIP-bestand `repository.xbmc-kodi.cz`.
4. **Installeer PDC.tv:** Ga naar **Add-ons → Installeren vanuit repository → XBMC-Kodi CZ/SK repozitář → Video-add-ons → PDC.tv** en kies **Installeren**.

Een stapsgewijze handleiding met afbeeldingen (in het Tsjechisch) staat op [repo.xbmc-kodi.cz](https://repo.xbmc-kodi.cz).

### Optie B: ZIP van GitHub (handmatige updates)

1. **Download de add-on:** Haal de nieuwste `plugin.video.tv.pdc-<versie>.zip` op onder [**Releases**](../../../releases).  
   *(Gebruik niet het automatische „Source code“-ZIP-bestand van GitHub – Kodi weigert dat.)*
2. **Installeer in Kodi:** Open **Add-ons → Installeren vanuit zipbestand** en kies het gedownloade archief. Sta **Onbekende bronnen** toe in de Kodi-instellingen als daarom wordt gevraagd. Nieuwe versies moet je op dezelfde manier installeren.

### Meld je aan en kijk

**Free**-inhoud kun je meteen zonder account bekijken. Voor Freemium of de betaalde Premium-bibliotheek open je de instellingen van de add-on, vul je je gegevens in en kies je **Aanmelden**.

## Steun het project

Kijk je graag darts in Kodi? Ontwikkeling, testen en onderhoud kosten veel uren (en veel koffie). Maakt deze add-on je wedstrijdavonden beter, overweeg dan het project te steunen:

<p align="left">
  <a href="https://github.com/sponsors/IDzOR">
    <img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4%20IDzOR-ea4aaa?style=for-the-badge&logo=github" alt="IDzOR steunen via GitHub Sponsors" />
  </a>
  &nbsp;
  <a href="https://buymeacoffee.com/idzor">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-idzor-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=white" alt="Buy Me a Coffee" />
  </a>
</p>

<sub>*Donaties steunen uitsluitend de ontwikkeling van de opensource-add-on en geven geen toegang tot betaalde PDC.tv-streams.*</sub>

## Problemen oplossen en fouten melden

Een fout of vreemd afspeelgedrag gezien? Open een [**Issue**](../../../issues) in deze repository en vermeld:

* Je Kodi-versie en je apparaat of besturingssysteem.
* Duidelijke stappen om het probleem te reproduceren.
* **Veiligheid voorop:** Verwijder vóór het delen altijd e-mailadressen, wachtwoorden, sessietokens en ondertekende afspeel-URL's uit debuglogs en schermafbeeldingen.

## Privacy, disclaimer en licentie

* **Onofficiële add-on:** Dit is een onafhankelijke community-add-on die niet verbonden is aan en niet wordt onderschreven door de Professional Darts Corporation.
* **Direct en transparant:** De add-on communiceert zonder tussenliggende proxy's rechtstreeks met de officiële PDC.tv-servers. Authenticatie aan serverzijde, abonnementsniveaus en geografische beperkingen worden strikt gerespecteerd. Je wachtwoord wordt alleen gebruikt om aan te melden en nooit opgeslagen; in je lokale Kodi-profiel blijft alleen een sessietoken. Hier kun je de [voorwaarden van PDC.tv](https://www.pdc.tv/terms-and-conditions) lezen.
* **Open source:** De code valt onder [GPL-3.0-only](../LICENSE). Die licentie geldt uitsluitend voor de code van de add-on, niet voor PDC.tv-streams, handelsmerken of beeldmateriaal van derden.
* **Juridische informatie:** Wat de add-on wel en niet doet en wat als PDC.tv-gebruiker jouw verantwoordelijkheid blijft: [Juridische informatie (Engels)](LEGAL.md).

<details>
<summary><strong>🛠️ Bouwen en testen vanuit de broncode (voor ontwikkelaars)</strong></summary>

<br />

De branch `main` bevat alleen de installeerbare add-on. Broncode, tests en buildscripts staan in de branch [`dev`](../../../tree/dev). Voer vanuit de hoofdmap daarvan de unittests uit en bouw het installeerbare Kodi-ZIP-bestand:

```bash
python3 -m unittest discover -s tests -v
python3 runs/build_kodi_zip.py
```

Het installatieklare Kodi-archief verschijnt in de map `dist/`.

</details>

---

<div align="center"><sub>© 2026 IDžOR · <a href="https://www.idzor.eu/pdctv/">www.idzor.eu/pdctv</a></sub></div>
