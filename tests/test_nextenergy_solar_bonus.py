"""Explicit NextEnergy bonus: local hours, EPEX basis and separate minimum."""

from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from custom_components.nl_day_ahead_prices import _requires_reload
from custom_components.nl_day_ahead_prices.calculations import export_entries_for_supplier, nextenergy_solar_bonus
from custom_components.nl_day_ahead_prices.contract_pricing import (
    NEXTENERGY_SOLAR_BONUS_FLAGS,
    supplier_contract_profile,
)
from custom_components.nl_day_ahead_prices.models import PriceEntry
from custom_components.nl_day_ahead_prices.supplier_profiles import normalize_supplier_profile, supplier_profile_to_dict
from tests.test_frank_nextenergy import contract
from tests.test_registry_ux import _load_config_flow_for_test, _smart_setup_flow
from tests.test_sensor_attributes import sensor_module as sensor_module

ZONE = ZoneInfo("Europe/Amsterdam")


def bonus_options(**overrides):
    return contract("nextenergy", **{**{key: True for key in NEXTENERGY_SOLAR_BONUS_FLAGS}, **overrides})


@pytest.mark.parametrize("day", ["2026-01-15", "2026-07-15", "2026-03-29", "2026-10-25", "2027-01-15"])
@pytest.mark.parametrize("clock,expected", [("05:59:59", 0), ("06:00:00", .05), ("21:59:59", .05), ("22:00:00", 0)])
def test_window_uses_netherlands_local_time_including_dst(day, clock, expected):
    profile = supplier_contract_profile(bonus_options())
    stamp = datetime.fromisoformat(day + "T" + clock).replace(tzinfo=ZONE).astimezone(timezone.utc)
    assert nextenergy_solar_bonus(.1, profile, stamp) == pytest.approx(expected)


@pytest.mark.parametrize("market", [-.1, 0, .1])
@pytest.mark.parametrize("year", [2026, 2027, 2030])
@pytest.mark.parametrize("include_fee", [True, False])
def test_bonus_added_after_base_minimum_and_never_multiplies_fees_or_taxes(market, year, include_fee):
    options = bonus_options(custom_purchase_fee_electricity=.04, custom_purchase_fee_includes_vat=False,
                            custom_sell_fee_electricity=.01)
    profile = supplier_contract_profile(options)
    stamp = datetime(year, 1, 1, 12, tzinfo=timezone.utc)
    base = market * 1.21 if year < 2027 else market
    base -= .01 if include_fee else 0
    if 2027 <= year < 2030:
        base = max(base, .5 * (market + .04))
    expected = base + .5 * max(market, 0)
    raw = [PriceEntry(stamp, market)]
    result = export_entries_for_supplier(raw, profile, .21, include_fee=include_fee)
    assert result[0].price == pytest.approx(expected)
    assert export_entries_for_supplier(raw, profile, .21, include_fee=include_fee,
                                       tariffs_by_date={stamp.date(): profile}) == result


def test_minimum_and_bonus_are_separate_components_not_one_floor():
    profile = supplier_contract_profile(bonus_options(custom_purchase_fee_electricity=.04,
                                                      custom_purchase_fee_includes_vat=False))
    stamp = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    # Base max(.01, 50%*(.01+.04))=.025; bonus .005 is added afterwards.
    assert export_entries_for_supplier([PriceEntry(stamp, .01)], profile, .21)[0].price == pytest.approx(.03)


def test_no_contract_bonus_remains_default_and_other_suppliers_never_receive_it():
    stamp = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
    legacy = supplier_contract_profile(contract("nextenergy"))
    assert nextenergy_solar_bonus(.1, legacy, stamp) == 0
    enabled = supplier_contract_profile(bonus_options())
    assert nextenergy_solar_bonus(.1, replace(enabled, key="zonneplan"), stamp) == 0
    assert nextenergy_solar_bonus(.1, replace(enabled, nextenergy_solar_bonus_budget_available=False), stamp) == 0
    assert nextenergy_solar_bonus(.1, replace(enabled, nextenergy_solar_bonus_solar_only=False), stamp) == 0


@pytest.mark.parametrize("flag", NEXTENERGY_SOLAR_BONUS_FLAGS)
def test_non_boolean_flags_cannot_silently_enable_bonus(flag):
    options = bonus_options()
    options[flag] = "false"
    with pytest.raises(ValueError):
        supplier_contract_profile(options)


