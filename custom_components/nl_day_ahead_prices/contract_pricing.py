"""Supplier contract inputs and documented interval-price rules.

No universal monthly fee is invented: setup requires the customer's contract
values and VAT treatment. This is an interval estimate, not a year/month bill.
"""

from dataclasses import replace
from datetime import date
from math import isfinite

from .const import (
    CONF_CUSTOM_MONTHLY_FEE_ELECTRICITY,
    CONF_CUSTOM_PURCHASE_FEE_ELECTRICITY,
    CONF_CUSTOM_PURCHASE_FEE_INCLUDES_VAT,
    CONF_CUSTOM_SELL_FEE_ELECTRICITY,
    CONF_CUSTOM_SELL_FEE_INCLUDES_VAT,
    CONF_CUSTOM_SELL_MARKET_PRICE_INCLUDES_VAT,
)
from .contract_catalog import CONTRACT_CATALOG, CONTRACT_SUPPLIERS
from .supplier_profiles import normalize_supplier_profile

POWERPEERS = "powerpeers"
CONF_SUPPLIER_CONTRACT_CONFIRMED = "supplier_contract_confirmed"
NEXTENERGY_SOLAR_BONUS_FLAGS = (
    "nextenergy_solar_bonus_enabled",
    "nextenergy_solar_bonus_solar_only",
    "nextenergy_solar_bonus_budget_available",
)
CONF_POWERPEERS_CONFIRMED = "powerpeers_contract_confirmed"
POWERPEERS_NUMBERS = (
    CONF_CUSTOM_MONTHLY_FEE_ELECTRICITY, CONF_CUSTOM_PURCHASE_FEE_ELECTRICITY,
    CONF_CUSTOM_SELL_FEE_ELECTRICITY,
)
POWERPEERS_FLAGS = (
    CONF_CUSTOM_PURCHASE_FEE_INCLUDES_VAT, CONF_CUSTOM_SELL_FEE_INCLUDES_VAT,
    CONF_CUSTOM_SELL_MARKET_PRICE_INCLUDES_VAT,
)


def validate_supplier_contract(options):
    """Require customer amounts where public offers differ by contract."""
    if options.get("selected_supplier") not in CONTRACT_SUPPLIERS:
        raise ValueError("Unknown contract supplier")
    if options.get(CONF_SUPPLIER_CONTRACT_CONFIRMED) is not True:
        raise ValueError("Confirm your supplier contract settings")
    for key in POWERPEERS_NUMBERS:
        value = options.get(key)
        minimum = -5 if key == CONF_CUSTOM_SELL_FEE_ELECTRICITY else 0
        if type(value) not in (int, float) or not isfinite(value) or value < minimum:
            raise ValueError(f"Invalid contract setting: {key}")
    if any(type(options.get(key)) is not bool for key in POWERPEERS_FLAGS):
        raise ValueError("Confirm your contract VAT treatment")
    if options.get("selected_supplier") == "nextenergy":
        validate_nextenergy_solar_bonus(options)


def validate_nextenergy_solar_bonus(options):
    """Bonus is opt-in and needs confirmed eligibility and remaining quota."""
    if any(type(options.get(key, False)) is not bool for key in NEXTENERGY_SOLAR_BONUS_FLAGS):
        raise ValueError("Invalid NextEnergy solar bonus setting")
    if options.get(NEXTENERGY_SOLAR_BONUS_FLAGS[0], False) and not all(
        options.get(key, False) for key in NEXTENERGY_SOLAR_BONUS_FLAGS[1:]
    ):
        raise ValueError("Confirm solar-only eligibility and available contract-year bonus quota")


def supplier_contract_profile(options):
    """Keep confirmed customer terms separate from registry defaults."""
    validate_supplier_contract(options)
    key = options["selected_supplier"]
    profile = normalize_supplier_profile({
        "name": CONTRACT_SUPPLIERS[key],
        "purchase_fee_import": options[CONF_CUSTOM_PURCHASE_FEE_ELECTRICITY],
        "purchase_fee_includes_vat": options[CONF_CUSTOM_PURCHASE_FEE_INCLUDES_VAT],
        "purchase_fee_export": options[CONF_CUSTOM_SELL_FEE_ELECTRICITY],
        "sell_fee_includes_vat": options[CONF_CUSTOM_SELL_FEE_INCLUDES_VAT],
        "sell_market_price_includes_vat": options[CONF_CUSTOM_SELL_MARKET_PRICE_INCLUDES_VAT],
        "fixed_monthly_fee_electricity": options[CONF_CUSTOM_MONTHLY_FEE_ELECTRICITY],
        "price_resolution": CONTRACT_CATALOG[key].resolution,
        "supports_quarter_hour_prices": key == "frank_energie" or CONTRACT_CATALOG[key].resolution == "quarter_hour",
        "source_url": CONTRACT_CATALOG[key].source_url,
        **{flag: key == "nextenergy" and options.get(flag, False) for flag in NEXTENERGY_SOLAR_BONUS_FLAGS},
        "notes": "Customer-confirmed base interval estimate. Export fee is subtracted; a negative fee adds a credit. Except the explicitly enabled NextEnergy marginal solar bonus, no conditional bonuses, battery settlement, annual netting, monthly minimum or zero floor are included. Only NextEnergy applies its documented 2027–2029 interval minimum here; other supplier-specific minimum formulas are not inferred. From 2027 the export market component excludes VAT. Public source explains the product, not verification of the customer's amounts.",
    }, key)
    return replace(profile, registry_source="custom", source_type="manual")


