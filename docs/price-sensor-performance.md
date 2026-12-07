# Ordinary price sensor performance review

## Report

On 7 December 2026 the user reported four Home Assistant slow-state warnings from 5–6 December, affecting lowest/all-in lowest, average and current all-in price sensors, with elapsed times of 2.862–4.178 seconds. No corresponding CPU, garbage-collection or event-loop profile was supplied. These warnings establish a slow state read; they do not identify its cause or prove a calculation failure.

## Demonstrated redundant work

Ordinary sensor native values called their conversion helpers directly, bypassing the coordinator cache already used for attributes and analysis sensors. Reading several ordinary entities could therefore rebuild the same PriceEntry objects repeatedly. Native values now share that cache and its day slices. Current and next prices still use the live evaluation time; the numeric state itself is not frozen in the cache.

`get_supplier_tariff` previously called `get_supplier_profiles` and selected one item from the resulting full catalogue. That selected and copied unrelated profiles on each request. The direct lookup now resolves only the requested supplier using the same legacy/bundled/remote precedence and returns only its required replacement. This does not introduce a global tariff cache or alter customer-contract handling.

The coordinator already invalidates analysis caches for new data, interval boundaries, registry changes and runtime options; contract option changes reload the entry. No process-wide GC settings or Home Assistant warning thresholds are changed.

## Verification

- Regression tests read nine ordinary value functions and their attributes in one coordinator cycle and require one all-in conversion. New data after invalidation requires a fresh conversion. Missing tomorrow data stays unavailable, and a live current-price read advances even while the converted series is shared.
- The same paths run for hourly/quarter-hour prices, both DST transitions and 31 December/1 January local-date tariff changes.
- Single-supplier lookups are compared with the full catalogue across bundled/automatic mode, older/equal/newer remote revisions, unknown suppliers and a future-only remote record. A warm single lookup must not resolve or replace unrelated supplier profiles.
- A local Python 3.14 microbenchmark (best of three batches, 5,000 warm Zonneplan lookups for 7 December 2026) measured 0.5097 seconds before and 0.0436 seconds after: about 102 versus 9 microseconds per lookup. This is roughly 12 times faster for this operation, **not** a measurement of total Home Assistant update time or Raspberry Pi performance.

This patch removes the measured redundancy. It does not establish that global GC, thread contention or another source of the reported multi-second delays is fixed. Confirmation of those pauses requires observing the affected Home Assistant installation after installing a released patch; any recurring warning should retain its timestamps and entity names for correlation.
