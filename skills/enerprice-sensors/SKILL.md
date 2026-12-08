---
name: enerprice-sensors
description: Explain which EnerPrice and external Home Assistant sensors are needed for electricity prices, grid-only planning, Smart/Daily advice or solar scenarios. Use for choosing P1/grid, solar, gas, forecast and cumulative-energy inputs or diagnosing unavailable advice, units and entity IDs without Home Assistant access.
---

# EnerPrice sensor selection

Answer in the user's language. Read [sensor roles and units](references/sensor-map.md).

1. Identify the requested outcome: display prices, plan a flexible appliance, compare heat sources, estimate a solar scenario, or track forecast versus actual energy. Establish NL/BE before financial advice; reuse details already supplied.
2. Start with the minimum inputs for that outcome. Separate EnerPrice output sensors from external inputs. Never require solar/gas/P1 for ordinary prices or grid-only advice.
3. Map each available input to its role, unit and sign convention. Require W for current power and EUR/m³ for gas. Distinguish current power, forecast energy and cumulative energy. Do not use daily-reset counters for cumulative tracking.
4. Use actual entity IDs the user supplies. If unknown, explain where to select them on the EnerPrice entry or inspect Developer tools → States. Treat `sensor.nl_day_ahead_prices_*` as examples, never guaranteed IDs; names may be translated, prefixed or renamed.
5. Diagnose missing advice from the observed state/attributes and the matching installed-release documentation. Separate an unavailable optional solar scenario from the ordinary grid-only recommendation. Never convert `unknown`, `unavailable` or missing measurements into zero.

For solar, check power freshness/synchronization and explain that production alone is not measured net surplus. Avoid multiplying benefits: self-used solar can forgo export revenue; a forecast is conditional. For heating, preserve appliance/manufacturer controls. EnerPrice produces advice and does not switch equipment.

Return a small role/unit/entity table, the minimum next setup steps and any material missing evidence. Read the linked release-specific sources when available, or state the bundled v2.7.6 baseline if offline. Do not invent a current tariff, a realized saving or a successful HA connection. Do not request credentials or perform live configuration changes.
