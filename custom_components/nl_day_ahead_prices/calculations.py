"""Price calculations for EnerPrice."""

from __future__ import annotations

from datetime import date
from typing import Any

from .contract_pricing import (
    CONTRACT_SUPPLIERS,
    POWERPEERS,
    powerpeers_export_price,
    supplier_contract_export_price,
    zonneplan_export_price,
)
from .models import PriceEntry
from .supplier_profiles import SupplierProfile
from .supplier_profiles import normalize_supplier_profile as _normalize_supplier_profile
from .supplier_registry import MARKET_TIMEZONE, get_supplier_tariff, market_date


def all_in_entries_for_supplier(
    prices: list[PriceEntry], energy_tax: float, supplier_profile: SupplierProfile, vat: float,
    *, tariffs_by_date: dict[date, SupplierProfile] | None = None,
) -> list[PriceEntry]:
    """Use the applicable local-date tariff; keep custom overrides constant."""
    profiles_by_date: dict[date, SupplierProfile] = {}
    entries = []
    custom = supplier_profile.key == "custom" or supplier_profile.registry_source == "custom"
    for item in prices:
        profile = supplier_profile
        if tariffs_by_date is not None:
            profile = tariffs_by_date[market_date(item.time)]
        elif not custom:
            day = market_date(item.time)
            if day not in profiles_by_date:
                profiles_by_date[day] = get_supplier_tariff(profile.key, day, mode=supplier_profile.tariff_registry_mode) or profile
            profile = profiles_by_date[day]
        entries.append(PriceEntry(item.time, calculate_all_in_price(item.price, energy_tax, profile, vat)))
    return entries


def build_all_in_price_attributes_for_supplier(
    prices: list[PriceEntry], energy_tax: float, supplier_profile: SupplierProfile, vat: float,
) -> list[dict[str, Any]]:
    """Preserve the public time/price schema with interval-date tariffs."""
    return [item.as_attribute() for item in all_in_entries_for_supplier(prices, energy_tax, supplier_profile, vat)]


def export_entries_for_supplier(
    prices: list[PriceEntry], supplier_profile: SupplierProfile, vat: float, *, include_fee: bool = True,
    tariffs_by_date: dict[date, SupplierProfile] | None = None, include_solar_bonus: bool = True,
) -> list[PriceEntry]:
    """Apply existing export-fee semantics at each interval's local tariff date."""
    profiles = {}
    result = []
    for item in prices:
        day = market_date(item.time)
        if day not in profiles:
            profiles[day] = supplier_profile
            if tariffs_by_date is not None:
                profiles[day] = tariffs_by_date[day]
            elif supplier_profile.key != "custom" and supplier_profile.registry_source != "custom":
                profiles[day] = get_supplier_tariff(supplier_profile.key, day, mode=supplier_profile.tariff_registry_mode) or supplier_profile
        if profiles[day].key in CONTRACT_SUPPLIERS:
            price = supplier_contract_export_price(item.price, profiles[day], vat, day, include_fee=include_fee)
        elif profiles[day].key == POWERPEERS:
            price = powerpeers_export_price(item.price, profiles[day], vat, day, include_fee=include_fee)
        elif profiles[day].key == "zonneplan" and day >= date(2027, 1, 1):
            price = zonneplan_export_price(item.price, profiles[day], vat, day, include_fee=include_fee)
        elif include_fee:
            price = calculate_sell_price(item.price, profiles[day], vat)
        else:
            price = calculate_sell_market_price(item.price, profiles[day], vat)
        # Product conditions 10.2/10.3/10.9: add 50% of positive EPEX,
        # separately from selling fees and the 2027–2029 base-price minimum.
        if include_solar_bonus:
            price += nextenergy_solar_bonus(item.price, profiles[day], item.time)
        result.append(PriceEntry(item.time, price))
    return result


def nextenergy_solar_bonus(market_price, profile, timestamp):
    """Marginal bonus estimate while customer-confirmed annual quota remains.

    This does not allocate/settle the 2026 kWh or 2027 monetary annual cap.
    No bonus is assumed for other contracts, non-solar exports or unknown quota.
    """
    if (profile.key != "nextenergy" or market_price <= 0
            or profile.nextenergy_solar_bonus_enabled is not True
            or profile.nextenergy_solar_bonus_solar_only is not True
            or profile.nextenergy_solar_bonus_budget_available is not True):
        return 0.0
    if timestamp.tzinfo is None:
        raise ValueError("Solar bonus requires a timezone-aware timestamp")
    local = timestamp.astimezone(MARKET_TIMEZONE)
    return .5 * market_price if 6 <= local.hour < 22 else 0.0


def calculate_supplier_fee(profile: SupplierProfile | dict[str, Any] | None, vat: float) -> float:
    """Return the supplier purchase fee including VAT in EUR/kWh."""
    normalized = normalize_supplier_profile(profile)
    if normalized is None:
        return 0.0
    if normalized.purchase_fee_includes_vat:
        return normalized.purchase_fee_electricity
    return normalized.purchase_fee_electricity * (1 + vat)


def calculate_all_in_price(
    market_price: float,
    energy_tax: float,
    supplier_profile: SupplierProfile | dict[str, Any] | None,
    vat: float,
) -> float:
    """Calculate the all-in electricity price in EUR/kWh."""
    return market_price * (1 + vat) + energy_tax + calculate_supplier_fee(supplier_profile, vat)


def calculate_monthly_fee(profile: SupplierProfile | dict[str, Any] | None) -> float:
    """Return monthly electricity fee."""
    normalized = normalize_supplier_profile(profile)
    return normalized.monthly_fee_electricity if normalized is not None else 0.0


def calculate_supplier_export_fee(profile: SupplierProfile | dict[str, Any] | None, vat: float) -> float:
    """Return export and feed-in fees including VAT in EUR/kWh."""
    normalized = normalize_supplier_profile(profile)
    if normalized is None:
        return 0.0
    export_fee = normalized.purchase_fee_export
    if not normalized.sell_fee_includes_vat:
        export_fee *= 1 + vat
    return export_fee + normalized.feed_in_fee + (normalized.imbalance_fee or 0.0)


def build_all_in_price_attributes(
    prices: list[Any],
    energy_tax: float,
    supplier_profile: SupplierProfile | dict[str, Any] | None,
    vat: float,
) -> list[dict[str, Any]]:
    """Build ApexCharts-friendly all-in price attributes."""
    return [
        {
            "time": price.time.isoformat(),
            "price": round(calculate_all_in_price(price.price, energy_tax, supplier_profile, vat), 6),
        }
        for price in prices
    ]


def calculate_sell_market_price(
    market_price: float,
    supplier_profile: SupplierProfile | dict[str, Any] | None,
    vat: float,
) -> float:
    """Return the market component of the feed-in price, with VAT when the supplier pays it."""
    normalized = normalize_supplier_profile(supplier_profile)
    if normalized is not None and not normalized.sell_market_price_includes_vat:
        return market_price
    return market_price * (1 + vat)


def calculate_sell_price(
    market_price: float,
    supplier_profile: SupplierProfile | dict[str, Any] | None,
    vat: float,
) -> float:
    """Calculate the feed-in (export) price in EUR/kWh."""
    return calculate_sell_market_price(market_price, supplier_profile, vat) - calculate_supplier_export_fee(
        supplier_profile, vat
    )


def normalize_supplier_profile(profile: SupplierProfile | dict[str, Any] | None) -> SupplierProfile | None:
    """Normalize supplier profiles passed to calculations."""
    if profile is None:
        return None
    if isinstance(profile, SupplierProfile):
        return profile
    return _normalize_supplier_profile(profile)
