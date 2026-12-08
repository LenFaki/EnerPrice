# EnerPrice documentation / Documentatie

Current branch documentation: **v2.7.9**. The [GitHub releases page](https://github.com/LenFaki/EnerPrice/releases)
shows the published version; preparing documentation in a PR does not publish a release.

| Subject / Onderwerp | Documentation / Documentatie |
| --- | --- |
| AI skills / AI-hulp | [Installation, sensor selection and ApexCharts](ai-skills.md) |
| Forecast freshness (v2.7.8) | [Repeated values, stale reports and diagnosis](forecast-freshness.md) |
| External all-in feed (v2.7.9) | [Omnibattery setup, contract and limitations](external-price-feed.md) |
| Setup, daily advice and troubleshooting | [English user guide](enerprice-v2-6-user-guide.md) · [Nederlandse handleiding](enerprice-v2-6-gebruikershandleiding.md) |
| Feature overview / Functieoverzicht | [English README](../README.md) · [Nederlandse README](../README.nl.md) |
| Powerpeers contract settings | [Confirmed tariffs, VAT, dated export rules and limits](powerpeers-tariff-review.md) |
| Tomorrow publication (v2.7.7) | [Polling, provider fallback and limitations](tomorrow-price-publication.md) |
| NextEnergy solar bonus (v2.7.6) | [Default-off setup, eligibility and unmetered quota limits](nextenergy-solar-bonus.md) |
| Frank Energie and NextEnergy | [Customer contract setup and calculation limits](frank-nextenergy.md) |
| Additional suppliers | [21 reviewed: select only overall scores above 6.5](supplier-selection-2026-12-04.md) |
| Supplier coverage / Leveranciersdekking | [Comparison with 35 names at jeroen.nl, 4 December 2026](supplier-coverage-2026-12-04.md) |
| Belgian market / Belgische markt | [Wholesale-only setup, available services and exclusions](belgium-support-plan.md) |
| Dashboard examples / Dashboardvoorbeelden | [English recipes](dashboard-recipes.md) · [Nederlandse voorbeelden](dashboard-recipes.nl.md) |
| 2027 supplier review / Leverancierscontrole | [Amounts, source status and limitations](supplier-tariffs-2027.md) |
| NL supplier tariffs | [Registry, provenance and troubleshooting](supplier-tariff-registry.md) |
| v2.7.9 external all-in feed | [Bilingual release notes](releases/v2.7.9.md) |
| v2.7.8 forecast freshness | [Bilingual release notes](releases/v2.7.8.md) |
| v2.7.7 publication timing and AI skills | [Bilingual release notes](releases/v2.7.7.md) |
| v2.7.6 NextEnergy solar bonus | [Bilingual release notes](releases/v2.7.6.md) |
| v2.7.5 price-sensor performance | [Patch notes](releases/v2.7.5.md) · [Evidence and limitations](price-sensor-performance.md) |
| v2.7.4 supplier choices / Leverancierskeuzes | [Bilingual release notes](releases/v2.7.4.md) |
| v2.7.3 HACS downloads | [ZIP packaging and download counting](releases/v2.7.3.md) |
| v2.7.2 tariffs / Tarieven | [2027 changes and setup](releases/v2.7.2.md) |
| v2.7.1 maintenance / Onderhoud | [Bilingual patch notes](releases/v2.7.1.md) |
| v2.7.0 changes / Wijzigingen | [Bilingual release notes](releases/v2.7.0.md) · [Changelog](../CHANGELOG.md) |
| HACS downloads and badges / Downloadteller en badges | [Counting method and limitations](download-statistics.md) |
| Release procedure | [Maintainer instructions](releases.md) |

NL supports configured supplier all-in estimates and optional Smart/Daily financial advice.
BE supports wholesale prices and consumption planning only, excluding VAT, taxes,
grid tariffs and supplier fees. Powerpeers requires customer-confirmed contract values.

**Nederlands:** NL ondersteunt ingestelde all-inramingen en optioneel financieel
Smart/Dagelijks advies. BE ondersteunt alleen marktprijzen en verbruiksplanning,
exclusief btw, belastingen, nettarieven en leverancierskosten. Powerpeers gebruikt
de contractwaarden die je zelf controleert en bevestigt.

The existing user-guide filenames and screenshot anchors are retained so old links
keep working. Dashboard screenshots are dated NL examples, not a default BE dashboard.

Historical material: `daily-advisor*.md` records the PR1–PR3 design stages;
`performance-beta*.md` records the performance investigation and worker bootstrap.
Those stage-specific version statements are not current installation instructions.
Historical release notes under `releases/` describe each release as published.
