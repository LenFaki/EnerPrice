# HACS downloads and GitHub badges / Downloadteller en badges

Packaging and source check: **4 December 2026**. Available from **EnerPrice 2.7.3**.

## Nederlands

EnerPrice publiceert vanaf 2.7.3 bij iedere nieuwe release het installatiebestand
**`nl_day_ahead_prices.zip`**. `hacs.json` verwijst ernaar met `zip_release: true`
en `filename`. HACS downloadt dit bestand en kan de GitHub-downloadteller ervan
gebruiken. Ook de README-badge toont downloads van dit bestand bij de laatste
stabiele release. De teller hoort bij die release; bij een nieuwe release begint
het nieuwe bestand met een eigen teller.

Dit meet **bestandsdownloads**, geen unieke gebruikers of actieve installaties.
Installaties, updates, herinstallaties, rechtstreekse ZIP-downloads en automatische
controles kunnen allemaal meetellen. De integratie verstuurt hiervoor geen nieuwe
telemetrie vanuit Home Assistant. De teller en badge kunnen achterlopen door
verversing van metadata en caching; een nul direct na publicatie is normaal.
Gebruik zo nodig **Informatie bijwerken** bij de repository in HACS. Verschijnt
de nieuwe release nog niet, wacht dan op de volgende catalogusverversing.

Releases tot en met **2.7.2** gebruikten het broncodearchief zonder geüpload
installatiebestand. Hun eerdere archiefdownloads zijn niet achteraf te tellen.
Die bestaande releases en tags blijven ongewijzigd. De automatisch aangeboden
**Source code (zip)** is niet het nieuwe installatiebestand.

De ZIP bevat de inhoud van `custom_components/nl_day_ahead_prices` plus de
MIT-licentie. `manifest.json` staat direct in de ZIP-hoofdmap, want HACS pakt
het bestand uit **in** `custom_components/nl_day_ahead_prices`. Er komt geen
extra maplaag bij. Bestaande instellingen en entiteits-ID's blijven behouden.

De workflow bouwt vanuit de exacte geteste commit, controleert de verpakking en
maakt eerst een conceptrelease met de ZIP. Pas na controle van de upload wordt
de release openbaar. Een bestaande bijlage wordt niet overschreven: dat voorkomt
ook het onbedoeld opnieuw beginnen van de teller van hetzelfde releasebestand.

HACS toont versiegebonden documentatie. Een README-wijziging op GitHub `main`
verschijnt daardoor niet meteen bij een oudere geïnstalleerde versie. De
Home Assistant **Custom Integration**-badge blijft correct: HACS-opname maakt
EnerPrice geen onderdeel van HA Core.

## English

From 2.7.3, each release includes **`nl_day_ahead_prices.zip`**, selected by
`zip_release` and `filename` in `hacs.json`. HACS can use that asset's GitHub
download counter; the README badge shows the same asset for the latest stable
release. Each release asset has its own counter, not a lifetime install count.

Downloads include installs, updates, retries, direct requests and automated
verification. They do not measure unique users or active installations. There
is no new integration telemetry. Metadata refresh and caches can delay display;
zero immediately after publication is normal. Earlier archive downloads from
2.7.2 and older cannot be reconstructed, and existing releases/tags are unchanged.

The archive has integration files and the MIT license at its root. HACS extracts
it into the integration's existing directory. CI builds from the exact tested
commit, checks the package, uploads to a draft release and verifies the uploaded
asset before publication. Existing assets are never overwritten. Configuration,
entity IDs, tariff logic and advice are unchanged by this packaging release.

HACS reads the README of the installed/selected version, so GitHub main and an
older installed version can show different documentation.

## Primary references

- [HACS repository handling](https://github.com/hacs/integration/blob/main/custom_components/hacs/repositories/base.py): selected asset's `download_count`, `_find_target_asset` and direct extraction into the integration directory.
- [GitHub release-asset API](https://docs.github.com/en/rest/releases/assets): download counts and upload metadata.
- [Marketplace ZIP packaging](https://contributors.home-assistant.io/marketplace/guides/releases/#ship-a-zip-file).
- [Shields badge for the latest release asset](https://shields.io/badges/git-hub-downloads-specific-asset-latest-release).
