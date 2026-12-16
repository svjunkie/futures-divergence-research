"""Return calculations: simple/log returns, trailing and forward returns.

Pure calculations only (CLAUDE.md 2.3, 2.6) -- no event detection, no
trading decisions. Every function takes/returns a `pl.Series`, preserves
input length and positional alignment, and uses nulls (never dropped rows)
for undefined values so callers can zip results back onto a source
DataFrame.

`trailing_return` and `forward_return` are timestamp-based (asof-style)
lookups against the actual `timestamps` series rather than row-offset
(`shift(n)`) arithmetic. The real `ohlcv-1s` curated data has gaps -- bars
only exist when a trade occurs, so consecutive rows are not guaranteed to
be one calendar second apart. Row-offset arithmetic would silently anchor
to the wrong wall-clock time whenever a gap is present.
"""

from __future__ import annotations

from typing import Literal

import polars as pl

ReturnKind = Literal["simple", "log"]


def simple_return(prices: pl.Series) -> pl.Series:
    """r_t = prices[t]/prices[t-1] - 1. First element null. Same length as input."""
    return prices / prices.shift(1) - 1


def log_return(prices: pl.Series) -> pl.Series:
    """r_t = ln(prices[t]/prices[t-1]). First element null. Same length as input."""
    return (prices / prices.shift(1)).log()


def trailing_return(
    prices: pl.Series,
    timestamps: pl.Series,
    lookback_seconds: int,
    kind: ReturnKind = "log",
    session_ids: pl.Series | None = None,
) -> pl.Series:
    """
    For each t, the return from the latest observation at or before
    (timestamps[t] - lookback_seconds) up to timestamps[t]. Uses timestamp
    search (e.g. `timestamps.search_sorted`), not row offsets -- must be
    correct with gapped/irregular timestamps. Null wherever no observation
    exists at or before t - lookback_seconds (e.g. near the start of the
    series, or start of a session). `timestamps` must be sorted ascending
    (raise ValueError if not, or if lengths of prices/timestamps mismatch).

    Session-awareness (ADR-0007, opt-in): if `session_ids` is provided (same
    length as `prices`/`timestamps`, positionally aligned -- typically from
    `data.sessions.session_id`), the result is additionally null wherever
    the anchor observation (at or before t - lookback_seconds) falls in a
    different session than t itself -- i.e. the window must not silently
    cross a session boundary, on top of (not instead of) the existing
    asof/gap-correctness logic above. When `session_ids` is `None` (the
    default), behavior is byte-for-byte identical to omitting it entirely --
    this parameter never changes the default, non-session-aware contract.
    """
    _validate(prices, timestamps)
    n = len(timestamps)
    if n == 0:
        return pl.Series(prices.name, [], dtype=pl.Float64)
    if session_ids is not None:
        _validate_session_ids(session_ids, n)

    target = _shift_timestamps(timestamps, -lookback_seconds)
    # Last index i with timestamps[i] <= target, or -1 if none exists.
    anchor_idx = timestamps.search_sorted(target, side="right").cast(pl.Int64) - 1
    has_anchor = anchor_idx >= 0

    if session_ids is not None:
        anchor_session = session_ids.gather(anchor_idx.clip(0, n - 1))
        has_anchor = has_anchor & (anchor_session == session_ids)

    anchor_prices = prices.gather(anchor_idx.clip(0, n - 1))
    ratio = prices / anchor_prices
    result = _ratio_to_return(ratio, kind)
    return result.zip_with(has_anchor, pl.Series([None] * n, dtype=result.dtype))


def forward_return(
    prices: pl.Series,
    timestamps: pl.Series,
    horizon_seconds: int,
    kind: ReturnKind = "simple",
    session_ids: pl.Series | None = None,
) -> pl.Series:
    """
    For each t, the return from timestamps[t] to the first observation at
    or after (timestamps[t] + horizon_seconds). This will be used later by
    an event-study module to compute forward GC returns at horizons
    {10,30,60,120,180,300}s, so it must be lookahead-correct: it may only
    use observations at timestamps[t] and later, and must return null
    (never silently use a nearer/earlier bar) wherever no qualifying future
    observation exists -- e.g. near the end of the series or the end of a
    session. `timestamps` must be sorted ascending (raise ValueError if
    not, or on length mismatch).

    Session-awareness (ADR-0007, opt-in): if `session_ids` is provided (same
    length as `prices`/`timestamps`, positionally aligned -- typically from
    `data.sessions.session_id`), the result is additionally null wherever
    the future observation (at or after t + horizon_seconds) falls in a
    different session than t itself -- i.e. the window must not silently
    cross a session boundary, on top of (not instead of) the existing
    asof/gap-correctness logic above. When `session_ids` is `None` (the
    default), behavior is byte-for-byte identical to omitting it entirely --
    this parameter never changes the default, non-session-aware contract.
    """
    _validate(prices, timestamps)
    n = len(timestamps)
    if n == 0:
        return pl.Series(prices.name, [], dtype=pl.Float64)
    if session_ids is not None:
        _validate_session_ids(session_ids, n)

    target = _shift_timestamps(timestamps, horizon_seconds)
    # First index i with timestamps[i] >= target, or n (out of range) if none exists.
    future_idx = timestamps.search_sorted(target, side="left").cast(pl.Int64)
    has_future = future_idx < n

    if session_ids is not None:
        future_session = session_ids.gather(future_idx.clip(0, n - 1))
        has_future = has_future & (future_session == session_ids)

    future_prices = prices.gather(future_idx.clip(0, n - 1))
    ratio = future_prices / prices
    result = _ratio_to_return(ratio, kind)
    return result.zip_with(has_future, pl.Series([None] * n, dtype=result.dtype))


def _validate(prices: pl.Series, timestamps: pl.Series) -> None:
    if len(prices) != len(timestamps):
        raise ValueError(
            f"prices and timestamps must have equal length, got "
            f"{len(prices)} and {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")


def _validate_session_ids(session_ids: pl.Series, expected_length: int) -> None:
    if len(session_ids) != expected_length:
        raise ValueError(
            f"session_ids must be the same length as prices/timestamps, got "
            f"{len(session_ids)} and {expected_length}"
        )


def _shift_timestamps(timestamps: pl.Series, delta_seconds: int) -> pl.Series:
    """Return `timestamps` offset by `delta_seconds` (may be negative)."""
    if isinstance(timestamps.dtype, pl.Datetime):
        name = timestamps.name or "__ts__"
        return (
            timestamps.rename(name)
            .to_frame()
            .select((pl.col(name) + pl.duration(seconds=delta_seconds)).alias(name))
            .to_series()
        )
    # Numeric (seconds-since-epoch or similar) timestamps.
    return timestamps + delta_seconds


def _ratio_to_return(ratio: pl.Series, kind: ReturnKind) -> pl.Series:
    if kind == "simple":
        return ratio - 1
    if kind == "log":
        return ratio.log()
    raise ValueError(f"Unknown return kind: {kind!r}")
