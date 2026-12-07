"""Named contract choices, export-credit signs and dated NextEnergy minimum."""

import json
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.nl_day_ahead_prices import _requires_reload
from custom_components.nl_day_ahead_prices.calculations import all_in_entries_for_supplier, export_entries_for_supplier
from custom_components.nl_day_ahead_prices.contract_pricing import (
    CONF_SUPPLIER_CONTRACT_CONFIRMED,
    CONTRACT_SUPPLIERS,
    POWERPEERS_FLAGS,
    POWERPEERS_NUMBERS,
    supplier_contract_profile,
)
from custom_components.nl_day_ahead_prices.models import PriceEntry
from tests.test_coordinator_morning import runtime as runtime
from tests.test_powerpeers_contract import contract as powerpeers_contract
from tests.test_registry_ux import _load_config_flow_for_test, _smart_setup_flow
from tests.test_sensor_attributes import sensor_module as sensor_module

ROOT = Path(__file__).resolve().parents[1]
FRANK_NEXT = ("frank_energie", "nextenergy")


def contract(supplier="frank_energie", **overrides):
    return {**powerpeers_contract(), "selected_supplier": supplier,
            CONF_SUPPLIER_CONTRACT_CONFIRMED: True,
            "custom_sell_fee_electricity": -.0182 if supplier == "frank_energie" else 0,
            **overrides}


@pytest.mark.parametrize("supplier", FRANK_NEXT)
@pytest.mark.parametrize("missing", [CONF_SUPPLIER_CONTRACT_CONFIRMED, *POWERPEERS_NUMBERS, *POWERPEERS_FLAGS])
def test_missing_contract_fields_are_never_inferred(supplier, missing):
    values = contract(supplier)
    del values[missing]
    with pytest.raises(ValueError):
        supplier_contract_profile(values)


@pytest.mark.parametrize("key", POWERPEERS_NUMBERS)
@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), "0.01", True])
def test_invalid_amounts_rejected(key, invalid):
    with pytest.raises(ValueError):
        supplier_contract_profile(contract(**{key: invalid}))


def test_import_and_export_fee_sign_and_vat_are_independent(sensor_module):
    options = contract(custom_purchase_fee_electricity=.02, custom_purchase_fee_includes_vat=False,
                       custom_sell_fee_includes_vat=False)
    profile = sensor_module._selected_supplier_profile(SimpleNamespace(data={}, options=options))
    assert profile.key == "frank_energie" and profile.registry_source == "custom"
    prices = [PriceEntry(datetime(2026, 12, 4, tzinfo=timezone.utc), .1)]
    assert all_in_entries_for_supplier(prices, .11, profile, .21)[0].price == pytest.approx(.121 + .11 + .0242)
    assert export_entries_for_supplier(prices, profile, .21)[0].price == pytest.approx(.121 + .0182 * 1.21)
    assert export_entries_for_supplier(prices, profile, .21, include_fee=False)[0].price == pytest.approx(.121)
    other = supplier_contract_profile(contract("nextenergy", custom_monthly_fee_electricity=8.99))
    assert other.monthly_fee_electricity == 8.99
    assert profile.monthly_fee_electricity == 6.75


@pytest.mark.parametrize("supplier", FRANK_NEXT)
@pytest.mark.parametrize("market", [-.1, 0, .1])
@pytest.mark.parametrize("year", [2026, 2027, 2029, 2030])
@pytest.mark.parametrize("include_fee", [True, False])
def test_dated_export_rules_in_local_series_and_worker_snapshots(supplier, market, year, include_fee):
    profile = supplier_contract_profile(contract(supplier, custom_purchase_fee_electricity=.0242))
    prices = [PriceEntry(datetime(year, 1, 1, tzinfo=timezone.utc), market)]
    base = market * 1.21 if year < 2027 else market
    if supplier == "nextenergy" and 2027 <= year <= 2029:
        base = max(market, .5 * (market + .02))
    expected = base + (.0182 if supplier == "frank_energie" and include_fee else 0)
    result = export_entries_for_supplier(prices, profile, .21, include_fee=include_fee)
    assert result[0].price == pytest.approx(expected)
    assert export_entries_for_supplier(prices, profile, .21, include_fee=include_fee,
                                       tariffs_by_date={date(year, 1, 1): profile}) == result
    if market == -.1:
        assert result[0].price < 0  # No fabricated per-interval monthly zero floor.


def test_nextenergy_selling_fee_cannot_undercut_minimum_at_local_new_year():
    profile = supplier_contract_profile(contract("nextenergy", custom_purchase_fee_electricity=.0242,
                                                 custom_sell_fee_electricity=.01))
    prices = [PriceEntry(datetime(2026, 12, 31, 22, 45, tzinfo=timezone.utc), 0),
              PriceEntry(datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc), 0)]
    assert [row.price for row in export_entries_for_supplier(prices, profile, .21)] == pytest.approx([-.01, .01])
    assert export_entries_for_supplier(prices, profile, .21, include_fee=False)[1].price == pytest.approx(.01)


