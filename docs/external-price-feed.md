# All-inprijzen voor externe integraties / External all-in price feed

Beschikbaar vanaf **EnerPrice v2.7.9**.

## Nederlands

EnerPrice heeft vanaf v2.7.9 een aparte sensor **All-inprijs voor externe integraties**. Die levert de ingestelde Nederlandse afnameprijs in EUR/kWh, met dagreeksen onder `prices_today` en `prices_tomorrow`. Hiermee kan bijvoorbeeld Omnibattery het ENTSO-E-sensorformaat lezen zonder dat je een templatehelper bouwt.

### Wat levert de sensor?

| Onderdeel | Betekenis |
| --- | --- |
| Status | Huidige all-in afnameprijs, EUR/kWh |
| `prices_today` | Volledige gepubliceerde all-in afnameprijzen voor vandaag |
| `prices_tomorrow` | Volledige gepubliceerde all-in afnameprijzen voor morgen; anders `[]` |
| `price_basis` | `import_all_in` |
| `taxes_and_supplier_fees_included` | `true`: de ingestelde btw, energiebelasting en kWh-inkoopvergoeding zitten al in de reeks |
| `price_resolution` | Effectieve uur-/kwartierresolutie uit EnerPrice |
| `provider`, `fallback_used`, `cache_used` | Herkomst en eventueel bruikbare cache/fallback |
| `last_successful_update`, `data_completeness` | Laatste geslaagde prijsopvraag en volledigheid van de aangeboden dagreeksen |
| `price_feed_date`, `source_data_completeness` | Nederlandse datum van de feed en afzonderlijke bron-/cachevolledigheid |

De sensor deelt de bestaande all-inberekening en coordinatorcache. Er komen geen extra API-opvragen bij. Vaste maandbedragen, netbeheerkosten en een volledige jaarafrekening worden niet alsnog over kWh verdeeld. Controleer leveranciersbedragen, btw-keuzes en uur-/kwartierafrekening tegen je eigen contract.

Dit is een **afnameprijs**, geen terugleverprijs. De bestaande gewone prijssensoren blijven onder `prices_today`/`prices_tomorrow` kale marktprijzen aanbieden, ook als hun status zelf een all-inprijs is. Hun `all_in_prices_today`/`all_in_prices_tomorrow` blijven ongewijzigd. Bestaande dashboards krijgen dus geen andere betekenis.

### 1. Vind de nieuwe EnerPrice-entiteit

1. Werk EnerPrice bij naar een release die deze functie bevat en herstart Home Assistant.
2. Open **Instellingen → Apparaten en diensten → EnerPrice → jouw NL-configuratie → Entiteiten**.
3. Zoek **All-inprijs voor externe integraties**. Deze staat standaard aan bij Nederlandse configuraties; Smart Setup en Extended Attributes zijn hiervoor niet nodig.
4. Noteer de werkelijke entiteits-ID. Bijvoorbeeld `sensor.nl_day_ahead_prices_external_all_in_price`; de ID kan vertaald, hernoemd of met een apparaatnaam voorafgegaan zijn. Gebruik bij meerdere EnerPrice-configuraties de entiteit van het juiste contract.
5. Bekijk bij **Hulpmiddelen/Ontwikkelaarstools → Statussen** de status en attributen. Vergelijk de huidige waarde met **Huidige all-inprijs** van dezelfde EnerPrice-configuratie.

Vereenvoudigd voorbeeld van het formaat; dit is geen handmatig in te voeren configuratie:

```yaml
# Status: 0.2952
# Eenheid: EUR/kWh
price_basis: import_all_in
taxes_and_supplier_fees_included: true
prices_today:
  - time: '2026-12-08T00:00:00+01:00'
    price: 0.2952
prices_tomorrow: []
```

De echte reeksen bevatten de beschikbare uur- of kwartierintervallen met tijdzone. Nul- en negatieve prijzen blijven geldig. Een onvolledige vandaagreeks maakt de feed onbeschikbaar; een onvolledige morgenreeks wordt nog niet aangeboden. De dagselectie volgt de werkelijke intervaldatums, ook direct na middernacht vóór de volgende API-update. Ontbrekende morgenprijzen worden niet gedupliceerd of als nul ingevuld. Er is geen vast aantal van 48/192 waarden gegarandeerd: publicatie, resolutie en zomer-/wintertijd bepalen de aantallen.

### 2. Kies de sensor in Omnibattery