def test_profile_roundtrip_keeps_bonus_opt_in_and_naive_time_is_rejected():
    profile = supplier_contract_profile(bonus_options())
    raw = supplier_profile_to_dict(profile)
    restored = normalize_supplier_profile(raw, key="nextenergy")
    stamp = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    assert nextenergy_solar_bonus(.1, restored, stamp) == .05
    with pytest.raises(ValueError):
        nextenergy_solar_bonus(.1, restored, stamp.replace(tzinfo=None))


@pytest.mark.parametrize("flag", NEXTENERGY_SOLAR_BONUS_FLAGS)
def test_bonus_option_changes_reload_price_and_advisor_caches(flag):
    previous = bonus_options()
    assert _requires_reload(previous, {**previous, flag: False})


async def test_nextenergy_setup_requires_contract_and_quota_confirmation(monkeypatch):
    module = _load_config_flow_for_test(monkeypatch)
    monkeypatch.setattr(module.vol, "Required", module.vol.Optional, raising=False)
    flow = _smart_setup_flow(module, {"selected_supplier": "nextenergy"})
    result = await flow.async_step_supplier_contract(contract("nextenergy"))
    assert result["step_id"] == "nextenergy_solar_bonus"
    assert all(marker.default is False for marker in result["data_schema"])
    bad = await flow.async_step_nextenergy_solar_bonus({NEXTENERGY_SOLAR_BONUS_FLAGS[0]: True})
    assert bad["errors"] == {"base": "invalid_nextenergy_solar_bonus"}
    good = await flow.async_step_nextenergy_solar_bonus({key: True for key in NEXTENERGY_SOLAR_BONUS_FLAGS})
    assert good["step_id"] == "smart_setup"
    assert supplier_contract_profile(flow._pending_options).nextenergy_solar_bonus_enabled
    disabled = await flow.async_step_nextenergy_solar_bonus({key: False for key in NEXTENERGY_SOLAR_BONUS_FLAGS})
    assert disabled["step_id"] == "smart_setup"
    assert not supplier_contract_profile(flow._pending_options).nextenergy_solar_bonus_enabled


async def test_switching_back_from_other_supplier_does_not_restore_bonus_silently(monkeypatch):
    module = _load_config_flow_for_test(monkeypatch)
    monkeypatch.setattr(module.vol, "Required", module.vol.Optional, raising=False)
    flow = _smart_setup_flow(module)
    flow._current_options = lambda: {**bonus_options(), "selected_supplier": "frank_energie"}
    result = await flow.async_step_init({"selected_supplier": "nextenergy"})
    assert result["step_id"] == "supplier_contract"
    assert not any(flow._pending_options.get(key) for key in NEXTENERGY_SOLAR_BONUS_FLAGS)


def test_existing_sell_sensor_and_arrays_include_bonus_with_explicit_estimate_metadata(sensor_module, monkeypatch):
    from custom_components.nl_day_ahead_prices.const import RUNTIME_DEFAULTS
    from custom_components.nl_day_ahead_prices.models import PriceData, ProviderResult

    module = sensor_module
    stamp = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(module.dt_util, "now", lambda: stamp)
    entry = SimpleNamespace(entry_id="bonus", data={}, options=bonus_options())
    prices = [PriceEntry(stamp, .1)]
    data = PriceData(ProviderResult("test", prices, []), False, stamp)
    coordinator = SimpleNamespace(data=data, runtime_options={**RUNTIME_DEFAULTS, "enable_extended_attributes": False})
    desc = module.NLPriceSensorDescription(key="current_sell_price", value_fn=lambda *args: None,
                                           analysis_key="current_sell_price")
    sensor = module.NLDayAheadPriceSensor(coordinator, entry, desc)
    assert sensor.native_value == pytest.approx(.15)
    attrs = sensor.extra_state_attributes
    assert attrs["sell_prices_today"][0]["price"] == pytest.approx(.15)
    assert attrs["nextenergy_solar_bonus_eur_kwh"] == pytest.approx(.05)
    assert attrs["nextenergy_solar_bonus_scope"] == "marginal_estimate_annual_quota_not_metered"
