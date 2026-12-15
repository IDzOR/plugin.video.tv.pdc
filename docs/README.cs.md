<div align="center">

<img src="../kodi/plugin.video.tv.pdc/icon.png" alt="PDC.tv pro Kodi" width="120" height="120" />

# PDC.tv pro Kodi

**Postavte se k odhodové čáře z pohodlí gauče.**  
Neoficiální video doplněk PDC.tv pro Kodi 19 (Matrix) a novější.

[![Kodi](https://img.shields.io/badge/Kodi-19%2B%20(Matrix%20%7C%20Nexus%20%7C%20Omega)-17B2E7?style=flat-square&logo=kodi&logoColor=white)](https://kodi.tv/)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Licence](https://img.shields.io/badge/License-GPL--3.0--only-blue?style=flat-square)](../LICENSE)
[![Vydání na GitHubu](https://img.shields.io/github/v/release/IDzOR/plugin.video.tv.pdc?style=flat-square&color=f0b90b)](../../../releases)

[English](../README.md) · **Čeština** · [Slovenčina](README.sk.md) · [Deutsch](README.de.md) · [Nederlands](README.nl.md)

[Web](https://www.idzor.eu/pdctv/) • [Instalace](#rychlá-instalace) • [Funkce](#co-doplněk-nabízí) • [Katalog](#úrovně-přístupu-v-kostce) • [Podpora](#podpořte-projekt) • [Prohlášení](#soukromí-prohlášení-a-licence)

</div>

---

![Banner PDC.tv pro Kodi](../kodi/plugin.video.tv.pdc/fanart.jpg)

**PDC.tv pro Kodi** je určený pro skalní fanoušky šipek, kteří chtějí nativní přehrávání bez zbytečností prohlížeče. Přináší ostré živé přenosy, rozsáhlý archiv a plynulé přehrávání přímo na největší obrazovku v domě. Doplněk je lehký, napsaný v Pythonu, komunikuje přímo s API PDC.tv a plně podporuje adaptivní HLS (s volitelným doplňkem `InputStream Adaptive`). Z obýváku tak uděláte místo v první řadě v Ally Pally.

> **Kompatibilita:** Doplněk odpovídá standardní specifikaci Kodi 19 a novějších. Ne všechna zařízení a upravené verze Kodi byly otestovány.

## Co doplněk nabízí

* **Živé přenosy a kompletní vysílací rozpis:** Nepropásněte žádný nástup na pódium ani rozhodující leg. Procházejte živé přenosy i nadcházející akce s přehlednými štítky přístupu.
* **Archiv s více než 8 600 videi:** Ponořte se do historie šipek. Tisíce zápasů, sestřihů, rozhovorů a devítišipkových legů podle kategorie, hráče, roku nebo pomocí vyhledávání.
* **Chytrý filtr přístupu:** Ve výchozím stavu uvidíte jen to, co váš účet přehraje (**Podle mého účtu**), nebo zvolte **Vše**, **Free**, **Freemium** či **Premium**. Štítky můžete mít jako barevný text, kompaktní značku, nebo je úplně vypnout.
* **Kontrola nad přehráváním:** Zvolte pevné rozlišení, nebo nechte práci na režimu Auto. Podrobnosti o streamu uvidíte přímo v panelu **Informace** v Kodi *(v režimu Auto panel ukazuje nejvyšší profil z manifestu HLS, nikoli aktuálně měřený datový tok)*.

## Úrovně přístupu v kostce

| Štítek | Požadovaný&nbsp;účet | Videa&nbsp;v&nbsp;archivu | Co získáte |
| :--- | :--- | ---: | :--- |
| `[FREE]`&nbsp;*(zelená)* | Bez&nbsp;účtu | 197 | Vybrané bezplatné ukázky a živé přenosy |
| `[FREEMIUM]`&nbsp;*(modrá)* | Neplacený&nbsp;účet | 6&nbsp;730 | Sestřihy zápasů, rozhovory s hráči a slavné devítišipkové legy |
| `[PREMIUM]`&nbsp;*(zlatá)* | Placené&nbsp;předplatné | 1&nbsp;755 | Kompletní živé přenosy a celé záznamy zápasů *(podle vysílacích práv ve vaší zemi)* |

<sub>*Stav katalogu k 11. 12. 2026. Počty platí pro jednotlivé štítky, nejsou kumulativní (katalog hlásil celkem 8 683 položek). Dostupnost i počty se mohou na straně PDC.tv měnit.*</sub>

## Rychlá instalace

**PDC.tv je v [repozitáři XBMC-Kodi CZ/SK](https://repo.xbmc-kodi.cz).** Když ho nainstalujete odtud, Kodi bude doplněk aktualizovat automaticky.

### Možnost A: repozitář XBMC-Kodi CZ/SK (doporučeno, automatické aktualizace)

1. **Povolte neznámé zdroje:** V Kodi otevřete **Nastavení → Systém → Doplňky** a zapněte **Neznámé zdroje**.
2. **Přidejte zdroj:** Otevřete **Nastavení → Správce souborů → Přidat zdroj**, zvolte `<Žádný>`, zadejte `https://repo.xbmc-kodi.cz` a zdroj pojmenujte, třeba `xbmc-kodi`.
3. **Nainstalujte repozitář:** V **Doplňky → Instalovat ze souboru ZIP** otevřete zdroj `xbmc-kodi`, vyberte složku pro svou verzi Kodi a zvolte ZIP `repository.xbmc-kodi.cz`.
4. **Nainstalujte PDC.tv:** V **Doplňky → Instalovat z repozitáře → XBMC-Kodi CZ/SK repozitář → Video doplňky → PDC.tv** zvolte **Instalovat**.

Podrobný obrázkový návod najdete na [repo.xbmc-kodi.cz](https://repo.xbmc-kodi.cz).

### Možnost B: ZIP z GitHubu (ruční aktualizace)

1. **Stáhněte doplněk:** V sekci [**Releases**](../../../releases) stáhněte nejnovější `plugin.video.tv.pdc-<verze>.zip`.  
   *(Nepoužívejte automatický archiv „Source code“ z GitHubu – Kodi ho odmítne.)*
2. **Nainstalujte v Kodi:** Otevřete **Doplňky → Instalovat ze souboru ZIP** a vyberte stažený archiv. Pokud vás Kodi vyzve, povolte v nastavení **Neznámé zdroje**. Nové verze je pak potřeba instalovat stejně.

### Přihlaste se a sledujte

Obsah **Free** můžete sledovat hned a bez účtu. Pro Freemium nebo placenou knihovnu Premium otevřete nastavení doplňku, zadejte své přihlašovací údaje a zvolte **Přihlásit se**.

## Podpořte projekt

Sledujete šipky v Kodi rádi? Vývoj, testování a údržba zaberou spoustu hodin (a spoustu kávy). Pokud vám doplněk zpříjemňuje zápasové večery, můžete projekt podpořit:

<p align="left">
  <a href="https://github.com/sponsors/IDzOR">
    <img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4%20IDzOR-ea4aaa?style=for-the-badge&logo=github" alt="Podpořit IDzOR přes GitHub Sponsors" />
  </a>
  &nbsp;
  <a href="https://buymeacoffee.com/idzor">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-idzor-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=white" alt="Buy Me a Coffee" />
  </a>
</p>

<sub>*Příspěvky podporují pouze vývoj otevřeného doplňku a neposkytují přístup k placeným přenosům PDC.tv.*</sub>

## Řešení problémů a hlášení chyb

Narazili jste na chybu nebo podivné chování přehrávání? Založte v tomto repozitáři [**Issue**](../../../issues) a uveďte:

* Verzi Kodi a zařízení nebo operační systém.
* Přesný postup, jak chybu zopakovat.
* **Bezpečnost především:** Před zveřejněním vždy odstraňte z logů a snímků obrazovky e-mailové adresy, hesla, tokeny relace a podepsané adresy přehrávání.

## Soukromí, prohlášení a licence

* **Neoficiální doplněk:** Jde o nezávislý komunitní projekt, který není spojen s organizací Professional Darts Corporation ani jí schválen.
* **Přímo a transparentně:** Doplněk komunikuje přímo s oficiálními servery PDC.tv bez prostředníků. Plně respektuje serverové ověřování, úrovně předplatného i regionální omezení. Heslo slouží jen k přihlášení a neukládá se; doplněk si v lokálním profilu Kodi ponechává pouze token relace. Zde si můžete přečíst [podmínky používání PDC.tv](https://www.pdc.tv/terms-and-conditions).
* **Otevřený zdrojový kód:** Kód je pod licencí [GPL-3.0-only](../LICENSE). Licence se vztahuje pouze na kód doplňku, nikoli na přenosy PDC.tv, ochranné známky ani grafiku třetích stran.
* **Právní informace:** Co doplněk dělá a nedělá a co zůstává vaší odpovědností jako uživatele PDC.tv: [Právní informace (anglicky)](LEGAL.md).

<details>
<summary><strong>🛠️ Sestavení a testy ze zdrojového kódu (pro vývojáře)</strong></summary>

<br />

Větev `main` obsahuje jen instalovatelný doplněk. Zdrojový kód, testy a skripty pro sestavení jsou ve větvi [`dev`](../../../tree/dev). V jejím kořeni spusťte testy a sestavte instalační ZIP pro Kodi:

```bash
python3 -m unittest discover -s tests -v
python3 runs/build_kodi_zip.py
```

Hotový instalační archiv pro Kodi vznikne v adresáři `dist/`.

</details>

---

<div align="center"><sub>© 2026 IDžOR · <a href="https://www.idzor.eu/pdctv/">www.idzor.eu/pdctv</a></sub></div>