De benamingen hieronder volgen de geraadpleegde Omnibattery-broncode; oudere versies kunnen andere schermen tonen. Gebruik een versie met het ENTSO-E-formaat voor `prices_today`/`prices_tomorrow`.

1. Open de configuratie/opties van je bestaande **Omnibattery**-systeem.
2. Kies bij **Predictive Charging** de modus **Dynamic Pricing (cheapest hours)**.
3. Kies bij **Price integration**: **ENTSO-e (Transparency Platform)**.
4. Kies op het volgende scherm bij **Electricity price sensor** de nieuwe EnerPrice-entiteit uit stap 1.
5. Sla de configuratie op en controleer Omnibattery's prijsdiagnostiek en geplande intervallen.

De keuze **ENTSO-e** beschrijft hier het **sensorformaat**. EnerPrice blijft zijn eigen ingestelde bronnen gebruiken; hiermee activeer je geen ENTSO-E-account of -API-token. Gebruik dus niet de Nord Pool-keuze alleen omdat EnerPrice toevallig Nord Pool als bron meldt: die keuze verwacht een ander sensor-/servicecontract.

De prijzen zijn al EUR/kWh en inclusief de ingestelde kWh-opslagen en belastingen. Vermenigvuldig niet met 100 en voeg btw of toeslagen niet opnieuw toe. Bij 0,2952 EUR/kWh hoort 29,52 ct/kWh, niet 29,52 EUR/kWh.

**Teruglevering:** wijs deze importentiteit niet aan als export-/terugleverbron. Omnibattery kan bij een lege exportbron afnameprijzen als exportwaarde gebruiken. Dat is geen door EnerPrice bevestigde contractregel en kan onjuist zijn wanneer jouw terugleververgoeding afwijkt. Configureer daarvoor in Omnibattery een passende afzonderlijke exportbron en raadpleeg de sectie over de externe terugleverfeed hieronder.

### Controle en probleemoplossing

- **Sensor ontbreekt:** controleer de geïnstalleerde release en NL-modus. De functie vereist v2.7.9 of nieuwer en wordt niet voor BE aangemaakt. België ondersteunt in EnerPrice alleen marktprijzen; er wordt geen Belgische all-inprijs verzonnen.
- **Omnibattery weigert de bron:** controleer ENTSO-E als formaat en een niet-lege lijst `prices_today` op de juiste nieuwe entiteit. Een huidige prijsstatus alleen is niet voldoende.
- **Verkeerde prijs:** vergelijk met de gewone all-inprijs van hetzelfde EnerPrice-contract. Controleer of je niet de oude marktprijsattributen hebt geselecteerd of btw/opslagen dubbel toepast.
- **Morgen ontbreekt:** `prices_tomorrow: []` is normaal totdat een volledige morgenreeks beschikbaar is. EnerPrice controleert vanaf 12:00 vaker zolang morgen ontbreekt, maar garandeert geen publicatie om 13:00 of directe herplanning in Omnibattery.
- **Niet beschikbaar:** bij ontbrekende actuele prijsdata, een onvolledige vandaagreeks of een mislukte update zonder bruikbare cache wordt de sensor onbeschikbaar en levert hij geen prijslijsten. Een datum-passende cache kan wel gebruikt worden en blijft herkenbaar via de cacheattributen.
- **Geen slotdiagnostiek:** benamingen kunnen per Omnibattery-versie verschillen; waar aanwezig toont `price_data_status` bijvoorbeeld `ok (N slots)`, `no_slots` of `sensor_unavailable`. Controleer ook de ingestelde plannings- en verversingsmomenten in Omnibattery.

### Zomer- en wintertijd

EnerPrice bewaart de tijdzone-offsets en levert 23, 24 of 25 uren per dag, of 92, 96 of 100 kwartieren. De Omnibattery-parser zet die tijdstippen om naar lokale tijd. Vóór de planning verwijdert `normalize_price_slots` dubbele intervallen en intervallen zonder duur tijdens de overgang naar wintertijd. Bij de overgang naar zomertijd verkort die functie het interval dat over het overgeslagen uur loopt.

De Omnibattery-maintainer controleerde de parser en normalisatie samen met de EnerPrice-feed voor een wintertijdnacht. Er bleven geen dubbele intervallen of intervallen zonder duur over. Aansturing van een fysieke batterij is niet getest.

## English

