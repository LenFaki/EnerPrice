# Sensor roles and units

Baseline: EnerPrice v2.7.6, checked on 8 December 2026. Names below are semantic roles/code keys, not guaranteed entity IDs.

## Minimum inputs by goal

| Goal | Minimum | Optional context |
| --- | --- | --- |
| NL price display | Configured EnerPrice source and supplier/tax/VAT settings | None of P1/solar/gas required |
| BE price display/planning | Configured BE/EUR wholesale source | No NL all-in or financial advice |
| NL grid-only Daily Energy Advice | Enable Daily Energy Advisor, appliance power in W, runtime in minutes, published prices covering the window | Solar scenario can be added later |
| NL heat-source comparison | Configured electricity price, gas price in EUR/m³, appropriate efficiencies and gas energy content | P1/solar context for electrical coverage |
| NL Daily solar scenario | Appliance power/runtime, Forecast.Solar time series, current P1/grid W and solar-production W, valid export prices | Separate conditional scenario, not the primary grid-only window |
| Forecast versus actual energy | Valid cumulative import, export and solar-energy counters in Wh/kWh | Requires complete boundaries/data; not measured financial savings |

## Outputs to find on the EnerPrice integration page

- `current_market_price`: wholesale EUR/kWh; excludes supplier fees, taxes and VAT.
- `current_all_in_price`: NL import estimate with configured fees/tax/VAT.
- `current_sell_price`: NL export estimate subject to supplier rules; not the import all-in price.
- `price_advisor`: price-only advice, no P1/gas/solar requirement.
- `smart_energy_advisor`: persistent contextual advisor when optional Smart Setup is enabled.
- `daily_energy_advice`, `best_consumption_window`: outputs from optional Daily Energy Advisor.
- `current_provider`, `last_successful_update` and tomorrow availability: helpful availability diagnostics. Tomorrow not published is not a zero price.

Some advanced entities are disabled by default; enabling a feature and enabling an entity are separate things. Do not assume every integration entry has every output. BE excludes NL all-in/export and financial Smart/Daily features.

## Input semantics

- P1/grid **power** in W: positive = import, negative = export. Inspect the supplied sensor's actual convention; do not assume it. A cumulative kWh sensor is not interchangeable.
- Current solar **power** in W: combine inverter power readings if needed. Do not sum energy counters to obtain power. Avoid duplicating an existing total with individual inverters.
- Daily Advisor baseline load uses solar power + signed grid power. Both readings must be no more than five minutes old and no more than five minutes apart. Unknown/stale data does not become zero.
- Smart Advisor can use measured export as surplus. If only production is available it explicitly labels `solar_production_fallback`, which is not measured net surplus. Without either input, surplus stays unknown.
- Forecast.Solar: daily totals alone may not supply the required interval forecast. Do not promise that any sensor with 'forecast' in its name works.
- Gas **price** in EUR/m³ is distinct from m³/h gas flow or m³ consumption.
- Appliance power in W and runtime in minutes: 2800 W × 60 minutes ≈ 2.8 kWh. This estimate does not model thermostatic cycling.
- Cumulative energy counters in Wh/kWh must not reset daily. Missing boundaries or resets invalidate the comparison; they are not zero usage.

## Daily solar diagnostics

Read `solar_scenario_available` and relevant reasons such as `power_measurements_not_synchronized`, `solar_forecast_series_unavailable`, `export_price_missing`, `solar_forecast_interval_incomplete`, `no_eligible_solar_window` or `flexible_load_power_missing`. Keep primary `best_window` as `grid_only`; a separate advice entry with `model: solar_scenario` represents a conditional solar alternative.

## Sources

- [Releases: choose the installed version](https://github.com/LenFaki/EnerPrice/releases)
- [EN guide: inputs and diagnostics](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/enerprice-v2-6-user-guide.md)
- [NL guide](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/enerprice-v2-6-gebruikershandleiding.md)
- [Smart Setup and grid sign convention](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/dashboard-recipes.md)
- [Belgian limitations](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/docs/belgium-support-plan.md)
- [Price sensor keys and attributes](https://github.com/LenFaki/EnerPrice/blob/v2.7.6/custom_components/nl_day_ahead_prices/sensor.py)
