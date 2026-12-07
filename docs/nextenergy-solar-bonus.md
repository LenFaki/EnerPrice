# NextEnergy 50% Zonnebonus / solar bonus

This option is prepared for the next release; it is not included in 2.7.5. Existing configurations keep the base export estimate unless the user opts in.

## Instellen

Ga naar **Instellingen → Apparaten en diensten → EnerPrice → Configureren → NextEnergy**. Bevestig eerst de bedragen en btw-keuzes van je eigen contract. Daarna verschijnt **NextEnergy Zonnebonus**, met drie vinkjes:

1. Je eigen NextEnergy-contract heeft de 50% Zonnebonus en je wilt die in de raming meenemen.
2. Op de aansluiting staan alleen zonnepanelen: geen thuisbatterij, V2G of windturbine.
3. Je hebt gecontroleerd dat er nog bonusruimte is binnen je contractjaar.

Alle vinkjes staan standaard uit. Inschakelen vereist bevestiging van alle drie. Dit activeert **geen** contract of bonus bij NextEnergy; daarvoor geldt hun app/contract. Andere leveranciers krijgen de bonus niet en een leverancierswissel schakelt hem niet vanzelf opnieuw in.

## Rekenregel

De gewone, met je contract ingestelde basisvergoeding blijft intact. Daarbovenop komt **50% van de positieve kale EPEX-marktprijs** tussen **06:00 inclusief en 22:00 exclusief**, in `Europe/Amsterdam`. Er is geen bonus bij nul-/negatieve prijzen of buiten dit venster. De regel gebruikt het uur of kwartier van de prijsreeks, inclusief zomer-/wintertijd.

Bij een kale marktprijs van EUR 0,10/kWh, een basisvergoeding zonder btw of verkoopvergoeding en beschikbare bonusruimte is de indicatieve opbrengst dus **EUR 0,15/kWh**. Met persoonlijke verkoopvergoedingen of een andere btw-keuze voor de basis is het totaal niet simpelweg 150% van het complete tarief. De bonus wordt niet over kosten of belastingen berekend.

Vanaf 2027 blijft de eerder ondersteunde minimumregel voor de **basisvergoeding** afzonderlijk gelden. De Zonnebonus komt daarna bovenop die basis en wordt niet gebruikt om eerst aan het minimum te voldoen. Voorbeeld: marktprijs 0,01 en inkoopvergoeding exclusief btw 0,04 geven een minimum van 0,025; de bonus van 0,005 brengt de raming op 0,030 EUR/kWh.

De aangepaste terugleverprijs wordt gebruikt door de huidige terugleverprijssensor, de bestaande `sell_prices_today`/`sell_prices_tomorrow`-grafiekgegevens, diensten met een terugleverprijs en het zonne-advies in het afzonderlijke Dagelijkse-Energieadviseurproces. Afnameprijzen en andere leveranciers veranderen niet.

## Jaarlimieten en geschiktheid

Dit is een **marginale prijsraming zolang bonusruimte over is**, geen gegarandeerde jaaropbrengst of volledige jaarafrekening. EnerPrice meet het gebruikte contractjaarbudget niet en koppelt hier geen NextEnergy-account of meterboekhouding voor. Schakel de bonus uit zodra het plafond is bereikt of je recht vervalt. Zonder bevestigde ruimte/geschiktheid kan de optie niet ingeschakeld worden.

Volgens de [2027-wijzigingspagina](https://www.nextenergy.nl/2027) blijft tot eind 2026 het oude maximum van normaal **6.000 kWh per contractjaar** gelden. Vanaf 2027 geldt het eigen contractmaximum, normaal **EUR 75 per contractjaar**. Kortere perioden en een contractjaar dat over 1 januari 2027 loopt worden naar rato behandeld. Het maximum uit een individuele contractbevestiging gaat voor. De optie voert deze jaarboekhouding of verdeling over meerdere toekomstige plannen niet automatisch uit.

Deze implementatie beperkt zich tot aansluitingen met alleen zonnepanelen. Zij probeert in 2026 geen directe PV-export van batterij-export op dezelfde aansluiting te onderscheiden. Vanaf 2027 vervalt volgens de nieuwe voorwaarden het bonusrecht bij een batterij/V2G/windturbine; de actuele voorwaarden van je leverancier blijven bepalend. Uitkeringen kunnen bovendien afhangen van een werkende meter en beschikbare meetdata.

## Zichtbaar in attributen

NextEnergy-prijssensoren tonen `nextenergy_solar_bonus_enabled`, `nextenergy_solar_bonus_budget_available`, de huidige bonuscomponent `nextenergy_solar_bonus_eur_kwh` en `nextenergy_solar_bonus_scope: marginal_estimate_annual_quota_not_metered`. Zo wordt de prijsraming niet gepresenteerd als gemeten bonusopbrengst. De flags worden ook in het leveranciersprofiel bewaard en meegestuurd naar het adviesproces.

## English

Choose NextEnergy and confirm your own fees, then explicitly enable the 50% solar bonus and confirm solar-only eligibility and available contract-year quota. Defaults are off. This estimates a **marginal export rate** while quota remains, not an annually capped invoice. Bare positive EPEX × 50% is added during 06:00–22:00 Netherlands time, after the base export price and any applicable minimum. Selling fees, taxes and the base minimum are not multiplied. Disable the option when the quota is exhausted or eligibility changes. Neither contract activation nor automatic annual quota tracking is provided.

## Sources checked on 7 December 2026

- [NextEnergy Zonnebonus](https://www.nextenergy.nl/zonnebonus): standard percentage, positive-price/time window, activation and the older kWh limit.
- [NextEnergy 2027](https://www.nextenergy.nl/2027): changed annual cap, prorating and eligibility. This dated notice takes precedence over older marketing text saying a home battery is compatible.
- [Product conditions dated 30 November 2026](https://cdn.prod.website-files.com/63ff1dfc0c5b730bcd39d3fd/6b0d514ef7120be244cc7633_NE-Aanvullende-Voorwaarden-per-Energieproduct-2026-11-30.pdf), sections 10.1–10.9 (pages 13–14): contract entitlement, EPEX basis, meter/data requirements, solar-only conditions, limits and a bonus component separate from the minimum.