def supplier_contract_export_price(market_price, profile, vat, day, *, include_fee=True):
    """NextEnergy documents the interval minimum; Frank's bonus is conditional."""
    from .calculations import calculate_sell_market_price, calculate_supplier_export_fee, calculate_supplier_fee

    price = calculate_sell_market_price(market_price, profile, vat) if day < date(2027, 1, 1) else market_price
    price -= calculate_supplier_export_fee(profile, vat) if include_fee else 0
    if profile.key == "nextenergy" and date(2027, 1, 1) <= day < date(2030, 1, 1):
        # Product conditions 2026-11-30, 8.4c: reduce the selling fee itself
        # when needed. The fee must not push the final tariff below the floor.
        import_fee_ex_vat = calculate_supplier_fee(profile, vat) / (1 + vat)
        price = max(price, .5 * (market_price + import_fee_ex_vat))
    return price


def validate_powerpeers(options):
    if options.get(CONF_POWERPEERS_CONFIRMED) is not True:
        raise ValueError("Confirm your Powerpeers contract settings")
    for key in POWERPEERS_NUMBERS:
        value = options.get(key)
        if type(value) not in (int, float) or not isfinite(value) or value < 0:
            raise ValueError(f"Invalid Powerpeers contract setting: {key}")
    if any(type(options.get(key)) is not bool for key in POWERPEERS_FLAGS):
        raise ValueError("Confirm the Powerpeers contract VAT treatment")


def powerpeers_profile(options):
    validate_powerpeers(options)
    profile = normalize_supplier_profile({
        "name": "Powerpeers (contract)",
        "purchase_fee_import": options[CONF_CUSTOM_PURCHASE_FEE_ELECTRICITY],
        "purchase_fee_includes_vat": options[CONF_CUSTOM_PURCHASE_FEE_INCLUDES_VAT],
        "purchase_fee_export": options[CONF_CUSTOM_SELL_FEE_ELECTRICITY],
        "sell_fee_includes_vat": options[CONF_CUSTOM_SELL_FEE_INCLUDES_VAT],
        "sell_market_price_includes_vat": options[CONF_CUSTOM_SELL_MARKET_PRICE_INCLUDES_VAT],
        "fixed_monthly_fee_electricity": options[CONF_CUSTOM_MONTHLY_FEE_ELECTRICITY],
        "price_resolution": "quarter_hour",
        "notes": "Customer-confirmed contract. Interval estimate; annual saldering and monthly zero floor are not a bill. From 2027 export excludes VAT and uses the documented 2027–2029 minimum before the selling fee.",
    }, POWERPEERS)
    # Prevent bundled/remote defaults replacing explicitly confirmed terms.
    return replace(profile, registry_source="custom", source_type="manual")


def powerpeers_export_price(market_price, profile, vat, day, *, include_fee=True):
    """Apply the 2027–2029 per-interval minimum, then the selling fee.

    Contract section 10.3: max(EPEX, 50% * (EPEX + import fee)), excluding VAT.
    Monthly settlement floors and annual volume netting need consumption history
    and are deliberately not presented as realized interval revenue.
    """
    from .calculations import calculate_supplier_export_fee, calculate_supplier_fee

    if day < date(2027, 1, 1):
        price = market_price * (1 + vat) if profile.sell_market_price_includes_vat else market_price
    elif day < date(2030, 1, 1):
        import_fee_ex_vat = calculate_supplier_fee(profile, vat) / (1 + vat)
        price = max(market_price, .5 * (market_price + import_fee_ex_vat))
    else:
        price = market_price
    return price - (calculate_supplier_export_fee(profile, vat) if include_fee else 0)


def zonneplan_export_price(market_price, profile, vat, day, *, include_fee=True):
    """Estimate the unbonused export component with the 2027–2029 minimum.

    Source: Zonneplan's product-conditions notice of 30 November 2026. Bonuses
    depend on daylight, origin and annual volume; no unconditional bonus or
    monthly zero floor is invented. These remain interval estimates.
    """
    from .calculations import calculate_sell_market_price, calculate_supplier_export_fee, calculate_supplier_fee

    if day < date(2027, 1, 1):
        price = calculate_sell_market_price(market_price, profile, vat)
    else:
        price = market_price
        if day < date(2030, 1, 1):
            import_fee_ex_vat = calculate_supplier_fee(profile, vat) / (1 + vat)
            price = max(price, .5 * (market_price + import_fee_ex_vat))
    return price - (calculate_supplier_export_fee(profile, vat) if include_fee else 0)
