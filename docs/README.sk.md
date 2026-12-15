<div align="center">

<img src="../kodi/plugin.video.tv.pdc/icon.png" alt="PDC.tv pre Kodi" width="120" height="120" />

# PDC.tv pre Kodi

**Postavte sa k čiare hodu z pohodlia gauča.**  
Neoficiálny video doplnok PDC.tv pre Kodi 19 (Matrix) a novšie.

[![Kodi](https://img.shields.io/badge/Kodi-19%2B%20(Matrix%20%7C%20Nexus%20%7C%20Omega)-17B2E7?style=flat-square&logo=kodi&logoColor=white)](https://kodi.tv/)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Licencia](https://img.shields.io/badge/License-GPL--3.0--only-blue?style=flat-square)](../LICENSE)
[![Vydanie na GitHube](https://img.shields.io/github/v/release/IDzOR/plugin.video.tv.pdc?style=flat-square&color=f0b90b)](../../../releases)

[English](../README.md) · [Čeština](README.cs.md) · **Slovenčina** · [Deutsch](README.de.md) · [Nederlands](README.nl.md)

[Web](https://www.idzor.eu/pdctv/) • [Inštalácia](#rýchla-inštalácia) • [Funkcie](#čo-doplnok-ponúka) • [Katalóg](#úrovne-prístupu-v-skratke) • [Podpora](#podporte-projekt) • [Vyhlásenie](#súkromie-vyhlásenie-a-licencia)

</div>

---

![Banner PDC.tv pre Kodi](../kodi/plugin.video.tv.pdc/fanart.jpg)

**PDC.tv pre Kodi** je určený pre skalných fanúšikov šípok, ktorí chcú natívne prehrávanie bez zbytočností prehliadača. Prináša ostré živé prenosy, rozsiahly archív a plynulé prehrávanie priamo na najväčšiu obrazovku v dome. Doplnok je ľahký, napísaný v Pythone, komunikuje priamo s API PDC.tv a plne podporuje adaptívne HLS (s voliteľným doplnkom `InputStream Adaptive`). Z obývačky tak urobíte miesto v prvom rade v Ally Pally.

> **Kompatibilita:** Doplnok zodpovedá štandardnej špecifikácii Kodi 19 a novších. Nie všetky zariadenia a upravené verzie Kodi boli otestované.

## Čo doplnok ponúka

* **Živé prenosy a kompletný program vysielania:** Nezmeškajte žiadny nástup na pódium ani rozhodujúci leg. Prezerajte si živé prenosy aj pripravované podujatia s prehľadnými štítkami prístupu.
* **Archív s viac než 8 600 videami:** Ponorte sa do histórie šípok. Tisíce zápasov, zostrihov, rozhovorov a deväťšípkových legov podľa kategórie, hráča, roka alebo pomocou vyhľadávania.
* **Inteligentný filter prístupu:** Predvolene uvidíte len to, čo váš účet prehrá (**Podľa môjho účtu**), alebo zvoľte **Všetko**, **Free**, **Freemium** či **Premium**. Štítky môžete mať ako farebný text, kompaktnú značku, alebo ich úplne vypnúť.
* **Kontrola nad prehrávaním:** Zvoľte pevné rozlíšenie, alebo nechajte prácu na režim Auto. Podrobnosti o streame uvidíte priamo v paneli **Informácie** v Kodi *(v režime Auto panel ukazuje najvyšší profil z manifestu HLS, nie aktuálne meraný dátový tok)*.

## Úrovne prístupu v skratke

| Štítok | Potrebný&nbsp;účet | Videá&nbsp;v&nbsp;archíve | Čo získate |
| :--- | :--- | ---: | :--- |
| `[FREE]`&nbsp;*(zelený)* | Bez&nbsp;účtu | 197 | Vybrané bezplatné ukážky a živé prenosy |
| `[FREEMIUM]`&nbsp;*(modrý)* | Bezplatný&nbsp;účet | 6&nbsp;730 | Zostrihy zápasov, rozhovory s hráčmi a slávne deväťšípkové legy |
| `[PREMIUM]`&nbsp;*(zlatý)* | Platené&nbsp;predplatné | 1&nbsp;755 | Kompletné živé prenosy a celé záznamy zápasov *(podľa vysielacích práv vo vašej krajine)* |

<sub>*Stav katalógu k 11. 12. 2026. Počty platia pre jednotlivé štítky, nie sú kumulatívne (katalóg hlásil celkom 8 683 položiek). Dostupnosť aj počty sa môžu na strane PDC.tv meniť.*</sub>

## Rýchla inštalácia

**PDC.tv je v [repozitári XBMC-Kodi CZ/SK](https://repo.xbmc-kodi.cz).** Keď ho nainštalujete odtiaľ, Kodi bude doplnok aktualizovať automaticky.

### Možnosť A: repozitár XBMC-Kodi CZ/SK (odporúčané, automatické aktualizácie)

1. **Povoľte neznáme zdroje:** V Kodi otvorte **Nastavenia → Systém → Doplnky** a zapnite **Neznáme zdroje**.
2. **Pridajte zdroj:** Otvorte **Nastavenia → Správca súborov → Pridať zdroj**, zvoľte `<Žiadny>`, zadajte `https://repo.xbmc-kodi.cz` a zdroj pomenujte, napríklad `xbmc-kodi`.
3. **Nainštalujte repozitár:** V **Doplnky → Inštalovať zo súboru ZIP** otvorte zdroj `xbmc-kodi`, vyberte priečinok pre svoju verziu Kodi a zvoľte ZIP `repository.xbmc-kodi.cz`.
4. **Nainštalujte PDC.tv:** V **Doplnky → Inštalovať z repozitára → XBMC-Kodi CZ/SK repozitář → Video doplnky → PDC.tv** zvoľte **Inštalovať**.

Podrobný obrázkový návod (v češtine) nájdete na [repo.xbmc-kodi.cz](https://repo.xbmc-kodi.cz).

### Možnosť B: ZIP z GitHubu (ručné aktualizácie)

1. **Stiahnite doplnok:** V sekcii [**Releases**](../../../releases) stiahnite najnovší `plugin.video.tv.pdc-<verzia>.zip`.  
   *(Nepoužívajte automatický archív „Source code“ z GitHubu – Kodi ho odmietne.)*
2. **Nainštalujte v Kodi:** Otvorte **Doplnky → Inštalovať zo súboru ZIP** a vyberte stiahnutý archív. Ak vás Kodi vyzve, povoľte v nastaveniach **Neznáme zdroje**. Nové verzie je potom potrebné inštalovať rovnako.

### Prihláste sa a sledujte

Obsah **Free** môžete sledovať hneď a bez účtu. Pre Freemium alebo platenú knižnicu Premium otvorte nastavenia doplnku, zadajte svoje prihlasovacie údaje a vyberte **Prihlásiť sa**.

## Podporte projekt

Sledujete šípky v Kodi radi? Vývoj, testovanie a údržba zaberú veľa hodín (a veľa kávy). Ak vám doplnok spríjemňuje zápasové večery, môžete projekt podporiť:

<p align="left">
  <a href="https://github.com/sponsors/IDzOR">
    <img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4%20IDzOR-ea4aaa?style=for-the-badge&logo=github" alt="Podporiť IDzOR cez GitHub Sponsors" />
  </a>
  &nbsp;
  <a href="https://buymeacoffee.com/idzor">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-idzor-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=white" alt="Buy Me a Coffee" />
  </a>
</p>

<sub>*Príspevky podporujú iba vývoj otvoreného doplnku a neposkytujú prístup k plateným prenosom PDC.tv.*</sub>

## Riešenie problémov a hlásenie chýb

Narazili ste na chybu alebo zvláštne správanie prehrávania? Vytvorte v tomto repozitári [**Issue**](../../../issues) a uveďte:

* Verziu Kodi a zariadenie alebo operačný systém.
* Presný postup, ako chybu zopakovať.
* **Bezpečnosť predovšetkým:** Pred zverejnením vždy odstráňte z logov a snímok obrazovky e-mailové adresy, heslá, tokeny relácie a podpísané adresy prehrávania.

## Súkromie, vyhlásenie a licencia

* **Neoficiálny doplnok:** Ide o nezávislý komunitný projekt, ktorý nie je spojený s organizáciou Professional Darts Corporation ani ňou schválený.
* **Priamo a transparentne:** Doplnok komunikuje priamo s oficiálnymi servermi PDC.tv bez sprostredkovateľov. Plne rešpektuje serverové overovanie, úrovne predplatného aj regionálne obmedzenia. Heslo slúži len na prihlásenie a neukladá sa; doplnok si v lokálnom profile Kodi ponecháva iba token relácie. Tu si môžete prečítať [podmienky používania PDC.tv](https://www.pdc.tv/terms-and-conditions).
* **Otvorený zdrojový kód:** Kód je pod licenciou [GPL-3.0-only](../LICENSE). Licencia sa vzťahuje iba na kód doplnku, nie na prenosy PDC.tv, ochranné známky ani grafiku tretích strán.
* **Právne informácie:** Čo doplnok robí a nerobí a čo zostáva vašou zodpovednosťou ako používateľa PDC.tv: [Právne informácie (v angličtine)](LEGAL.md).

<details>
<summary><strong>🛠️ Zostavenie a testy zo zdrojového kódu (pre vývojárov)</strong></summary>

<br />

Vetva `main` obsahuje len inštalovateľný doplnok. Zdrojový kód, testy a skripty na zostavenie sú vo vetve [`dev`](../../../tree/dev). V jej koreni spustite testy a zostavte inštalačný ZIP pre Kodi:

```bash
python3 -m unittest discover -s tests -v
python3 runs/build_kodi_zip.py
```

Hotový inštalačný archív pre Kodi vznikne v adresári `dist/`.

</details>

---

<div align="center"><sub>© 2026 IDžOR · <a href="https://www.idzor.eu/pdctv/">www.idzor.eu/pdctv</a></sub></div>
