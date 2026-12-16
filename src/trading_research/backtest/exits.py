"""First-passage ("converge or timeout") exit simulation (H003).

CLAUDE.md Section 9: the event-study infrastructure so far
(`backtest.metrics.event_study_summary`) measures forward returns at a fixed
set of horizons -- a measurement convenience for comparing conditions across
the falsification backlog, not a claimed exit rule. This module answers a
different, exit-rule-shaped question: if a position were held from an entry
event until *either* an independently-defined convergence condition first
becomes true, *or* a maximum holding time elapses, whichever comes first,
what is that trade's return and holding time?

Direction-agnostic by design, mirroring `backtest.events.detect_events`:
this module takes an already-computed boolean "has converged" trigger
series (e.g. `signals.gc_mean_reversion.convergence_trigger`) rather than a
raw feature/threshold -- ADR-0004 keeps the direction/threshold decision in
`signals/`, not here.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

_EXIT_REASONS = ("converged", "timeout", "undefined")


def first_passage_exit(
    event_timestamps: pl.Series,
    convergence_triggers: pl.Series,
    prices: pl.Series,
    timestamps: pl.Series,
    max_horizon_seconds: int,
) -> pl.DataFrame:
    """Per-event first-passage exit: converge, or time out, whichever comes first.

    For each event at entry time `t` (a value from `event_timestamps`,
    itself expected to be a subset of `timestamps`), scans the bars with
    timestamps in `(t, t + max_horizon_seconds]` (same half-open window
    convention as `backtest.metrics.event_study_summary`'s MFE/MAE window)
    for the first bar where `convergence_triggers` is True:

    - **"converged"**: a qualifying bar was found within the window. Exit at
      that bar's own timestamp/price.
    - **"timeout"**: no qualifying bar was found within the window, but a
      bar exists at or after `t + max_horizon_seconds` (matching
      `features.returns.forward_return`'s own horizon convention exactly --
      a `first_passage_exit` row with `exit_reason == "timeout"` is
      identical, by construction, to what `forward_return` would report at
      `horizon_seconds=max_horizon_seconds` for that same event). Exit
      there.
    - **"undefined"**: neither of the above -- e.g. the event is too close
      to the end of `timestamps` to have any qualifying future observation
      at all. `exit_timestamp`/`holding_seconds`/`return` are null for that
      row (never silently dropped, mirroring `event_study_summary`'s `n`
      convention of reporting exclusions rather than hiding them).

    Args:
        event_timestamps: independent event (entry) timestamps, e.g. from
            `backtest.events.detect_events`. Must be a subset of
            `timestamps`.
        convergence_triggers: boolean "has converged" series, positionally
            aligned with `timestamps` (e.g. from
            `signals.gc_mean_reversion.convergence_trigger`). Nulls not
            expected here -- upstream signal code is documented to already
            resolve nulls to False before this point (same convention as
            `backtest.events.detect_events`'s `triggers` argument) -- but
            any that slip through are treated as False, not propagated.
        prices, timestamps: the full underlying bar series (e.g. GC's own
            close and timestamps), sorted ascending by `timestamps`, same
            length as `convergence_triggers`.
        max_horizon_seconds: maximum holding time, in seconds, before a
            "timeout" exit. Must be > 0.

    Returns:
        A `pl.DataFrame`, one row per event in `event_timestamps` order,
        columns: `entry_timestamp`, `exit_timestamp` (nullable),
        `exit_reason` (`"converged"` / `"timeout"` / `"undefined"`),
        `holding_seconds` (nullable, >= 0, float), `return` (nullable,
        simple return, entry price to exit price).

    Raises:
        ValueError: if `prices`/`timestamps`/`convergence_triggers` lengths
            mismatch, if `timestamps` is not sorted ascending, or if
            `max_horizon_seconds <= 0`.
    """
    _validate(prices, convergence_triggers, timestamps)
    if max_horizon_seconds <= 0:
        raise ValueError(f"max_horizon_seconds must be > 0, got {max_horizon_seconds}")

    if len(event_timestamps) == 0:
        return _empty_frame(timestamps)

    n = len(timestamps)
    trigger_np = convergence_triggers.fill_null(False).to_numpy()
    price_np = prices.to_numpy()
    ts_list = timestamps.to_list()
    event_ts_list = event_timestamps.to_list()

    entry_idx = timestamps.search_sorted(event_timestamps, side="left").to_numpy()
    window_end = _shift_timestamps(event_timestamps, max_horizon_seconds)
    # (t, t+h]: strictly after entry, at or before the horizon boundary.
    lo_idx = timestamps.search_sorted(event_timestamps, side="right").to_numpy()
    hi_idx = timestamps.search_sorted(window_end, side="right").to_numpy() - 1
    # First observation at or after t+h -- forward_return's own convention,
    # reused verbatim for the timeout fallback (see docstring).
    timeout_idx = timestamps.search_sorted(window_end, side="left").to_numpy()

    exit_timestamps: list = []
    exit_reasons: list[str] = []
    holding_seconds: list[float | None] = []
    returns: list[float | None] = []

    for i in range(len(event_ts_list)):
        entry_ts = event_ts_list[i]
        entry_price = price_np[entry_idx[i]]

        lo, hi = lo_idx[i], hi_idx[i]
        converged_idx = None
        if hi >= lo:
            hits = np.nonzero(trigger_np[lo : hi + 1])[0]
            if len(hits) > 0:
                converged_idx = lo + int(hits[0])

        if converged_idx is not None:
            exit_idx = converged_idx
            exit_reasons.append("converged")
        elif timeout_idx[i] < n:
            exit_idx = int(timeout_idx[i])
            exit_reasons.append("timeout")
        else:
            exit_timestamps.append(None)
            holding_seconds.append(None)
            returns.append(None)
            exit_reasons.append("undefined")
            continue

        exit_ts = ts_list[exit_idx]
        exit_price = price_np[exit_idx]
        exit_timestamps.append(exit_ts)
        holding_seconds.append(_elapsed_seconds(entry_ts, exit_ts))
        returns.append(float(exit_price / entry_price - 1))

    return pl.DataFrame(
        {
            "entry_timestamp": pl.Series(event_ts_list, dtype=timestamps.dtype),
            "exit_timestamp": pl.Series(exit_timestamps, dtype=timestamps.dtype),
            "exit_reason": exit_reasons,
            "holding_seconds": holding_seconds,
            "return": returns,
        }
    )


def _validate(prices: pl.Series, convergence_triggers: pl.Series, timestamps: pl.Series) -> None:
    lengths = {len(prices), len(convergence_triggers), len(timestamps)}
    if len(lengths) != 1:
        raise ValueError(
            f"prices, convergence_triggers, timestamps must have equal length, got "
            f"{len(prices)}, {len(convergence_triggers)}, {len(timestamps)}"
        )
    if not timestamps.is_sorted():
        raise ValueError("timestamps must be sorted ascending")


def _empty_frame(timestamps: pl.Series) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "entry_timestamp": pl.Series([], dtype=timestamps.dtype),
            "exit_timestamp": pl.Series([], dtype=timestamps.dtype),
            "exit_reason": pl.Series([], dtype=pl.Utf8),
            "holding_seconds": pl.Series([], dtype=pl.Float64),
            "return": pl.Series([], dtype=pl.Float64),
        }
    )


def _elapsed_seconds(entry_ts, exit_ts) -> float:
    if isinstance(entry_ts, datetime):
        return (exit_ts - entry_ts).total_seconds()
    return float(exit_ts - entry_ts)


def _shift_timestamps(timestamps: pl.Series, delta_seconds: int) -> pl.Series:
    """Return `timestamps` offset by `delta_seconds`. Mirrors
    `features.returns._shift_timestamps` (not imported directly since that
    helper is private to that module) -- used here only for the (t, t+h]
    window boundary lookups, not for any return calculation."""
    if isinstance(timestamps.dtype, pl.Datetime):
        name = timestamps.name or "__ts__"
        return (
            timestamps.rename(name)
            .to_frame()
            .select((pl.col(name) + pl.duration(seconds=delta_seconds)).alias(name))
            .to_series()
        )
    return timestamps + delta_seconds
