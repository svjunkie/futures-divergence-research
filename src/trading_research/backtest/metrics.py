"""Event-study summary statistics (CLAUDE.md Section 9 / docs/methodology.md Section 2).

For a set of independent event timestamps, compute forward-return summary
statistics at each of several horizons: sample size, mean/median return, win
probability, dispersion, a first-pass confidence interval, maximum favorable
excursion (MFE), maximum adverse excursion (MAE), and return quantiles.

This module consumes `features.returns.forward_return` for the return
calculation itself (no return-calculation logic is reimplemented here) and
adds only the event-study aggregation (MFE/MAE window scanning, summary
statistics) on top.
"""

from __future__ import annotations

import math

import numpy as np
import polars as pl

from trading_research.features.returns import forward_return

_QUANTILES = (10, 25, 75, 90)


def event_study_summary(
    event_timestamps: pl.Series,
    prices: pl.Series,
    highs: pl.Series,
    lows: pl.Series,
    timestamps: pl.Series,
    horizons_seconds: list[int],
) -> pl.DataFrame:
    """Per-horizon event-study summary statistics for a set of independent events.

    For each horizon `h` in `horizons_seconds`, computes forward returns
    (via `features.returns.forward_return`, `kind="simple"`) for every event
    in `event_timestamps`, then summarizes: count, mean, median, win
    probability, standard deviation, a confidence interval, MFE, MAE, and
    return quantiles.

    Confidence interval caveat (report this alongside any result): `ci_low`/
    `ci_high` use a first-pass **normal approximation**,
    `mean +/- 1.96 * std / sqrt(n)`. This treats each event's forward return
    as an independent, identically distributed observation, which is exactly
    the kind of intra-day-correlation assumption CLAUDE.md Section 2.8 warns
    against (events on the same trading day, or even the same short burst of
    volatility, are not really independent draws). A proper whole-trading-
    day-block bootstrap belongs in `validation/bootstrap.py` as later, more
    careful work -- this normal-approx CI should be read as a rough,
    likely-too-narrow first pass, not a rigorous interval.

    MFE / MAE definition: for each event at time `t` with entry price
    `price_at_t`, over the bars with timestamps in `(t, t + h]`:
      - MFE = max(high over that window) / price_at_t - 1
      - MAE = min(low over that window) / price_at_t - 1
    `mfe_mean`/`mae_mean` are the mean of these per-event values, restricted
    to the same events counted in `n` (i.e. events with a defined forward
    return at that horizon -- see below). If an individual event's window
    `(t, t+h]` happens to contain zero bars (possible for very short
    horizons during a quiet stretch, even when a forward return is defined
    slightly further out), that event's MFE/MAE is excluded from the mean
    (NaN, dropped via `nanmean`) -- this is a narrower exclusion than `n`
    and is not separately reported as its own count; treat `mfe_mean`/
    `mae_mean` as approximate when `n` is small.

    `n`: the number of events in `event_timestamps` for which
    `forward_return` at that horizon is non-null -- i.e. events too close to
    the end of the input `timestamps` series to have a qualifying future
    observation are excluded and this is reflected in `n` (not silently
    dropped without a trace). All other statistics at that horizon
    (mean/median/win/std/CI/MFE/MAE/quantiles) are computed only over those
    `n` events.

    Args:
        event_timestamps: independent event timestamps (e.g. from
            `backtest.events.detect_events`). Must be a subset of
            `timestamps` (each value must appear exactly in `timestamps`).
        prices, highs, lows, timestamps: the full underlying bar series
            (e.g. GC's own OHLC and timestamps), sorted ascending by
            `timestamps`, all the same length.
        horizons_seconds: list of forward-return horizons, in seconds.

    Returns:
        A `pl.DataFrame` with one row per horizon (in the order given) and
        columns: `horizon_seconds`, `n`, `mean_return`, `median_return`,
        `win_probability`, `std_return`, `ci_low`, `ci_high`, `mfe_mean`,
        `mae_mean`, `p10`, `p25`, `p75`, `p90`.

    Raises:
        ValueError: if `prices`/`highs`/`lows`/`timestamps` lengths
            mismatch, or if `timestamps` is not sorted ascending.
    """
    _validate(prices, highs, lows, timestamps)

    n_events = len(event_timestamps)
    rows: list[dict] = []

    if n_events == 0:
        for horizon in horizons_seconds:
            rows.append(_empty_row(horizon))
        return pl.DataFrame(rows)

    high_np = highs.to_numpy()
    low_np = lows.to_numpy()

    # Row index of each event within the full series. `side="left"` finds
    # the first index whose timestamp is >= the event timestamp; since
    # event_timestamps are expected to be values drawn from `timestamps`
    # itself, this lands exactly on the event's own row.
    entry_idx = timestamps.search_sorted(event_timestamps, side="left").to_numpy()
    entry_price_np = prices.to_numpy()[entry_idx]

    for horizon in horizons_seconds:
        fwd = forward_return(prices, timestamps, horizon_seconds=horizon, kind="simple")
        fwd_full_np = fwd.to_numpy().astype(np.float64)
        event_returns = fwd_full_np[entry_idx]

        valid_mask = ~np.isnan(event_returns)
        n = int(valid_mask.sum())

        if n == 0:
            rows.append(_empty_row(horizon))
            continue

        valid_returns = event_returns[valid_mask]
        mean_return = float(np.mean(valid_returns))
        median_return = float(np.median(valid_returns))
        win_probability = float(np.mean(valid_returns > 0))
        std_return = float(np.std(valid_returns, ddof=1)) if n > 1 else float("nan")

        if n > 1 and not math.isnan(std_return):
            half_width = 1.96 * std_return / math.sqrt(n)
            ci_low = mean_return - half_width
            ci_high = mean_return + half_width
        else:
            ci_low = float("nan")
            ci_high = float("nan")

        quantiles = {
            f"p{q}": float(np.percentile(valid_returns, q)) for q in _QUANTILES
        }

        # MFE/MAE: window (t, t+horizon] per valid event only.
        window_end = _shift_timestamps(event_timestamps, horizon)
        lo_idx = timestamps.search_sorted(event_timestamps, side="right").to_numpy()
        hi_idx = timestamps.search_sorted(window_end, side="right").to_numpy() - 1

        mfe_values = []
        mae_values = []
        valid_positions = np.nonzero(valid_mask)[0]
        for pos in valid_positions:
            lo, hi = lo_idx[pos], hi_idx[pos]
            if hi < lo:
                continue
            entry_price = entry_price_np[pos]
            window_high = np.max(high_np[lo : hi + 1])
            window_low = np.min(low_np[lo : hi + 1])
            mfe_values.append(window_high / entry_price - 1)
            mae_values.append(window_low / entry_price - 1)

        mfe_mean = float(np.mean(mfe_values)) if mfe_values else float("nan")
        mae_mean = float(np.mean(mae_values)) if mae_values else float("nan")

        rows.append(
            {
                "horizon_seconds": horizon,
                "n": n,
                "mean_return": mean_return,
                "median_return": median_return,
                "win_probability": win_probability,
                "std_return": std_return,
                "ci_low": ci_low,
                "ci_high": ci_high,
                "mfe_mean": mfe_mean,
                "mae_mean": mae_mean,
                **quantiles,
            }
        )

    return pl.DataFrame(rows)