@pytest.mark.parametrize("supplier", FRANK_NEXT)
async def test_contract_flow_has_no_assumed_amounts_or_vat_and_requires_confirmation(monkeypatch, supplier):
    module = _load_config_flow_for_test(monkeypatch)
    monkeypatch.setattr(module.vol, "Required", module.vol.Optional, raising=False)
    flow = _smart_setup_flow(module, {"selected_supplier": supplier})
    result = await flow.async_step_supplier_contract()
    for key in result["data_schema"]:
        if key.key in (*POWERPEERS_NUMBERS, *POWERPEERS_FLAGS):
            assert key.default is None
    invalid = await flow.async_step_supplier_contract({**contract(supplier), CONF_SUPPLIER_CONTRACT_CONFIRMED: False})
    assert invalid["errors"] == {"base": "invalid_supplier_contract"}
    valid = await flow.async_step_supplier_contract(contract(supplier))
    assert valid["step_id"] == ("nextenergy_solar_bonus" if supplier == "nextenergy" else "smart_setup")
    assert flow._pending_options[CONF_SUPPLIER_CONTRACT_CONFIRMED]


async def test_switching_contract_supplier_does_not_reuse_confirmed_fees(monkeypatch):
    module = _load_config_flow_for_test(monkeypatch)
    monkeypatch.setattr(module.vol, "Required", module.vol.Optional, raising=False)
    flow = _smart_setup_flow(module)
    flow._current_options = lambda: contract()
    result = await flow.async_step_init({"selected_supplier": "nextenergy"})
    assert result["step_id"] == "supplier_contract"
    assert all(key.default is None for key in result["data_schema"] if key.key in POWERPEERS_NUMBERS)


@pytest.mark.parametrize("supplier", FRANK_NEXT)
def test_auto_resolution_and_explicit_frank_quarter_hour(runtime, supplier):
    coordinator, _, _, now = runtime
    coordinator.entry.options = contract(supplier)
    assert coordinator._effective_price_resolution("auto", now) == "hourly"
    assert coordinator._effective_price_resolution("quarter_hour", now) == "quarter_hour"


def test_contract_confirmation_change_reloads_cached_calculations():
    assert _requires_reload(contract(), contract(**{CONF_SUPPLIER_CONTRACT_CONFIRMED: False}))


@pytest.mark.parametrize("supplier", FRANK_NEXT)
def test_registry_cannot_overwrite_confirmed_contract(monkeypatch, supplier):
    from custom_components.nl_day_ahead_prices import calculations

    def unexpected_lookup(*args, **kwargs):
        raise AssertionError("Confirmed contracts must not read automatic registry defaults")

    monkeypatch.setattr(calculations, "get_supplier_tariff", unexpected_lookup)
    profile = supplier_contract_profile(contract(supplier))
    prices = [PriceEntry(datetime(2027, 1, 1, tzinfo=timezone.utc), .1)]
    assert all_in_entries_for_supplier(prices, .11, profile, .21)[0].price == pytest.approx(.241)
    assert export_entries_for_supplier(prices, profile, .21)


async def test_both_names_appear_in_real_options_schema(monkeypatch):
    from unittest.mock import AsyncMock

    module = _load_config_flow_for_test(monkeypatch)
    flow = _smart_setup_flow(module)
    flow._async_supplier_profiles = AsyncMock(return_value={})
    schema = await flow._async_base_options_schema({})
    choices = next(value for key, value in schema.items() if key.key == "selected_supplier")
    assert choices["frank_energie"].startswith("Frank Energie")
    assert choices["nextenergy"].startswith("NextEnergy")


def test_jeroen_name_snapshot_maps_every_supported_name_and_counts_brands_once():
    snapshot = json.loads((ROOT / "docs/supplier-coverage-2026-12-04.json").read_text())
    from custom_components.nl_day_ahead_prices.supplier_registry import get_supplier_profiles
    profiles = set(get_supplier_profiles(date(2026, 12, 4))) - {"custom", "anwb_energie_without_export", "anwb_energie_with_export"}
    suppliers = snapshot["suppliers"]
    assert len({row["slug"] for row in suppliers}) == len(suppliers) == 35
    supported = {row["enerprice_id"] for row in suppliers if row["enerprice_id"]}
    assert supported == profiles | set(CONTRACT_SUPPLIERS) | {"powerpeers"}
    assert len(supported) == 29
    assert sum(row["enerprice_id"] is None for row in suppliers) == 6
