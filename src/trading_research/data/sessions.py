"""Trading-session boundary detection (ADR-0007).

Data/calendar infrastructure (CLAUDE.md Section 7: `data/` owns timestamp
normalization, contract metadata, schemas -- this is timestamp normalization,
not a feature calculation, so it lives here rather than in `features/`).

A "trading session" is defined per ADR-0007 as the maximal contiguous span of
observations not separated by a gap exceeding a configured threshold
(`min_gap_seconds`), calibrated from the validated gap distribution
(`notebooks/01_data_exploration.ipynb`): comfortably above ordinary
quiet-second gaps (and the mild roll-period fragmentation tail), comfortably
below the ~60-minute daily CME maintenance halt.

This module only assigns session ids; it does not itself change any return
or divergence calculation. `features/returns.py` and `features/divergence.py`
consume `session_id` output (opt-in, via their own `session_ids` parameters)
to null out windows that would cross a session boundary.
"""

from __future__ import annotations

import polars as pl


def session_id(timestamps: pl.Series, min_gap_seconds: int) -> pl.Series:
    """Assigns each row an integer session id (0, 1, 2, ...).

    The id increments whenever the gap to the previous observation exceeds
    `min_gap_seconds` -- i.e. a gap of exactly `min_gap_seconds` stays within
    the same session (inclusive boundary on the "same session" side); only a
    gap strictly greater than `min_gap_seconds` starts a new session.

    Args:
        timestamps: observation timestamps, sorted ascending. Either a
            `pl.Datetime` series (the real curated data's convention) or a
            numeric (seconds-since-epoch-like) series.
        min_gap_seconds: gap threshold, in seconds. Must be > 0.

    Returns:
        A `pl.Series` of dtype `Int64`, named "session_id", the same length
        as `timestamps` and positionally aligned with it. The first
        observation (if any) is always session 0. A single-element input
        returns `[0]`.

    Raises:
        ValueError: if `min_gap_seconds <= 0`, or if `timestamps` is not
            sorted ascending.
    """
    if min_gap_seconds <= 0:
        raise ValueError(f"min_gap_seconds must be > 0, got {min_gap_seconds}")
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")

    n = len(timestamps)
    if n == 0:
        return pl.Series("session_id", [], dtype=pl.Int64)

    gap_seconds = _gap_seconds(timestamps)
    # First element's gap is null (no previous observation) -- never starts
    # a new session (there's nothing to gap-compare it to; it seeds session 0).
    starts_new_session = (gap_seconds > min_gap_seconds).fill_null(False)

    return starts_new_session.cast(pl.Int64).cum_sum().rename("session_id")


def _gap_seconds(timestamps: pl.Series) -> pl.Series:
    """Elapsed seconds since the previous observation. First element null."""
    diff = timestamps.diff()
    if isinstance(timestamps.dtype, pl.Datetime):
        return diff.dt.total_seconds()
    return diff.cast(pl.Float64)


def time_of_day_bucket(
    timestamps: pl.Series, boundaries_utc: dict[str, tuple[int, int]]
) -> pl.Series:
    """Labels each timestamp with a fixed UTC-hour-of-day bucket.

    This is calendar/session classification (CLAUDE.md Section 7: `data/`
    owns timestamp normalization and session-adjacent bucketing), not a
    feature calculation (ADR-0004) -- it groups events by *when* they
    occurred, it does not compute any information from price/volume.

    **Deliberate simplification, same class as
    `validation.controls.random_time_control`'s own hour-of-day matching**
    (see that function's docstring): buckets are fixed UTC-hour ranges,
    chosen to approximate US/London/Asian-overnight trading sessions from
    an EST reference, and are **not DST-adjusted**. A boundary described as
    "8am EST" stays pinned to the same UTC hour year-round even though
    EST/EDT shifts by an hour twice a year -- the bucket edges will be off
    by an hour for roughly half the calendar year relative to true local
    session times. This is called out rather than silently happening,
    exactly the same tradeoff `random_time_control` makes for its own
    hour-of-day buckets, for the same reason: it is simple, reproducible,
    and the dominant effect (which broad session an event falls in) is
    preserved even though the precise edge is DST-imprecise.

    Args:
        timestamps: a `pl.Datetime` series (UTC-stored, per
            `notebooks/01_data_exploration.ipynb` Section 2 -- callers must
            not pass a series displayed in some other timezone without
            first converting to UTC).
        boundaries_utc: mapping of bucket label -> `(start_hour, end_hour)`,
            both in `[0, 24)`, UTC, half-open on the end (`[start, end)`
            in hour-of-day terms). A bucket where `start_hour > end_hour`
            wraps around midnight (e.g. `(20, 7)` means hours 20-23 and
            0-6 inclusive). Buckets are expected to be non-overlapping and
            to jointly cover all 24 hours, but this is not validated here
            -- it is the caller's responsibility (see
            `configs/experiments/gc_ym_rsi_time_of_day_v001.yaml`'s
            `regime.time_of_day_buckets_utc` for the canonical definition
            used by this project's own falsification notebook).

    Returns:
        A `pl.Utf8` series, same length and positional alignment as
        `timestamps`, named "time_of_day_bucket", containing each row's
        bucket label. A timestamp not covered by any provided boundary is
        labeled `None`.
    """
    hours = timestamps.dt.hour().rename("hour")
    expr = pl.lit(None, dtype=pl.Utf8)
    for label, (start, end) in boundaries_utc.items():
        if start <= end:
            hour_matches = (pl.col("hour") >= start) & (pl.col("hour") < end)
        else:
            hour_matches = (pl.col("hour") >= start) | (pl.col("hour") < end)
        expr = pl.when(hour_matches).then(pl.lit(label)).otherwise(expr)

    return hours.to_frame().select(expr.alias("time_of_day_bucket")).to_series()
