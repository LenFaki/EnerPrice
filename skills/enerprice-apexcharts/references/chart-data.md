# Chart data and troubleshooting

Baseline: EnerPrice v2.7.6, checked on 8 December 2026. The template is a starting point for the separate ApexCharts Card, not a native HA card and not a dashboard installed by EnerPrice.

## Arrays and units

| Requested basis | Array(s) | Scope |
| --- | --- | --- |
| Wholesale market | `prices` or `prices_today` + `prices_tomorrow` | NL/BE, EUR/kWh, excludes fees/tax/VAT |
| Import all-in | `all_in_prices` | NL only; combined today and available tomorrow; configured fees/tax/VAT already applied |
| Export/sell estimate | `sell_prices_today` + `sell_prices_tomorrow` | NL only; supplier export rules; not import all-in |

Each entry is `{time: ISO timestamp with offset, price: number in EUR/kWh}`. Do not read the sensor's scalar state as the entire forecast series. Any NL price sensor exposing the chosen array can supply the graph; use the actual attributes, not the name alone.

For ct/kWh multiply the already-calculated price by 100 and label ct/kWh. For EUR/kWh leave the number unchanged and label EUR/kWh. Do not add energy tax or VAT to an `all_in_prices` entry. Zero and negative numbers are valid. Missing/unavailable values are not zero.

Core market and all-in arrays are retained even with Extended Attributes disabled. If they are absent, inspect the actual entity, installed release, market, publication state and provider/cache diagnostics. Do not assume turning on Extended Attributes solves a wrong-entity or unavailable-price problem.

## Template use

Replace `sensor.your_enerprice_price` with an existing EnerPrice entity exposing `all_in_prices`; do not present the placeholder as a discovered ID. The template shows NL all-in ct/kWh. To switch units, change the multiplier and label together. Use a market array for BE.

`graph_span: 48h` is a display duration, not a claim that two local calendar days always total 48 hours across DST. Data generators should use each published timestamp and never synthesize or interpolate an absent price day.

A missing custom element usually points to the ApexCharts Card/resource rather than a missing EnerPrice integration. Check resource loading and the browser console if the user has them. A blank graph with a working card should be checked against the selected array and its unit/timestamps. A tomorrow-only gap may simply mean unpublished prices. State exactly what was verified, and which details the user still needs to check.

The built-in `nl_day_ahead_prices.generate_dashboard_yaml` action is an alternative for complete dashboards and resolves actual entity IDs via the registry. Ask for `config_entry_id` when multiple EnerPrice entries exist. Describe manual execution in Developer tools → Actions; do not imply this skill calls HA or applies the returned YAML.

## Sources

- [EnerPrice releases](https://github.com/LenFaki/EnerPrice/releases)
- [Attribute and ApexCharts examples](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/README.md#apexcharts-example)
- [Dashboard recipes](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/dashboard-recipes.md)
- [Generator action schema](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/custom_components/nl_day_ahead_prices/services.yaml)
- [ApexCharts Card official repository and configuration](https://github.com/RomRider/apexcharts-card)
