"""Activity features: trade-intensity / volume proxies.

Pure calculation only (CLAUDE.md Section 2.3 / ADR-0004) -- this module
computes information (how much trading activity occurred in a trailing
window), it does not decide anything ("low volume -> skip the signal"
belongs in `signals/`, not here).

CLAUDE.md Section 1.2 names "Activity" (volume shocks, trade intensity,
quote-update intensity) as its own signal-family, distinct from liquidity,
volatility, and cross-asset information. This module is the first
implementation of that family -- a simple rolling-sum trade-intensity proxy
built from the curated `ohlcv-1s` data's per-bar `volume` column.

Timestamp-based, not row-offset (matches `features/returns.py`'s
convention)
----------------------------------------------------------------------------
The curated `ohlcv-1s` data has gaps -- a bar only exists when a trade
occurs, so consecutive rows are not guaranteed to be one calendar second
apart (CLAUDE.md Section 4.4 / `features/momentum.py`'s module docstring
make the same point for RSI's bar-based window). `rolling_volume` sums
`volumes` over an actual trailing time span, `(t - window_seconds, t]`,
found via `timestamps.search_sorted` -- not `shift(n)`/a fixed row count --
so the result reflects trading activity over a genuine wall-clock window
regardless of how gappy the tape was at that point.
"""

from __future__ import annotations

import polars as pl


def rolling_volume(volumes: pl.Series, timestamps: pl.Series, window_seconds: int) -> pl.Series:
    """Trailing sum of `volumes` over the window `(t - window_seconds, t]`.

    For each row `i`, sums every `volumes[j]` whose `timestamps[j]` falls in
    the half-open interval `(timestamps[i] - window_seconds, timestamps[i]]`
    -- i.e. the row's own volume is always included (the interval's right
    edge is closed), and a bar exactly `window_seconds` in the past is
    excluded (the left edge is open). This mirrors `trailing_return`'s
    asof/gap-correctness approach: found via `timestamps.search_sorted`
    against a shifted target timestamp, not row-offset arithmetic, so a gap
    in the tape never silently pulls in bars from further back in time than
    `window_seconds` actually spans.

    Null handling: if any `volumes` value inside a row's window is null, that
    row's result is null (a null anywhere in the trailing window nulls the
    whole window's output) -- the same conservative convention
    `volatility.realized_volatility` documents for its own rolling window.
    In practice the curated `ohlcv-1s` data should never have a null
    `volume` on a row that exists at all (a bar only exists because a trade
    occurred), so this branch is expected to be inert on real data; it
    exists so the function never silently mis-sums around an unexpected
    null rather than raising or producing a misleadingly low total.

    Args:
        volumes: per-bar volume series (e.g. `ohlcv-1s`'s `volume` column),
            in timestamp order.
        timestamps: observation timestamps, sorted ascending, same length as
            `volumes`. Either a `pl.Datetime` series (the real curated
            data's convention) or a numeric (seconds-since-epoch-like)
            series.
        window_seconds: trailing window width, in seconds. Must be > 0.

    Returns:
        A `pl.Series` named "rolling_volume", dtype Float64, the same length
        as `volumes`/`timestamps` and positionally aligned with them. Every
        row has a defined value (there is always at least the row's own
        volume in its own window) unless a null propagated in per the rule
        above.

    Raises:
        ValueError: if `volumes`/`timestamps` lengths mismatch, if
            `timestamps` is not sorted ascending, or if
            `window_seconds <= 0`.
    """
    _validate(volumes, timestamps)
    n = len(timestamps)
    if n == 0:
        return pl.Series("rolling_volume", [], dtype=pl.Float64)
    if window_seconds <= 0:
        raise ValueError(f"window_seconds must be > 0, got {window_seconds}")

    is_null = volumes.is_null()
    filled = volumes.fill_null(0).cast(pl.Float64)

    cum_sum = filled.cum_sum()
    cum_null_count = is_null.cast(pl.Int64).cum_sum()

    # Window is (t - window_seconds, t]: the first index whose timestamp is
    # strictly greater than the shifted target starts the window; the row
    # itself is always included (its own timestamp is always > target for
    # window_seconds > 0).
    target = _shift_timestamps(timestamps, -window_seconds)
    start_idx = timestamps.search_sorted(target, side="right").cast(pl.Int64)
    has_before = start_idx > 0
    before_idx = (start_idx - 1).clip(0, n - 1)

    zeros_f = pl.Series([0.0] * n, dtype=pl.Float64)
    zeros_i = pl.Series([0] * n, dtype=pl.Int64)
    sum_before = cum_sum.gather(before_idx).zip_with(has_before, zeros_f)
    null_count_before = cum_null_count.gather(before_idx).zip_with(has_before, zeros_i)

    window_sum = cum_sum - sum_before
    window_null_count = cum_null_count - null_count_before
    has_null_in_window = window_null_count > 0

    result = window_sum.zip_with(~has_null_in_window, pl.Series([None] * n, dtype=pl.Float64))
    return result.rename("rolling_volume")


def _validate(volumes: pl.Series, timestamps: pl.Series) -> None:
    if len(volumes) != len(timestamps):
        raise ValueError(
            f"volumes and timestamps must have equal length, got "
            f"{len(volumes)} and {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")


def _shift_timestamps(timestamps: pl.Series, delta_seconds: int) -> pl.Series:
    """Return `timestamps` offset by `delta_seconds` (may be negative).

    Mirrors `features.returns._shift_timestamps` (not imported directly
    since that helper is private to that module).
    """
    if isinstance(timestamps.dtype, pl.Datetime):
        name = timestamps.name or "__ts__"
        return (
            timestamps.rename(name)
            .to_frame()
            .select((pl.col(name) + pl.duration(seconds=delta_seconds)).alias(name))
            .to_series()
        )
    return timestamps + delta_seconds