Available from EnerPrice v2.7.9. The new **All-in price for external integrations** sensor is enabled by default for NL entries. Its numeric state is the current import all-in price in EUR/kWh; `prices_today` and `prices_tomorrow` contain matching `{time, price}` arrays. Existing price sensors retain their market-price attribute semantics. Missing/incomplete tomorrow is `[]`; incomplete today or unavailable current data withholds the arrays. The day lists follow actual interval dates, including midnight before the next provider refresh. Valid cached fallback is labelled. No additional API calls are introduced.

After updating to a release containing this feature, find the actual entity ID on the EnerPrice integration page. In Omnibattery's predictive charging setup select **Dynamic Pricing (cheapest hours)** → **Price integration: ENTSO-e (Transparency Platform)**, then choose the new entity as **Electricity price sensor**. ENTSO-E is the data format, not a requirement to use that upstream provider. Do not select Nord Pool solely because EnerPrice currently uses Nord Pool internally.

Prices already include configured VAT, energy tax and per-kWh purchase fees. Do not apply them again or convert to cents when the consumer expects EUR/kWh. Fixed monthly/network costs and annual settlement are outside the per-kWh estimate. This is an import feed, not an export curve: configure a correct separate export source if import and export values differ. Omnibattery's fallback export valuation is not a supplier rule guaranteed by EnerPrice.

The feed is NL-only, independent of Extended Attributes, and preserves timezone offsets in hourly and quarter-hour intervals. Omnibattery converts those timestamps to local time and runs `normalize_price_slots` before planning. It removes duplicate and zero-duration slots during the autumn clock change and shortens the slot that spans the spring gap. The Omnibattery maintainer checked the parser and normalization together for an autumn clock change. Battery hardware was outside the scope of that check. Missing publication and consumer refresh/planning rules can delay tomorrow's use; a 13:00 publication time is not guaranteed.

## Source review / Broncontrole

Checked 8 December 2026 against Omnibattery main commit **d8f8da4ffab28ba5ec27a1a408d21032bfd1ae2a** (manifest 2.0.0). This identifies reviewed source, not a verified installed version for every user.

- [ENTSO-E price parser](https://github.com/ffunes/Omnibattery/blob/d8f8da4ffab28ba5ec27a1a408d21032bfd1ae2a/custom_components/omnibattery/pricing/calculations.py#L551)
- [Planner normalization](https://github.com/ffunes/Omnibattery/blob/d8f8da4ffab28ba5ec27a1a408d21032bfd1ae2a/custom_components/omnibattery/pricing/engine.py#L1794)
- [Maintainer’s autumn clock-change check](https://github.com/ffunes/Omnibattery/pull/1034#issuecomment-7584513287)
- [Price selection and validation flow](https://github.com/ffunes/Omnibattery/blob/d8f8da4ffab28ba5ec27a1a408d21032bfd1ae2a/custom_components/omnibattery/config_flow.py)
- [UI option labels and export default semantics](https://github.com/ffunes/Omnibattery/blob/d8f8da4ffab28ba5ec27a1a408d21032bfd1ae2a/custom_components/omnibattery/strings.json)

The actual pinned `parse_entsoe_prices` function was exercised locally with the generated feed: normal days yielded 48 hourly / 192 quarter-hour slots over two days with unchanged numeric all-in prices. The original DST probe exercised only the parser. The maintainer’s follow-up also covered the planner’s normalization step. Automated EnerPrice tests cover feed contracts, VAT, missing/failing data, cache invalidation and timezone-preserving output without fetching third-party code in CI.

## Terugleverprijs voor externe integraties / Export price for external integrations

Zoek in de entiteiten van je Nederlandse EnerPrice-configuratie naar **Terugleverprijs voor externe integraties**. Gebruik deze als afzonderlijke exportbron in een integratie die het `prices_today` / `prices_tomorrow`-formaat accepteert. De status en beide reeksen zijn in EUR/kWh en hebben `price_basis: export_net`. De feed volgt de ingestelde contractregels per interval, inclusief de toepasselijke btw en terugleverkosten per kWh. Een uitsluitend voor zonne-energie geldende bonus blijft buiten de feed, omdat de afnemer ook export uit een batterij kan plannen. De regels voor volledige dagen, tijdzones en onbeschikbaarheid zijn gelijk aan die van de afnamefeed.

Find **Export price for external integrations** under your Dutch EnerPrice entry. Select it as a separate export source in a consumer that accepts the `prices_today` / `prices_tomorrow` format. The state and both series use EUR/kWh and identify themselves with `price_basis: export_net`. Values apply the configured contract rules per interval, including applicable VAT and per-kWh export fees. The feed excludes solar-only bonuses because a consumer may schedule battery discharge. Completeness, time zones and availability follow the import feed rules.
