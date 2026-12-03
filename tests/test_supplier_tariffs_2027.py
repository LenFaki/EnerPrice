"""2027 supplier data: local-date transitions, provenance and cache precedence."""

import json
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import Mock

import pytest

from custom_components.nl_day_ahead_prices import supplier_registry as registry
from custom_components.nl_day_ahead_prices.calculations import (
    all_in_entries_for_supplier,
    export_entries_for_supplier,
)
from custom_components.nl_day_ahead_prices.models import PriceEntry
from custom_components.nl_day_ahead_prices.registry_validation import parse_remote_registry
from custom_components.nl_day_ahead_prices.remote_registry import RemoteRegistryManager
from scripts.audit_supplier_registry import audit_registry

ROOT = Path(__file__).resolve().parents[1]
BEFORE, AFTER = date(2026, 12, 31), date(2027, 1, 1)


@pytest.fixture(autouse=True)
def reset_remote():
    registry.activate_remote_registry(None)
    yield
    registry.activate_remote_registry(None)


def candidate():
    return json.loads((ROOT / "registry/supplier_tariffs.json").read_text())


def test_bundled_and_remote_revision_and_all_supplier_records_match():
    bundled = json.loads(registry.REGISTRY_FILE.read_text())
    remote = candidate()
    assert bundled["revision"] == remote["revision"] == 4
    assert bundled["suppliers"] == remote["suppliers"]
    parsed = parse_remote_registry(remote)
    assert parsed.revision == registry.load_registry().revision


@pytest.mark.parametrize("supplier,old_import,new_import,old_export,new_export,monthly,new_market_vat", [
    ("zonneplan", .02, .02, .02, 0, 6.25, False),
    ("tibber", .018, .018, .018, 0, 6.99, True),
    ("easy_energy", .02178, .02178, .0218, 0, 7, False),
    ("anwb_energie_without_export", .018, .015, .018, 0, 8.5, True),
    ("anwb_energie_with_export", .018, .017, .018, 0, 8.5, True),
    ("pure_energie", .01699, .01936, .01299, .01549, 6.99, False),
])
@pytest.mark.parametrize("source", ["bundled", "remote"])
def test_announced_changes_select_own_local_date(
    supplier, old_import, new_import, old_export, new_export, monthly, new_market_vat, source,
):
    raw = candidate()
    # Exercise remote selection too, independently of equal revision preference.
    raw["revision"] = registry.load_registry().revision + 1
    if source == "remote":
        registry.activate_remote_registry(parse_remote_registry(raw))
    before = registry.get_supplier_tariff(supplier, BEFORE)
    after = registry.get_supplier_tariff(supplier, AFTER)
    assert before.registry_source == after.registry_source == source
    assert before.purchase_fee_import == old_import
    assert after.purchase_fee_import == new_import
    assert before.purchase_fee_export == old_export
    assert after.purchase_fee_export == new_export
    assert before.valid_until == "2026-12-31"
    assert after.valid_from == "2027-01-01"
    assert after.fixed_monthly_fee_electricity == monthly
    assert after.sell_market_price_includes_vat is new_market_vat
    assert after.purchase_fee_includes_vat is True
    # Amsterdam midnight is 23:00 UTC in winter; UTC dates are identical here.
    times = [datetime(2026, 12, 31, 22, 45, tzinfo=timezone.utc),
             datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc)]
    prices = [PriceEntry(t, .10) for t in times]
    imports = all_in_entries_for_supplier(prices, .11, before, .21)
    assert [p.price for p in imports] == pytest.approx([.121 + .11 + old_import, .121 + .11 + new_import])
    exports = export_entries_for_supplier(prices, before, .21)
    old_market = .121 if before.sell_market_price_includes_vat else .10
    new_market = .121 if new_market_vat else .10
    assert [p.price for p in exports] == pytest.approx([old_market - old_export, new_market - new_export])
    assert export_entries_for_supplier(prices, before, .21, include_fee=False)[1].price == pytest.approx(new_market)
    # Same immutable date snapshot is used in the isolated Daily Advisor worker.
    tariffs = {BEFORE: before, AFTER: after}
    assert export_entries_for_supplier(prices, before, .21, tariffs_by_date=tariffs) == exports


def test_anwb_contract_category_is_explicit_and_never_guessed():
    profiles = registry.get_supplier_profiles(AFTER)
    assert profiles["anwb_energie_without_export"].purchase_fee_import == .015
    assert profiles["anwb_energie_with_export"].purchase_fee_import == .017
    # Existing installations are not silently migrated based on PV availability.
    assert profiles["anwb_energie"].purchase_fee_import == .018
    for key in ("anwb_energie_without_export", "anwb_energie_with_export"):
        assert profiles[key].last_verified is None
        assert registry.tariff_metadata(profiles[key], AFTER)["supplier_tariff_status"] == "unknown"


def test_partial_checks_and_customer_notice_do_not_certify_complete_tariffs():
    raw = candidate()
    pure = raw["suppliers"]["pure_energie"]["tariffs"][-1]
    assert pure["source_type"] == "secondary"
    assert pure["source_url"] == "https://github.com/LenFaki/EnerPrice/pull/109"
    assert pure["last_verified"] is None
    assert "not independently verified" in pure["notes"]
    assert raw["suppliers"]["tibber"]["tariffs"][-1]["last_verified"] == "2026-09-23"
    assert raw["suppliers"]["easy_energy"]["tariffs"][-1]["last_verified"] == "2026-07-02"
    report = audit_registry(raw, AFTER)
    assert report["structurally_valid"]
    by_id = {row["supplier_id"]: row for row in report["suppliers"]}
    for key in ("pure_energie", "anwb_energie_without_export", "anwb_energie_with_export"):
        assert by_id[key]["status"] == "unknown"


@pytest.mark.parametrize("supplier", ["zonneplan", "tibber", "easy_energy"])
def test_base_interval_estimate_does_not_invent_zero_floor_or_unconditional_bonus(supplier):
    profile = registry.get_supplier_tariff(supplier, AFTER)
    prices = [PriceEntry(datetime(2027, 1, 1, 12, tzinfo=timezone.utc), -.1)]
    expected = -.121 if profile.sell_market_price_includes_vat else -.1
    assert export_entries_for_supplier(prices, profile, .21)[0].price == pytest.approx(expected)
    if supplier == "zonneplan":
        # Data-only base component is explicitly incomplete, not the statutory
        # minimum/bonus calculation. It must not be documented as exact revenue.
        assert "NOT modeled" in profile.notes


async def test_real_revision_four_bundle_rejects_older_cached_and_remote_data():
    class Store:
        async def async_load(self):
            old = candidate()
            old["revision"] = 3
            old["suppliers"]["tibber"]["tariffs"][-1]["purchase_fee_export"] = .99
            return {"registry": old}

    bundle = registry.load_registry()
    assert bundle.revision == 4
    manager = RemoteRegistryManager(Mock(), Store(), bundle)
    await manager.async_load()
    assert manager.active is bundle
    assert manager.source == "bundled"
    old = candidate()
    old["revision"] = 3
    registry.activate_remote_registry(parse_remote_registry(old))
    profile = registry.get_supplier_tariff("tibber", AFTER)
    assert profile.registry_source == "bundled"
    assert profile.purchase_fee_export == 0
