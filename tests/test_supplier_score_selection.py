"""Score-selection boundary and selected suppliers' complete contract path."""

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from custom_components.nl_day_ahead_prices.calculations import all_in_entries_for_supplier, export_entries_for_supplier
from custom_components.nl_day_ahead_prices.contract_catalog import CONTRACT_CATALOG, CONTRACT_SUPPLIERS
from custom_components.nl_day_ahead_prices.contract_pricing import POWERPEERS_FLAGS, POWERPEERS_NUMBERS
from custom_components.nl_day_ahead_prices.models import PriceEntry
from tests.test_coordinator_morning import runtime as runtime
from tests.test_frank_nextenergy import contract
from tests.test_registry_ux import _load_config_flow_for_test, _smart_setup_flow
from tests.test_sensor_attributes import sensor_module as sensor_module

ROOT = Path(__file__).resolve().parents[1]
REVIEW = json.loads((ROOT / "docs/supplier-coverage-2026-12-04.json").read_text())
SELECTED = {row["enerprice_id"]: row for row in REVIEW["suppliers"]
            if row["selection_decision"] == "selected_above_threshold"}


def test_only_the_strictly_qualifying_missing_suppliers_are_added():
    candidates = [row for row in REVIEW["suppliers"] if row["selection_candidate"]]
    assert len(candidates) == 21
    assert REVIEW["selection"]["score_kind"] == "overall"
    assert REVIEW["selection"]["threshold"] == 6.5
    assert REVIEW["selection"]["comparison"] == ">"
    assert len(SELECTED) == 15
    assert set(SELECTED) == set(CONTRACT_CATALOG) - {"frank_energie", "nextenergy"}
    for row in candidates:
        assert bool(row["enerprice_id"]) == (row["overall_score"] > 6.5)
    excluded = {row["slug"] for row in candidates if not row["enerprice_id"]}
    assert excluded == {"energie-van-ons", "mega-energie", "balans-energie", "hallostroom", "solaredge-energie", "tinqe"}
    # Exactly 6.5 is excluded; this is the overall score, not the app subscore.
    boundary = next(row for row in candidates if row["slug"] == "energie-van-ons")
    assert boundary["overall_score"] == 6.5 and boundary["enerprice_id"] is None
    # Existing customer choices are outside the 21-candidate filter.
    for key in ("energyzero", "samsam"):
        existing = next(row for row in REVIEW["suppliers"] if row["enerprice_id"] == key)
        assert existing["overall_score"] < 6.5
        assert not existing["selection_candidate"]


@pytest.mark.parametrize("supplier", SELECTED)
async def test_every_selected_supplier_is_selectable_and_requires_own_contract(monkeypatch, supplier):
    from unittest.mock import AsyncMock

    module = _load_config_flow_for_test(monkeypatch)
    monkeypatch.setattr(module.vol, "Required", module.vol.Optional, raising=False)
    flow = _smart_setup_flow(module)
    flow._async_supplier_profiles = AsyncMock(return_value={})
    schema = await flow._async_base_options_schema({})
    choices = next(value for key, value in schema.items() if key.key == "selected_supplier")
    assert choices[supplier].startswith(SELECTED[supplier]["name"])
    flow._current_options = lambda: {"selected_supplier": "custom", "custom_monthly_fee_electricity": 123}
    form = await flow.async_step_init({"selected_supplier": supplier})
    assert form["step_id"] == "supplier_contract"
    assert form["description_placeholders"]["source_url"].startswith("https://")
    for marker in form["data_schema"]:
        if marker.key in (*POWERPEERS_NUMBERS, *POWERPEERS_FLAGS):
            assert marker.default is None  # Do not borrow the preceding supplier's amounts.
    result = await flow.async_step_supplier_contract(contract(supplier))
    assert result["step_id"] == "smart_setup"
    assert flow._pending_options["selected_supplier"] == supplier


@pytest.mark.parametrize("supplier", SELECTED)
@pytest.mark.parametrize("market", [-.1, 0, .1])
def test_selected_contracts_keep_confirmed_fees_in_sensor_and_advisor_series(sensor_module, supplier, market):
    values = contract(supplier, custom_purchase_fee_electricity=.025,
                      custom_purchase_fee_includes_vat=False, custom_monthly_fee_electricity=8.99,
                      custom_sell_fee_electricity=.01, custom_sell_fee_includes_vat=False)
    profile = sensor_module._selected_supplier_profile(SimpleNamespace(data={}, options=values))
    assert profile.key == supplier and profile.registry_source == "custom"
    assert profile.name == CONTRACT_SUPPLIERS[supplier]
    assert profile.source_type == "manual" and profile.last_verified is None
    assert profile.monthly_fee_electricity == 8.99
    assert profile.source_url == CONTRACT_CATALOG[supplier].source_url
    prices = [PriceEntry(datetime(2027, 1, 1, tzinfo=timezone.utc), market)]
    assert all_in_entries_for_supplier(prices, .11, profile, .21)[0].price == pytest.approx(market * 1.21 + .11 + .03025)
    expected = market - .0121
    result = export_entries_for_supplier(prices, profile, .21)
    assert result[0].price == pytest.approx(expected)
    assert export_entries_for_supplier(prices, profile, .21,
                                       tariffs_by_date={prices[0].time.date(): profile}) == result
    assert export_entries_for_supplier(prices, profile, .21, include_fee=False)[0].price == pytest.approx(market)
    # Monthly/annual minimum guarantees must not be copied to each interval.
    if market <= 0:
        assert result[0].price < 0


@pytest.mark.parametrize("supplier", SELECTED)
def test_default_interval_matches_review_and_user_override_still_wins(runtime, supplier):
    coordinator, _, _, now = runtime
    coordinator.entry.options = contract(supplier)
    expected = "quarter_hour" if supplier in {
        "energiek", "coolblue_energie", "hegg_energy", "quatt_energy", "samenom", "sunergy", "noord_energie",
    } else "hourly"
    assert coordinator._effective_price_resolution("auto", now) == expected
    assert coordinator._effective_price_resolution("hourly", now) == "hourly"
    assert coordinator._effective_price_resolution("quarter_hour", now) == "quarter_hour"
