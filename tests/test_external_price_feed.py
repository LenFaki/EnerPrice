"""NL import-price contract for external attribute-based consumers."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from custom_components.nl_day_ahead_prices.const import DOMAIN
from tests.test_sensor_attributes import day_prices, make_sensor
from tests.test_sensor_attributes import sensor_module as sensor_module


def make_feed(module, monkeypatch, *, day="2026-09-08", minutes=60, tomorrow=True, extended=False, cached=False):
    ordinary = make_sensor(module, day_prices(day, minutes), extended=extended, cached=cached)
    if tomorrow:
        following = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
        ordinary.coordinator.data.result.prices_tomorrow = [replace(row, price=.2) for row in day_prices(following, minutes)]
    ordinary.coordinator.last_update_success = True
    ordinary.entry.options.update(selected_supplier="custom", custom_supplier_name="My contract",
                                  energy_tax=.15, vat=.21, custom_purchase_fee_electricity=.02,
                                  custom_purchase_fee_includes_vat=False)
    monkeypatch.setattr(module.dt_util, "now", lambda: ordinary.coordinator.data.result.prices_today[0].time)
    description = next(row for row in module.SENSORS if row.key == "external_all_in_price")
    feed = module.NLExternalAllInPriceSensor(ordinary.coordinator, ordinary.entry, description)
    return feed, ordinary


@pytest.mark.parametrize("extended", [False, True])
@pytest.mark.parametrize("minutes", [15, 60])
def test_contract_is_all_in_eur_once_without_changing_existing_arrays(sensor_module, monkeypatch, extended, minutes):
    feed, ordinary = make_feed(sensor_module, monkeypatch, minutes=minutes, extended=extended)
    before = ordinary.extra_state_attributes
    attrs = feed.extra_state_attributes
    after = ordinary.extra_state_attributes
    assert feed.available
    assert feed.native_value == pytest.approx(.1 * 1.21 + .15 + .02 * 1.21)
    assert feed.entity_description.native_unit_of_measurement == "EUR/kWh"
    assert attrs["prices_today"] == before["all_in_prices_today"]
    assert attrs["prices_tomorrow"] == before["all_in_prices_tomorrow"]
    assert attrs["prices_today"][0]["price"] == pytest.approx(.2952)
    assert attrs["prices_tomorrow"][0]["price"] == pytest.approx(.4162)
    assert before["prices_today"] == after["prices_today"]
    assert before["prices_today"][0]["price"] == .1
    assert attrs["price_basis"] == "import_all_in"
    assert attrs["taxes_and_supplier_fees_included"] is True
    assert attrs["market_country"] == "NL" and attrs["pricing_mode"] == "contract"
    assert {"raw_today", "raw_tomorrow", "sell_prices_today", "supplier_profile", "best_periods"}.isdisjoint(attrs)
    for key in ("prices_today", "prices_tomorrow"):
        for row in attrs[key]:
            assert set(row) == {"time", "price"}
            assert isinstance(row["price"], (int, float))
            assert datetime.fromisoformat(row["time"]).tzinfo is not None


@pytest.mark.parametrize("day,hours", [("2026-09-08", 24), ("2026-03-29", 23), ("2026-10-25", 25)])
@pytest.mark.parametrize("minutes", [15, 60])
def test_feed_keeps_actual_interval_timestamps_including_dst(sensor_module, monkeypatch, day, hours, minutes):
    feed, _ = make_feed(sensor_module, monkeypatch, day=day, minutes=minutes)
    rows = feed.extra_state_attributes["prices_today"]
    assert len(rows) == hours * 60 // minutes
    instants = [datetime.fromisoformat(row["time"]).timestamp() for row in rows]
    assert len(set(instants)) == len(instants)
    assert all(later - earlier == minutes * 60 for earlier, later in zip(instants, instants[1:], strict=False))
    if hours == 25:
        repeated = [row["time"] for row in rows if "T02:00:00" in row["time"]]
        assert len(repeated) == 2
        assert any(stamp.endswith("+02:00") for stamp in repeated)
        assert any(stamp.endswith("+01:00") for stamp in repeated)


def test_absent_tomorrow_is_empty_and_never_duplicated_or_zero_filled(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch, tomorrow=False)
    assert feed.available
    assert len(feed.extra_state_attributes["prices_today"]) == 24
    assert feed.extra_state_attributes["prices_tomorrow"] == []


def test_negative_and_zero_all_in_values_are_retained(sensor_module, monkeypatch):
    feed, ordinary = make_feed(sensor_module, monkeypatch, tomorrow=False)
    feed.entry.options.update(energy_tax=0, vat=0, custom_purchase_fee_electricity=0)
    rows = ordinary.coordinator.data.result.prices_today
    ordinary.coordinator.data.result.prices_today = [replace(row, price=0 if i == 0 else -.1) for i, row in enumerate(rows)]
    assert feed.available and feed.native_value == 0
    assert [row["price"] for row in feed.extra_state_attributes["prices_today"]][:2] == [0, -.1]


@pytest.mark.parametrize("reason", ["no_data", "failed_update", "no_current_interval"])
def test_unavailable_feed_withholds_curves(sensor_module, monkeypatch, reason):
    feed, _ = make_feed(sensor_module, monkeypatch)
    if reason == "no_data":
        feed.coordinator.data = None
    elif reason == "failed_update":
        feed.coordinator.last_update_success = False
    else:
        monkeypatch.setattr(sensor_module.dt_util, "now", lambda: datetime(2026, 9, 10, tzinfo=timezone.utc))
    assert not feed.available
    assert feed.extra_state_attributes == {}


def test_valid_cached_fallback_remains_explicitly_identified(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch, cached=True, tomorrow=False)
    feed.coordinator.data.cache_age_minutes = 75
    attrs = feed.extra_state_attributes
    assert feed.available
    assert attrs["cache_used"] and attrs["fallback_used"]
    assert attrs["cache_age_minutes"] == 75
    assert attrs["provider"] == "cache"
    assert attrs["source_data_completeness"] == "cache_promoted_tomorrow"
    assert attrs["data_completeness"] == "today_only"


def test_live_interval_data_and_options_follow_coordinator_invalidation(sensor_module, monkeypatch):
    feed, ordinary = make_feed(sensor_module, monkeypatch, minutes=15)
    cache = {}

    def cached(key, factory):
        if key not in cache:
            cache[key] = factory()
        return cache[key]

    feed.coordinator.cached_analysis = cached
    rows = feed.coordinator.data.result.prices_today
    feed.coordinator.data.result.prices_today = [replace(row, price=.1 + i * .01) for i, row in enumerate(rows)]
    conversion = Mock(wraps=sensor_module.all_in_entries_for_supplier)
    monkeypatch.setattr(sensor_module, "all_in_entries_for_supplier", conversion)
    first = feed.native_value
    assert feed.extra_state_attributes["prices_today"] == ordinary.extra_state_attributes["all_in_prices_today"]
    monkeypatch.setattr(sensor_module.dt_util, "now", lambda: rows[1].time)
    assert feed.native_value == pytest.approx(first + .0121)
    conversion.assert_called_once()
    # The real coordinator clears at interval/data/registry boundaries; contract
    # option changes reload the entry. Simulate the resulting fresh cycle.
    cache.clear()
    feed.entry.options["custom_purchase_fee_electricity"] = .03
    assert feed.extra_state_attributes["prices_today"][0]["price"] == pytest.approx(first + .0121)
    assert conversion.call_count == 2


async def test_entity_is_enabled_by_default_in_nl_and_not_created_for_be(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch)
    assert feed._attr_unique_id == "test_external_all_in_price"
    assert feed.suggested_object_id == "nl_day_ahead_prices_external_all_in_price"
    assert feed.entity_description.entity_registry_enabled_default is True
    assert {"prices_today", "prices_tomorrow"} <= feed._unrecorded_attributes
    hass = SimpleNamespace(data={DOMAIN: {"test": feed.coordinator}})
    feed.coordinator.daily_forecast = None
    entities = []
    await sensor_module.async_setup_entry(hass, feed.entry, entities.extend)
    assert any(isinstance(entity, sensor_module.NLExternalAllInPriceSensor) for entity in entities)
    feed.entry.options["country"] = "BE"
    entities.clear()
    await sensor_module.async_setup_entry(hass, feed.entry, entities.extend)
    assert not any(isinstance(entity, sensor_module.NLExternalAllInPriceSensor) for entity in entities)
    assert feed.native_value is None and not feed.available
    assert feed.extra_state_attributes == {}


@pytest.mark.parametrize("includes_vat,expected", [(True, .291), (False, .2952)])
def test_purchase_fee_vat_basis_is_applied_once(sensor_module, monkeypatch, includes_vat, expected):
    feed, _ = make_feed(sensor_module, monkeypatch)
    feed.entry.options["custom_purchase_fee_includes_vat"] = includes_vat
    assert feed.native_value == pytest.approx(expected)
    assert feed.extra_state_attributes["prices_today"][0]["price"] == pytest.approx(expected)


def test_new_year_curve_matches_existing_dated_supplier_conversion(sensor_module, monkeypatch):
    feed, ordinary = make_feed(sensor_module, monkeypatch, day="2026-12-31", minutes=15)
    feed.entry.options["selected_supplier"] = "anwb_energie"
    expected = ordinary.extra_state_attributes
    attrs = feed.extra_state_attributes
    assert attrs["prices_today"] == expected["all_in_prices_today"]
    assert attrs["prices_tomorrow"] == expected["all_in_prices_tomorrow"]
    assert {datetime.fromisoformat(row["time"]).year for row in attrs["prices_today"]} == {2026}
    assert {datetime.fromisoformat(row["time"]).year for row in attrs["prices_tomorrow"]} == {2027}


@pytest.mark.parametrize("problem", ["gap", "duplicate", "nonfinite"])
def test_incomplete_or_invalid_today_is_unavailable(sensor_module, monkeypatch, problem):
    feed, _ = make_feed(sensor_module, monkeypatch)
    rows = feed.coordinator.data.result.prices_today
    if problem == "gap":
        rows.pop(5)
    elif problem == "duplicate":
        rows.append(rows[5])
    else:
        rows[5] = replace(rows[5], price=float("nan"))
    assert not feed.available
    assert feed.extra_state_attributes == {}


def test_partial_tomorrow_is_withheld_without_losing_today(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch)
    feed.coordinator.data.result.prices_tomorrow.pop(5)
    assert feed.available
    assert feed.extra_state_attributes["prices_tomorrow"] == []
    assert feed.extra_state_attributes["data_completeness"] == "today_only"


def test_midnight_relabels_only_actually_dated_intervals_before_refresh(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch)
    cache = {}
    def cached(key, factory):
        if key not in cache:
            cache[key] = factory()
        return cache[key]
    feed.coordinator.cached_analysis = cached
    assert feed.extra_state_attributes["price_feed_date"] == "2026-09-08"
    monkeypatch.setattr(sensor_module.dt_util, "now", lambda: datetime.fromisoformat("2026-09-09T00:05:00+02:00"))
    attrs = feed.extra_state_attributes
    assert feed.available and feed.native_value == pytest.approx(.4162)
    assert attrs["price_feed_date"] == "2026-09-09"
    assert attrs["prices_tomorrow"] == []
    assert len(attrs["prices_today"]) == 24
    assert all(datetime.fromisoformat(row["time"]).day == 9 for row in attrs["prices_today"])
    assert all(row["price"] == pytest.approx(.4162) for row in attrs["prices_today"])


def test_scalar_current_price_distinguishes_repeated_local_hour(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch, day="2026-10-25", minutes=15)
    rows = feed.coordinator.data.result.prices_today
    feed.coordinator.data.result.prices_today = [replace(row, price=i * .01) for i, row in enumerate(rows)]
    repeated = [row for row in feed.coordinator.data.result.prices_today if row.time.hour == 2 and row.time.minute == 0]
    assert len(repeated) == 2
    monkeypatch.setattr(sensor_module.dt_util, "now", lambda: repeated[0].time)
    first = feed.native_value
    monkeypatch.setattr(sensor_module.dt_util, "now", lambda: repeated[1].time)
    assert feed.native_value == pytest.approx(first + .04 * 1.21)


def test_nonfinite_current_price_is_unknown_not_a_numeric_state(sensor_module, monkeypatch):
    feed, _ = make_feed(sensor_module, monkeypatch)
    rows = feed.coordinator.data.result.prices_today
    rows[0] = replace(rows[0], price=float("inf"))
    assert feed.native_value is None
    assert not feed.available and feed.extra_state_attributes == {}


@pytest.mark.parametrize("minutes", [15, 60])
async def test_external_export_uses_net_contract_tariff(sensor_module, monkeypatch, minutes):
    import_feed, ordinary = make_feed(sensor_module, monkeypatch, minutes=minutes)
    entry = import_feed.entry
    entry.options.update(custom_sell_fee_electricity=.1, custom_sell_fee_includes_vat=True,
                         custom_sell_market_price_includes_vat=False)
    coordinator = import_feed.coordinator
    coordinator.daily_forecast = None
    hass = SimpleNamespace(data={DOMAIN: {"test": coordinator}})
    entities = []
    await sensor_module.async_setup_entry(hass, entry, entities.extend)
    feed = next(entity for entity in entities if isinstance(entity, sensor_module.NLExternalExportPriceSensor))
    attrs = feed.extra_state_attributes
    assert feed.available
    assert attrs["price_basis"] == "export_net"
    assert attrs["prices_today"] == ordinary.extra_state_attributes["sell_prices_today"]
    assert attrs["prices_tomorrow"] == ordinary.extra_state_attributes["sell_prices_tomorrow"]
    assert feed.native_value == pytest.approx(attrs["prices_today"][0]["price"])
    assert feed.native_value != import_feed.native_value
    coordinator.data.result.prices_tomorrow.pop()
    assert feed.extra_state_attributes["prices_tomorrow"] == []
    coordinator.data.result.prices_today.pop()
    assert not feed.available and feed.extra_state_attributes == {}
    entry.options["country"] = "BE"
    entities.clear()
    await sensor_module.async_setup_entry(hass, entry, entities.extend)
    assert not any(isinstance(entity, sensor_module.NLExternalExportPriceSensor) for entity in entities)
