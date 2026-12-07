# Frank Energie and NextEnergy / instellen

In **Instellingen → Apparaten en diensten → EnerPrice → Configureren** kies je **Frank Energie** of **NextEnergy**. Vul vervolgens je eigen maandkosten voor stroom (inclusief btw), inkoopvergoeding, verkoopvergoeding en alle btw-keuzes in. Controleer het contract of de leveranciersapp en bevestig de gegevens. Er zijn geen standaardbedragen: openbare aanbiedingen en bestaande contracten verschillen. Bestaande installaties veranderen niet vanzelf van leverancier.

Een positieve verkoopvergoeding wordt afgetrokken van de marktprijs. Een vaste extra vergoeding voer je negatief in: een opslag van € 0,0182/kWh wordt dus **-0,0182**. Kies apart of de vergoeding inclusief btw is. Het vinkje voor btw over de exportmarktprijs geldt voor de periode vóór 2027; vanaf 2027 wordt de marktcomponent zonder btw geraamd. Maandkosten zijn metadata en worden niet als vaste opslag per kWh verdeeld.

Automatisch gebruikt uurprijzen. Frank biedt ook kwartiercontracten: selecteer dan expliciet **kwartierprijzen** in het eerste scherm, passend bij je contract. NextEnergy beschrijft momenteel een uurprijs als gemiddelde van vier marktkwartieren.

## Optionele NextEnergy Zonnebonus (volgende release)

Er is een afzonderlijke, standaard uitgeschakelde optie voor de 50% Zonnebonus, uitsluitend met bevestigde zonnepanelengeschiktheid en resterende contractjaarruimte. Zie [instellen, tijdvenster en jaarlimieten](nextenergy-solar-bonus.md). Deze optie is nog niet beschikbaar in 2.7.5.

## Calculation scope

Both suppliers have named choices with customer-confirmed contract inputs. The tariff registry cannot replace these amounts, including inside the isolated Daily Advisor worker. They do not require a supplier login or a jeroen.nl account.

- Imports: market price including VAT + configured energy tax + confirmed purchase fee including VAT.
- Frank export: market component minus confirmed selling fee; a negative fee adds a credit. The export market component excludes VAT from 2027. This is the base estimate: no conditional Smart Feed-in bonus or unconfirmed supplier-specific 2027 minimum formula is inferred.
- NextEnergy base export from 1 January 2027 through 31 December 2029: `max(market - selling_fee, 0.5 * (market + import_fee_excluding_VAT))`. The final tariff, including the selling fee, cannot fall below the minimum: the supplier reduces that fee when necessary. This assumes both your supply and export agreements are with NextEnergy. The market component excludes VAT. From 2030 the interval minimum expires. Before 2027 the confirmed market-VAT choice applies.

These are interval estimates. Annual saldering, monthly settlement/zero floors, battery trading and automatic personal contract-year cap accounting are excluded. The optional NextEnergy marginal solar-bonus estimate is described above; other conditional bonuses are excluded. Negative interval estimates stay negative; a monthly zero floor must not be applied independently to every interval. Check your contract if you need invoice reconciliation or a different contract variant.

## Sources checked on 4 December 2026

- [Frank's own comparison](https://www.frankenergie.nl/nl/dynamisch-energiecontract/dynamisch-energiecontract-vergelijken) publishes purchase and export credits of € 0.0182/kWh and € 7.25/month, in a table dated April 2026. These are references, not defaults guaranteed for every customer.
- [Frank's export explanation](https://www.frankenergie.nl/nl/kennisbank/zonnepanelen/terugleververgoeding) describes the positive credit, optional smart bonus and end of export VAT in 2027. [The later October explanation](https://www.frankenergie.nl/nl/kennisbank/dynamisch-energiecontract/dynamisch-energie-contract-terugleveren) points customers to their own contract and app; it does not establish a universal interval formula for all 2027 contracts.
- [NextEnergy's current price explanation](https://www.nextenergy.nl/actuele-energieprijzen) explains hourly settlement and contract-dependent fees. [Its comparison page](https://www.nextenergy.nl/dynamisch-energiecontracten-vergelijken) still gives € 5.99/month and a rounded € 0.021/kWh, while [jeroen.nl](https://jeroen.nl/dynamische-energie/aanbieders/next-energy) gives € 7.99/month and € 0.0219/kWh. Neither is silently used as a customer's contract.
- [NextEnergy's 2027 notice](https://www.nextenergy.nl/2027) describes the interval minimum through 2029 and a separate monthly zero floor. Its fixed charges change for some customers; solar bonuses become capped and exclude battery/V2G/wind contracts. [Product conditions dated 30 November 2026](https://cdn.prod.website-files.com/63ff1dfc0c5b730bcd39d3fd/6b0d514ef7120be244cc7633_NE-Aanvullende-Voorwaarden-per-Energieproduct-2026-11-30.pdf), section 8.4c, page 11, explicitly reduce the selling fee to satisfy the minimum. Section 8.4d defines the separate export-volume-weighted monthly zero floor. The interval minimum is therefore applied **after** the selling fee, unlike the existing Powerpeers formula.

See also the [comparison of all 35 supplier names](supplier-coverage-2026-12-04.md). No other supplier's fees are changed by this addition.
