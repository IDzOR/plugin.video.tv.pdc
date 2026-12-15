<div align="center">

<img src="kodi/plugin.video.tv.pdc/icon.png" alt="PDC.tv for Kodi" width="120" height="120" />

# PDC.tv for Kodi

**Step up to the oche from the comfort of your couch.**  
An unofficial PDC.tv video add-on for Kodi 19 (Matrix) and newer.

[![Kodi](https://img.shields.io/badge/Kodi-19%2B%20(Matrix%20%7C%20Nexus%20%7C%20Omega)-17B2E7?style=flat-square&logo=kodi&logoColor=white)](https://kodi.tv/)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-GPL--3.0--only-blue?style=flat-square)](LICENSE)
[![GitHub release](https://img.shields.io/github/v/release/IDzOR/plugin.video.tv.pdc?style=flat-square&color=f0b90b)](../../releases)

**English** · [Čeština](docs/README.cs.md) · [Slovenčina](docs/README.sk.md) · [Deutsch](docs/README.de.md) · [Nederlands](docs/README.nl.md)

[Website](https://www.idzor.eu/pdctv/) • [Installation](#quick-installation) • [Features](#why-its-a-game-changer) • [Catalogue](#content-tiers-at-a-glance) • [Support](#support-the-project) • [Disclaimer](#privacy-disclaimer--licence)

</div>

---

![PDC.tv for Kodi Banner](kodi/plugin.video.tv.pdc/fanart.jpg)

Built for die-hard darts fans who demand native performance without browser bloat, **PDC.tv for Kodi** brings razor-sharp live action, massive archives, and seamless playback straight to the biggest screen in your house. Engineered with a lightweight Python architecture, direct API communication, and full HLS adaptive streaming support (with optional `InputStream Adaptive` integration), it turns your media center into a front-row seat at Ally Pally.

> **Compatibility Note:** Built to standard Kodi 19+ specifications. Not every hardware device or custom Kodi fork has been tested.

## Why It’s a Game-Changer

* **Live Action & Full Broadcast Schedule:** Never miss a walk-on or a sudden-death leg. Browse live streams and upcoming events complete with clear access badges.
* **Massive 8,600+ Video Archive:** Dive deep into darts history. Explore thousands of matches, highlights, interviews, and nine-dart finishes sorted by category, player, year, or instant search.
* **Smart Access Filtering:** Show only what your account can play (**By my account**, the default) or filter by **All**, **Free**, **Freemium**, or **Premium**. Customize badge visibility to your liking—display them as crisp color-coded tags, compact markers, or turn them off completely for a clean UI.
* **Pro-Grade Stream Control:** Lock in your preferred video resolution or let Auto mode handle the heavy lifting. Inspect underlying stream metadata directly in Kodi’s on-screen **Info** panel *(in Auto mode, the displayed profile reflects the highest tier in the HLS manifest rather than a real-time bitrate readout)*.

## Content Tiers at a Glance

| Badge | Account&nbsp;Required | VOD&nbsp;Catalogue | What You Get |
| :--- | :--- | ---: | :--- |
| `[FREE]`&nbsp;*(green)* | None | 197 | Selected free clips and live streams |
| `[FREEMIUM]`&nbsp;*(blue)* | Free&nbsp;account | 6,730 | Match highlights, player interviews, and iconic nine-dart legs |
| `[PREMIUM]`&nbsp;*(gold)* | Paid&nbsp;subscription | 1,755 | Full live broadcasts and complete match replays *(subject to your regional rights)* |

<sub>*Catalogue snapshot from 11 December 2026. Counts reflect individual label tags rather than cumulative totals (catalogue reported 8,683 total items). Availability and counts are subject to change by PDC.tv.*</sub>

## Quick Installation

**PDC.tv is available in the [XBMC-Kodi CZ/SK repository](https://repo.xbmc-kodi.cz).** Install it from there and Kodi will keep the add-on up to date automatically.

### Option A: XBMC-Kodi CZ/SK repository (recommended, automatic updates)

1. **Allow unknown sources:** In Kodi, open **Settings → System → Add-ons** and turn on **Unknown sources**.
2. **Add the source:** Open **Settings → File manager → Add source**, select `<None>`, enter `https://repo.xbmc-kodi.cz` and name the source, for example `xbmc-kodi`.
3. **Install the repository:** Go to **Add-ons → Install from zip file**, open the `xbmc-kodi` source, choose the folder for your Kodi version and select the `repository.xbmc-kodi.cz` ZIP.
4. **Install PDC.tv:** Go to **Add-ons → Install from repository → XBMC-Kodi CZ/SK repozitář → Video add-ons → PDC.tv** and select **Install**.

A step-by-step guide with screenshots (in Czech) is on [repo.xbmc-kodi.cz](https://repo.xbmc-kodi.cz).

### Option B: ZIP from GitHub (manual updates)

1. **Download the Add-on:** Grab the latest `plugin.video.tv.pdc-<version>.zip` from the [**Releases**](../../releases) tab.  
   *(Do not use GitHub's automatic "Source code" ZIP—Kodi will reject it.)*
2. **Install in Kodi:** Open **Add-ons → Install from zip file** and select the downloaded archive. Enable **Unknown sources** in Kodi settings if prompted. New versions have to be installed the same way.

### Sign In & Watch

Start watching **Free** content immediately without an account. To unlock your Freemium or paid Premium library, open the add-on settings, enter your credentials, and select **Sign in**.

## Support the Project

Love watching darts on Kodi? Development, testing, and maintenance take countless hours (and plenty of coffee). If this add-on makes your match nights better, consider backing the project:

<p align="left">
  <a href="https://github.com/sponsors/IDzOR">
    <img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4%20IDzOR-ea4aaa?style=for-the-badge&logo=github" alt="Sponsor IDzOR on GitHub" />
  </a>
  &nbsp;
  <a href="https://buymeacoffee.com/idzor">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-idzor-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=white" alt="Buy Me a Coffee" />
  </a>
</p>

<sub>*Donations support open-source add-on development only and do not grant access to paid PDC.tv streams.*</sub>

## Troubleshooting & Bug Reports

Spotted a bug or a weird playback glitch? Open an [**Issue**](../../issues) in this repository and include:

* Your Kodi version and hardware/OS platform.
* Clear steps to reproduce the issue.
* **Security first:** Always strip out email addresses, passwords, session tokens, and signed playback URLs from debug logs and screenshots before posting.

## Privacy, Disclaimer & Licence

* **Unofficial Add-on:** This project is an independent, community-built add-on and is neither affiliated with nor endorsed by the Professional Darts Corporation.
* **Direct & Transparent:** The add-on communicates directly with official PDC.tv endpoints without intermediate proxies. It strictly respects server-side authentication, subscription tiers, and geo-restrictions. Your password is used only to sign in and is never stored; the add-on keeps just a session token in your local Kodi profile. You can read the [PDC.tv Terms and Conditions](https://www.pdc.tv/terms-and-conditions) here.
* **Open Source:** The codebase is licensed under [GPL-3.0-only](LICENSE). This license applies strictly to the add-on code and does not cover PDC.tv streams, trademarks, or third-party artwork.
* **Legal Notice:** What the add-on does and does not do, and what remains your responsibility as a PDC.tv user: [Legal notice](docs/LEGAL.md).

<details>
<summary><strong>🛠️ Build & Test From Source (For Developers)</strong></summary>

<br />

The `main` branch contains only the installable add-on. Source code, tests and build scripts live in the [`dev`](../../tree/dev) branch. From its root, run the unit test suite and package the installable Kodi ZIP:

```bash
python3 -m unittest discover -s tests -v
python3 runs/build_kodi_zip.py
```

The ready-to-install Kodi archive will be generated inside the `dist/` directory.

</details>

---

<div align="center"><sub>© 2026 IDžOR · <a href="https://www.idzor.eu/pdctv/">www.idzor.eu/pdctv</a></sub></div>
