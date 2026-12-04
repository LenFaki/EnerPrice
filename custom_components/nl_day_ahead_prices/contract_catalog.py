"""Named customer-contract choices and reviewed default settlement intervals.

No universal fees are implied. The 15 additional choices were selected from
the previously missing brands using jeroen.nl's overall score > 6.5 on
2026-12-04; evidence and excluded candidates live in the coverage document.
Scores are a dated editorial selection, not a runtime dependency or ranking.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ContractSupplier:
    name: str
    resolution: str
    source_url: str


CONTRACT_CATALOG = {
    "frank_energie": ContractSupplier("Frank Energie", "hourly", "https://www.frankenergie.nl/nl/dynamisch-energiecontract/dynamisch-energiecontract-vergelijken"),
    "nextenergy": ContractSupplier("NextEnergy", "hourly", "https://www.nextenergy.nl/2027"),
    "budget_energie": ContractSupplier("BudgetEnergie", "hourly", "https://www.budgetthuis.nl/energie/klantenservice/dynamische-tarieven"),
    "coolblue_energie": ContractSupplier("Coolblue Energie", "quarter_hour", "https://www.coolblue.nl/energiecontracten/dynamische-energie"),
    "delta_energie": ContractSupplier("Delta Energie", "hourly", "https://www.deltaenergie.nl/stroom-gas/dynamisch-energiecontract/actuele-prijzen/"),
    "energiedirect": ContractSupplier("Energiedirect", "hourly", "https://www.energiedirect.nl/energie/energiecontract/dynamisch"),
    "energiek": ContractSupplier("Energiek", "quarter_hour", "https://www.energiek.nl/klantenservice/energiekosten-rekenvoorbeeld"),
    "engie": ContractSupplier("ENGIE", "hourly", "https://www.engie.nl/energie/dynamisch-energiecontract"),
    "essent": ContractSupplier("Essent", "hourly", "https://www.essent.nl/-/media/essent/documenten/productvoorwaarden/202601_essent_productvoorwaarden_dynamisch.pdf"),
    "groenpand": ContractSupplier("GroenPand", "hourly", "https://www.groenpand.nl/groene-stroom-en-gas/dynamisch-contract"),
    "hegg_energy": ContractSupplier("Hegg Energy", "quarter_hour", "https://hegg.energy/dynamisch-energiecontract"),
    "innova_energie": ContractSupplier("Innova Energie", "hourly", "https://www.innovaenergie.nl/veelgestelde-vragen/contract/dynamic-pricing/hoe-werkt-salderen-met-dynamische-prijzen/"),
    "noord_energie": ContractSupplier("Noord Energie", "quarter_hour", "https://noordenergie.nl/marktprijzen"),
    "oxxio": ContractSupplier("Oxxio", "hourly", "https://www.oxxio.nl/klantenservice/terugleververgoeding/"),
    "quatt_energy": ContractSupplier("Quatt Energy", "quarter_hour", "https://support.quatt.io/nl/articles/12165656-hoe-werkt-de-prijsopbouw"),
    "samenom": ContractSupplier("SamenOm", "quarter_hour", "https://www.samenom.nl/dynamische-overeenkomst/"),
    "sunergy": ContractSupplier("Sunergy", "quarter_hour", "https://sunergy.nl/dynamische-energie"),
}

CONTRACT_SUPPLIERS = {key: supplier.name for key, supplier in CONTRACT_CATALOG.items()}
