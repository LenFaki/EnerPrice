# Zonneprognose en versheid / Forecast freshness

Fix in voorbereiding voor de volgende patch; nog niet aanwezig in v2.7.7.

## Nederlands

EnerPrice 2.7.7 en eerder gebruiken `last_updated` om de ouderdom van een Forecast.Solar-dagtotaal te beoordelen. Home Assistant wijzigt dat tijdstip alleen wanneer de waarde of attributen veranderen. Een bron kan dezelfde prognose opnieuw rapporteren zonder dat `last_updated` opschuift; `last_reported` wordt dan wel vernieuwd.

Voorbeeld uit de melding: 1,5 kWh voor vandaag en 1,955 kWh voor morgen waren om 11:15:02 voor het laatst gewijzigd en om 13:15:02 opnieuw gerapporteerd. De EnerPrice-controle om 13:15:03 zag de waarden ten onrechte als meer dan twee uur oud. De bronwaarden waren beschikbaar; daarom hoefde er geen Forecast.Solar-foutmelding in het logboek te staan.

De correctie gebruikt `last_reported` voor de ouderdom. Alleen als dat veld ontbreekt, wordt voor compatibiliteit `last_updated` gebruikt. Een aanwezig maar ongeldig rapportagetijdstip wordt niet stilzwijgend vervangen. Dezelfde controle geldt voor dagtotalen en het uitlezen van de lokale `forecast_solar.get_forecast`-reeks.

De bestaande grenzen blijven gelden:

- Meer dan twee uur zonder rapportage, een toekomstig tijdstip of een ontbrekende tijdzone wordt afgekeurd.
- Ontbrekende, herstelde, onbeschikbare, negatieve of ongeldige prognoses worden geen nulwaarden.
- `last_updated` moet nog steeds bij de huidige Nederlandse kalenderdag horen. Een verse rapportage alleen bewijst niet dat een gisteren gelabeld relatief dagtotaal voor vandaag is herberekend; dat blijft `date_rollover_pending`.
- Alleen complete geconfigureerde installaties worden als gecombineerd dagtotaal getoond. Het ontbreken van een installatie wordt geen gedeeltelijke opbrengst.
- De ouderdom en datumgrens van de lokale reeks blijven gecontroleerd. De cache opnieuw uitlezen vernieuwt de bronrapportage niet.

De diagnostiek benoemt de nieuwe basis als `entity_last_reported_with_legacy_fallback_not_api_verification`. Dit is **geen bewijs van een nieuwe Forecast.Solar-API-opvraag**. Een rapportage betekent dat Home Assistant de entiteitsstatus opnieuw heeft geschreven. EnerPrice forceert geen extra API-opvragen. De bestaande klokcontrole herbeoordeelt dagtotalen op kwartiergrenzen; de lokale reeks wordt volgens het bestaande 30-minutenschema gelezen. Bij een gelijkblijvende rapportage is herstel daarom niet per se onmiddellijk in alle kaarten zichtbaar.

### Diagnose

Bekijk **EnerPrice Datakwaliteit zonneprognose**: `issues`, `days`, `series_status` en `freshness_basis`. Controleer bij de oorspronkelijke Forecast.Solar-entiteiten de waarde, `last_updated` en `last_reported`. De bronentiteiten horen bij Forecast.Solar, niet bij EnerPrice. Een `stale`-melding kan zowel een werkelijk oude bron als de fout in de oude controle betekenen. Een recent rapport met een ouder, maar vandaag gedateerd wijzigingstijdstip onderscheidt deze gevallen.

## English

Prepared for the next patch, not included in v2.7.7. Use Forecast.Solar state `last_reported` to assess the two-hour forecast age, with `last_updated` fallback only when the report attribute is absent. This prevents a recently repeated, unchanged daily estimate from being marked stale or blocking the local forecast-series read. Summaries and series fetching use the same validation.

Retain current-date `last_updated` protection for relative today/tomorrow values, invalid/restored/unavailable input rejection, complete-installation aggregation and existing series-age checks. A same-value report is evidence of a local state write, not proof of an upstream successful fetch; no extra API requests or schedule changes are introduced. Existing quarter-hour clock checks can recover daily summaries without a `state_changed` event. The normal 30-minute series read remains unchanged. If a valid report is unavailable or stops, forecasts remain unknown rather than becoming zero.

## Primary references

- [HA state object: changed, updated and reported timestamps](https://www.home-assistant.io/docs/configuration/state_object/)
- [HA same-value state report semantics](https://developers.home-assistant.io/blog/2024/03/20/state_reported_timestamp/)
- [Forecast.Solar local response action](https://www.home-assistant.io/actions/forecast_solar.get_forecast/)
