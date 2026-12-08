# Installation reference

Baseline: released EnerPrice v2.7.6, checked against this repository on 8 December 2026. Fetch the matching release docs for newer or older installations; do not treat a PR as released.

## HACS installation

1. Open HACS, choose the Integration category and search for EnerPrice. It is in the default catalogue; a custom repository is not normally needed.
2. Download EnerPrice, then restart Home Assistant.
3. Open Settings → Devices & services → Add integration → EnerPrice.
4. Choose the market/provider and appropriate supplier configuration. Inspect the new entry's entities.

Existing custom-repository installations remain usable. For a missing catalogue result, check search/category filters and refresh repository information before changing installations. Distinguish stale HACS metadata from the installed runtime version.

A HACS update entity (its exact ID varies) means the repository was downloaded. Price sensors require the separate integration setup. For an update, download the desired stable release in HACS and restart HA; re-add/reinstall is not normally necessary.

Manual alternative: copy the repository's `custom_components/nl_day_ahead_prices` folder into HA's `custom_components` directory and restart, then add the integration. From v2.7.3 the release asset `nl_day_ahead_prices.zip` is a flat installation ZIP: its contents go **inside** that domain folder. The automatic GitHub source archive has a different layout. Do not add a nested domain directory.

## First setup

- Default sources: Nord Pool, Energy-Charts and optional ENTSO-E with the user's own enabled configuration. Do not request the token in chat. Enever is not a source in this baseline.
- NL: confirm supplier, VAT and energy tax. Preset versus own-contract choices differ. Own-contract choices need customer-confirmed amounts and VAT flags; never substitute another supplier's fees or assume public offers match an existing contract.
- BE: EUR wholesale prices and consumption planning only. Do not configure NL energy tax, supplier all-in prices, injection revenue or financial Smart/Daily advice for BE.
- NextEnergy's solar bonus is optional from v2.7.6 and off by default. Eligibility, a solar-only connection and remaining quota need confirmation; annual quota is not tracked automatically.
- Start with ordinary prices. P1, solar, gas and Forecast.Solar are optional inputs for particular advice features, not installation prerequisites.
- Tomorrow prices can be unpublished without making today unavailable. Do not promise prices at 13:00 or describe unreleased faster polling as installed behavior.

## Sources

Use the release selector and fetch the matching tagged documentation:

- [Published releases](https://github.com/LenFaki/EnerPrice/releases)
- [Installation and configuration baseline](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/README.md#installation)
- [User guide EN](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/enerprice-v2-6-user-guide.md)
- [Handleiding NL](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/enerprice-v2-6-gebruikershandleiding.md)
- [Supplier setup](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/supplier-selection-2026-12-04.md)
- [NextEnergy bonus limits](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/nextenergy-solar-bonus.md)
- [Download asset layout and counting](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/download-statistics.md)
