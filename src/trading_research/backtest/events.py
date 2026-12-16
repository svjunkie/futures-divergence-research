"""Independent-event detection with cooldown deduplication.

CLAUDE.md Section 9 / docs/methodology.md Section 2: a boolean trigger
condition (e.g. `combined_trigger` from
`signals.gc_mean_reversion.mean_reversion_conditions`) can stay True for many
consecutive bars. Counting every True bar as its own "independent event"
would massively overstate the sample size and inflate apparent statistical
significance (overlapping-event inflation, CLAUDE.md Section 2.8). This
module turns a raw trigger series into a deduplicated, independent-event
timestamp series using an explicit cooldown period.
"""

from __future__ import annotations

from datetime import timedelta

import polars as pl


def detect_events(
    triggers: pl.Series,
    timestamps: pl.Series,
    cooldown_seconds: int,
) -> pl.Series:
    """Independent event timestamps from a boolean trigger series, deduplicated by cooldown.

    An event fires at `timestamps[i]` when `triggers[i]` is True AND either:
      - no event has fired yet, or
      - at least `cooldown_seconds` have elapsed since the timestamp of the
        last event that fired (i.e. `timestamps[i] - last_event_ts >=
        cooldown_seconds`), evaluated with timestamp arithmetic, not row
        counts.

    A trigger that stays continuously True for many bars in a row fires only
    once, then is ignored until the cooldown elapses (regardless of whether
    the trigger ever went False in between) -- i.e. this dedups on elapsed
    time since the last *fired* event, not on trigger state transitions. A
    trigger that goes True -> False -> True again within the cooldown window
    does not produce a second event, for the same reason.

    Args:
        triggers: boolean series (nulls not expected here -- upstream signal
            code, e.g. `mean_reversion_conditions`, is documented to already
            resolve nulls to False before this point).
        timestamps: timestamps aligned 1:1 with `triggers`, sorted ascending.
        cooldown_seconds: minimum elapsed time (in seconds) between the
            timestamps of two independent events. Must be >= 0.

    Returns:
        The subset of `timestamps` (same dtype, in ascending order) at which
        an independent event fired. Length <= len(timestamps).

    Raises:
        ValueError: if `triggers`/`timestamps` lengths mismatch, if
            `timestamps` is not sorted ascending, or if
            `cooldown_seconds < 0`.
    """
    if len(triggers) != len(timestamps):
        raise ValueError(
            f"triggers and timestamps must have equal length, got "
            f"{len(triggers)} and {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")
    if cooldown_seconds < 0:
        raise ValueError(f"cooldown_seconds must be >= 0, got {cooldown_seconds}")

    is_datetime = isinstance(timestamps.dtype, pl.Datetime)
    cooldown = timedelta(seconds=cooldown_seconds) if is_datetime else cooldown_seconds

    trigger_list = triggers.fill_null(False).to_list()
    ts_list = timestamps.to_list()

    fired_timestamps: list = []
    last_event_ts = None

    for triggered, ts in zip(trigger_list, ts_list):
        if not triggered:
            continue
        if last_event_ts is None or (ts - last_event_ts) >= cooldown:
            fired_timestamps.append(ts)
            last_event_ts = ts

    return pl.Series(timestamps.name, fired_timestamps, dtype=timestamps.dtype)
