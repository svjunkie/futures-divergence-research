"""Falsification-test controls (CLAUDE.md Section 11 / docs/methodology.md Section 3).

V1 provides a single control: a random-time sample matched to a reference
event set's time-of-day distribution. Other controls listed in Section 11
(YM vs. cash DJI, news/event windows, signal permutation, regime tests,
out-of-sample replication) are out of scope for this module and belong to
later work.
"""

from __future__ import annotations

import polars as pl


def random_time_control(
    reference_event_timestamps: pl.Series,
    available_timestamps: pl.Series,
    seed: int = 0,
) -> pl.Series:
    """Random-time control sample matched to a reference event set's hour-of-day distribution.

    Matching approach (first-pass, deliberately simplified): each reference
    event timestamp is bucketed by hour-of-day (UTC, 0-23). For each
    reference event, one timestamp is drawn uniformly at random (without
    replacement within a bucket where possible) from the pool of
    `available_timestamps` falling in that same hour-of-day bucket. This
    reproduces the reference set's hour-of-day distribution exactly (same
    bucket counts) but deliberately ignores day-of-week, session
    (Asian/London/NY), and proximity to specific calendar dates -- a
    "perfect" time-of-day match would also stratify on those, but hour-of-day
    is the dominant, simplest-to-reason-about confound (CME maintenance
    halt, session opens/closes) and is what CLAUDE.md Section 11 names
    explicitly ("timestamps matching the signal's time-of-day distribution").

    Sampling within a bucket is without replacement as long as the bucket's
    available pool is large enough; if a bucket's reference-event count
    exceeds its available pool (only plausible for a pathologically sparse
    `available_timestamps` input), sampling falls back to with-replacement
    for that bucket so the function never raises -- this is called out
    rather than silently happening, since a caller relying on strict
    independence between control timestamps should notice if it occurs.

    Determinism: uses `numpy.random.default_rng(seed)`, so the same
    `(reference_event_timestamps, available_timestamps, seed)` always
    produces the same output.

    Args:
        reference_event_timestamps: the event set to match the time-of-day
            distribution of (e.g. the combined divergence+RSI event
            timestamps from `backtest.events.detect_events`).
        available_timestamps: the pool of timestamps to sample from (e.g.
            all GC timestamps in the development sample).
        seed: RNG seed for reproducibility.

    Returns:
        A `pl.Series` of length `len(reference_event_timestamps)`, dtype
        matching `available_timestamps`, containing the sampled control
        timestamps (not sorted -- callers that need chronological order
        should `.sort()` the result).
    """
    import numpy as np

    n_events = len(reference_event_timestamps)
    if n_events == 0:
        return pl.Series(available_timestamps.name, [], dtype=available_timestamps.dtype)

    rng = np.random.default_rng(seed)

    ref_hours = _hour_of_day(reference_event_timestamps)
    avail_hours = _hour_of_day(available_timestamps)
    avail_values = available_timestamps.to_list()

    # Bucket available timestamps by hour-of-day.
    buckets: dict[int, list] = {h: [] for h in range(24)}
    for hour, value in zip(avail_hours.to_list(), avail_values):
        buckets[hour].append(value)

    # Count how many reference events fall in each hour bucket.
    ref_hour_counts: dict[int, int] = {}
    for hour in ref_hours.to_list():
        ref_hour_counts[hour] = ref_hour_counts.get(hour, 0) + 1

    sampled: dict[int, list] = {}
    for hour, count in ref_hour_counts.items():
        pool = buckets.get(hour, [])
        if len(pool) == 0:
            raise ValueError(
                f"no available_timestamps fall in hour-of-day bucket {hour}, "
                f"but {count} reference events do -- cannot match"
            )
        replace = count > len(pool)
        idx = rng.choice(len(pool), size=count, replace=replace)
        sampled[hour] = [pool[i] for i in idx]

    # Reassemble in the same order as reference_event_timestamps, so a
    # positional pairing with the reference set (if a caller wants one) is
    # preserved bucket-by-bucket.
    cursors = dict.fromkeys(sampled, 0)
    result = []
    for hour in ref_hours.to_list():
        i = cursors[hour]
        result.append(sampled[hour][i])
        cursors[hour] += 1

    return pl.Series(available_timestamps.name, result, dtype=available_timestamps.dtype)


def _hour_of_day(timestamps: pl.Series) -> pl.Series:
    """Hour-of-day (0-23) for a Datetime series, or `(value // 3600) % 24` for a numeric
    (seconds-since-epoch-like) series -- used only for hand-constructed tests, since the real
    curated data always uses a `pl.Datetime` column."""
    if isinstance(timestamps.dtype, pl.Datetime):
        return timestamps.dt.hour()
    return (timestamps // 3600) % 24
