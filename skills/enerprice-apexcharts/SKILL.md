---
name: enerprice-apexcharts
description: Create or troubleshoot Home Assistant ApexCharts cards using EnerPrice market, all-in or export price attributes. Use for EUR/kWh versus ct/kWh, missing tomorrow data, renamed entities and hourly/quarter-hour graph data. Generate reviewable YAML without Home Assistant access.
---

# EnerPrice ApexCharts

Answer in the user's language. Read [chart data and troubleshooting](references/chart-data.md). Use [the all-in template](assets/all-in-price.yaml) for an NL import-price graph; adapt it only after confirming the requested price basis.

1. Identify market (NL/BE), installed version, desired basis (market/import all-in/export) and unit (EUR/kWh or ct/kWh). Use existing information. Do not offer NL all-in/export prices for BE. Keep a BE answer within EnerPrice wholesale support; do not propose reconstructing unsupported Belgian all-in charges in the EnerPrice template.
2. Ask for the actual EnerPrice price sensor ID and relevant attributes if unavailable. Otherwise give a clearly marked placeholder and explain how to replace it. Never claim access to the user's HA or assume example IDs exist.
3. Confirm ApexCharts Card is separately installed as a frontend/dashboard resource. Explain that the EnerPrice HACS integration and the custom card are different downloads.
4. Choose the matching `{time, price}` array. For NL all-in use combined `all_in_prices`, which already includes available tomorrow prices. Do not append tomorrow twice or apply VAT/tax/fees again. For market use `prices`; for export use `sell_prices_today` and `sell_prices_tomorrow`.
5. Convert EUR/kWh to ct/kWh exactly once (×100) and label the series accordingly. Use parsed ISO timestamps with their offsets; do not construct timestamps from array indexes or assume 24/96 samples on a DST day. Keep zero/negative prices; omit invalid/missing values rather than drawing zero.
6. Return a complete card YAML, list replaced/unresolved entity IDs, then give a brief manual verification step. Never overwrite a dashboard, add resources, execute an action or switch devices.

Missing tomorrow is normal before publication. Show only published intervals and do not invent forecast prices. Check source attributes before suggesting a reinstall; core price arrays do not need Extended Attributes in the baseline. Fetch the matching tagged EnerPrice docs and ApexCharts primary documentation for version-dependent options when online; otherwise identify the bundled v2.7.6 baseline and any unverified card-version assumption.
