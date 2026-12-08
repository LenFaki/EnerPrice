"""Publication fallback retains today's data and only accepts a complete market day."""

import asyncio
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest

from custom_components.nl_day_ahead_prices.models import PriceEntry, ProviderResult
from custom_components.nl_day_ahead_prices.providers import ProviderError, async_fetch_with_fallback, has_complete_day

ZONE = ZoneInfo("Europe/Amsterdam")
TODAY = date(2026, 12, 8)
TOMORROW = TODAY + timedelta(days=1)


def day_prices(day, minutes=60):
    start = datetime.combine(day, time.min, tzinfo=ZONE).astimezone(timezone.utc)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=ZONE).astimezone(timezone.utc)
    return [PriceEntry(start + timedelta(minutes=i), -0.01 + i / 10000)
            for i in range(0, int((end-start).total_seconds()/60), minutes)]


def provider(key, tomorrow=None, minutes=60, error=None):
    from types import SimpleNamespace
    result = ProviderResult(key, day_prices(TODAY, minutes), tomorrow or [],
                            raw_today={"source": key}, raw_tomorrow={"source": key} if tomorrow else None,
                            raw_price_resolution="quarter_hour" if minutes == 15 else "hourly")
    return SimpleNamespace(key=key, async_fetch=AsyncMock(side_effect=error, return_value=result))


@pytest.mark.parametrize("day,hours", [(date(2026, 3, 29), 23), (date(2026, 10, 25), 25), (TOMORROW, 24)])
@pytest.mark.parametrize("minutes", [15, 60])
def test_complete_market_day_including_dst(day, hours, minutes):
    prices = day_prices(day, minutes)
    assert len(prices) == hours * 60 // minutes
    assert has_complete_day(prices, day)
    assert has_complete_day(list(reversed(prices)), day)
    assert not has_complete_day(prices[:-1], day)
    assert not has_complete_day(prices + prices[:1], day)
    assert not has_complete_day(prices, day + timedelta(days=1))
    assert not has_complete_day([replace(prices[0], price=float("nan")), *prices[1:]], day)
    assert not has_complete_day([replace(prices[0], time=prices[0].time.replace(tzinfo=None)), *prices[1:]], day)


async def test_seek_complete_tomorrow_switches_whole_snapshot_without_mixing_resolution():
    first = provider("primary", minutes=60)
    second = provider("secondary", day_prices(TOMORROW, 15), minutes=15)
    unused = provider("unused")
    result, fallback, errors = await async_fetch_with_fallback([first, second, unused], TODAY, TOMORROW)
    assert result.provider == "secondary" and fallback and errors == {}
    assert result.raw_today == result.raw_tomorrow == {"source": "secondary"}
    assert len(result.prices_today) == len(result.prices_tomorrow) == 96
    assert result.raw_price_resolution == "quarter_hour"
    unused.async_fetch.assert_not_awaited()


async def test_complete_primary_does_not_contact_other_sources():
    first, second = provider("primary", day_prices(TOMORROW)), provider("secondary")
    result, fallback, errors = await async_fetch_with_fallback([first, second], TODAY, TOMORROW)
    assert result.provider == "primary" and not fallback and not errors
    second.async_fetch.assert_not_awaited()


async def test_no_tomorrow_keeps_first_today_even_when_later_source_fails(caplog):
    first = provider("primary")
    second = provider("broken", error=ProviderError("HTTP 503"))
    third = provider("third")
    result, fallback, errors = await async_fetch_with_fallback([first, second, third], TODAY, TOMORROW)
    assert result.provider == "primary" and not fallback and result.prices_today
    assert not result.prices_tomorrow
    assert errors == {"broken": "HTTP 503"}
    assert not caplog.records
    third.async_fetch.assert_awaited_once()


@pytest.mark.parametrize("prices", [day_prices(TOMORROW)[:5], day_prices(TODAY), day_prices(TOMORROW)+day_prices(TOMORROW)[:1]])
async def test_partial_wrong_date_and_duplicate_tomorrow_do_not_block_fallback(prices):
    first, second = provider("primary", prices), provider("secondary", day_prices(TOMORROW))
    result, fallback, _ = await async_fetch_with_fallback([first, second], TODAY, TOMORROW)
    assert fallback and result.provider == "secondary"


async def test_partial_tomorrow_is_not_published_if_no_complete_source_exists():
    first = provider("primary", day_prices(TOMORROW)[:5])
    result, fallback, _ = await async_fetch_with_fallback([first], TODAY, TOMORROW)
    assert result.prices_today and not fallback
    assert result.prices_tomorrow == [] and result.raw_tomorrow is None


async def test_morning_does_not_seek_additional_sources_for_missing_tomorrow():
    first, second = provider("primary"), provider("secondary", day_prices(TOMORROW))
    result, fallback, _ = await async_fetch_with_fallback([first, second], TODAY, TOMORROW, seek_tomorrow=False)
    assert result.provider == "primary" and not fallback
    second.async_fetch.assert_not_awaited()


async def test_today_failure_still_falls_back_in_morning():
    first, second = provider("broken", error=ProviderError("boom")), provider("secondary")
    result, fallback, errors = await async_fetch_with_fallback([first, second], TODAY, TOMORROW, seek_tomorrow=False)
    assert result.provider == "secondary" and fallback and errors == {"broken": "boom"}


async def test_cancellation_propagates_with_usable_today():
    with pytest.raises(asyncio.CancelledError):
        await async_fetch_with_fallback([provider("primary"), provider("cancelled", error=asyncio.CancelledError())], TODAY, TOMORROW)


async def test_quarter_hour_source_with_only_hour_starts_is_incomplete():
    first = provider("primary", day_prices(TOMORROW, 15)[::4], minutes=15)
    second = provider("secondary", day_prices(TOMORROW, 15), minutes=15)
    result, fallback, _ = await async_fetch_with_fallback([first, second], TODAY, TOMORROW)
    assert result.provider == "secondary" and fallback


async def test_failed_primary_then_no_complete_tomorrow_retains_first_success():
    first = provider("broken", error=ProviderError("boom"))
    second, third = provider("secondary"), provider("third")
    result, fallback, errors = await async_fetch_with_fallback([first, second, third], TODAY, TOMORROW)
    assert result.provider == "secondary" and fallback and errors == {"broken": "boom"}
    third.async_fetch.assert_awaited_once()
