# HACS downloads and GitHub badges / Downloadteller en badges

Checked against the current release and HACS source on 3 December 2026.

## Nederlands

EnerPrice is sinds 26 november opgenomen in de officiële HACS-catalogus via
[hacs/default#12330](https://github.com/hacs/default/pull/12330). Dat staat los
van de downloadstatistieken: opname in de catalogus start zelf geen teller.

EnerPrice v2.7.1 heeft geen geüploade releasebijlagen. HACS gebruikt momenteel
het repositoryarchief om de integratie te installeren. De automatisch door
GitHub aangeboden **Source code (zip)** is geen geüploade releasebijlage met
een publieke `download_count`. Daarom kan de HACS-teller ontbreken of nul zijn,
ook wanneer EnerPrice wel geïnstalleerd wordt.

HACS gebruikt de `download_count` van een geselecteerde bijlage van de gekozen
release. Die teller hoort bij dat bestand; het is geen betrouwbare telling van
alle historische EnerPrice-downloads of unieke gebruikers. Installeren, bijwerken
en opnieuw downloaden kunnen ieder een verzoek opleveren. Zichtbaarheid van
nieuwe getallen hangt ook af van het verversen van de HACS-metadata.

Om toekomstige HACS-downloads meetbaar te maken, moet de releaseprocedure een
vast installatie-ZIP-bestand publiceren en moet `hacs.json` met `zip_release`
en `filename` naar dat bestand verwijzen. Dat vraagt een geteste wijziging van
de verpakking en installatieprocedure. Alleen een downloadbadge toevoegen telt
de huidige archiefdownloads niet alsnog. Eerdere archiefdownloads zijn niet
achteraf te reconstrueren uit de publieke releasebijlageteller.

HACS haalt de documentatie op van de geïnstalleerde versie, of van de gekozen
laatste versie als nog niets is geïnstalleerd. Een correctie op GitHub `main`
verandert dus niet direct de tekst bij een oudere geïnstalleerde release.
Informatie bijwerken ververst metadata; voor de nieuwe versiegebonden README
moet de documentatiecorrectie worden meegenomen in een release.

De README-badges tonen de laatste stabiele release, de opname in HACS en de
CI/HACS/Hassfest-resultaten van `main`. Een Home Assistant **Custom Integration**
badge blijft correct: HACS-opname maakt EnerPrice geen onderdeel van HA Core.
Er wordt geen download- of gebruikersaantal getoond waarvoor bewijs ontbreekt.

## English

EnerPrice joined the HACS default catalogue on 26 November 2026. Catalogue
inclusion and download counters are separate. Stable v2.7.1 has no uploaded
release assets; HACS currently installs the repository archive. GitHub's
automatic source-code archive is not an uploaded asset exposing `download_count`.
A missing/zero HACS counter therefore does not establish zero installations.

HACS takes the selected release asset's download counter. It is not a count of
unique users or active installations, and installations, updates and redownloads
can each count. Metadata refresh affects when new values appear. A measured
install ZIP would require packaging/upload automation and matching `zip_release`
and `filename` fields in `hacs.json`; a badge alone cannot recover prior archive
downloads. No packaging or telemetry change is made by this documentation update.

HACS reads documentation from the installed version (or the selected latest
version before installation). README changes on GitHub `main` can therefore
precede what HACS displays; metadata refresh alone does not switch the
version-bound documentation.

The README badges cover the latest stable release, HACS default inclusion and
`main` CI/HACS/Hassfest checks. HA's Custom Integration label remains accurate
because HACS inclusion does not make an integration part of Home Assistant Core.

## Primary references

- [HACS repository handling](https://github.com/hacs/integration/blob/main/custom_components/hacs/repositories/base.py): selected release asset, `download_count`, `_find_target_asset` and archive download paths.
- [GitHub release-asset API](https://docs.github.com/en/rest/releases/assets): download counts belong to release assets.
- [ZIP release packaging](https://contributors.home-assistant.io/marketplace/guides/releases/#ship-a-zip-file): `zip_release`, `filename` and extraction into the integration folder.
- [Refresh HACS metadata](https://www.hacs.xyz/docs/use/repositories/dashboard/#updating-repository-metadata).