def _empty_row(horizon: int) -> dict:
    nan = float("nan")
    row = {
        "horizon_seconds": horizon,
        "n": 0,
        "mean_return": nan,
        "median_return": nan,
        "win_probability": nan,
        "std_return": nan,
        "ci_low": nan,
        "ci_high": nan,
        "mfe_mean": nan,
        "mae_mean": nan,
    }
    row.update({f"p{q}": nan for q in _QUANTILES})
    return row


def _validate(prices: pl.Series, highs: pl.Series, lows: pl.Series, timestamps: pl.Series) -> None:
    lengths = {len(prices), len(highs), len(lows), len(timestamps)}
    if len(lengths) != 1:
        raise ValueError(
            f"prices, highs, lows, timestamps must have equal length, got "
            f"{len(prices)}, {len(highs)}, {len(lows)}, {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")


def _shift_timestamps(timestamps: pl.Series, delta_seconds: int) -> pl.Series:
    """Return `timestamps` offset by `delta_seconds`. Mirrors
    `features.returns._shift_timestamps` (not imported directly since that
    helper is private to that module) -- used here only for MFE/MAE window
    boundary lookups, not for any return calculation."""
    if isinstance(timestamps.dtype, pl.Datetime):
        name = timestamps.name or "__ts__"
        return (
            timestamps.rename(name)
            .to_frame()
            .select((pl.col(name) + pl.duration(seconds=delta_seconds)).alias(name))
            .to_series()
        )
    return timestamps + delta_seconds
