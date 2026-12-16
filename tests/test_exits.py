from __future__ import annotations

from datetime import datetime, timedelta, timezone

import polars as pl
import pytest

from trading_research.backtest.exits import first_passage_exit
from trading_research.features.returns import forward_return

# ---------------------------------------------------------------------------
# Basic converge / timeout / undefined classification.
# ---------------------------------------------------------------------------


def test_converges_before_horizon():
    timestamps = pl.Series([0, 1, 2, 3, 10, 20])
    prices = pl.Series([100.0, 99.0, 98.0, 101.0, 103.0, 105.0])
    triggers = pl.Series([False, False, False, True, False, False])
    events = pl.Series([0])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=100)

    assert result["exit_reason"].to_list() == ["converged"]
    assert result["exit_timestamp"].to_list() == [3]
    assert result["holding_seconds"].to_list() == [3.0]
    assert result["return"].to_list() == pytest.approx([101.0 / 100.0 - 1])


def test_times_out_when_no_convergence_within_horizon():
    timestamps = pl.Series([0, 5, 10, 15, 20])
    prices = pl.Series([100.0, 99.0, 98.0, 97.0, 96.0])
    triggers = pl.Series([False, False, False, False, False])
    events = pl.Series([0])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=12)

    # First bar at or after t+12=12 is t=15.
    assert result["exit_reason"].to_list() == ["timeout"]
    assert result["exit_timestamp"].to_list() == [15]
    assert result["holding_seconds"].to_list() == [15.0]
    assert result["return"].to_list() == pytest.approx([97.0 / 100.0 - 1])


def test_undefined_when_no_future_observation_exists():
    timestamps = pl.Series([0, 5, 10])
    prices = pl.Series([100.0, 99.0, 98.0])
    triggers = pl.Series([False, False, False])
    events = pl.Series([10])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=100)

    assert result["exit_reason"].to_list() == ["undefined"]
    assert result["exit_timestamp"].to_list() == [None]
    assert result["holding_seconds"].to_list() == [None]
    assert result["return"].to_list() == [None]


# ---------------------------------------------------------------------------
# Convergence takes the *first* qualifying bar, not the last.
# ---------------------------------------------------------------------------


def test_takes_first_convergence_not_last():
    timestamps = pl.Series([0, 2, 4, 6, 8])
    prices = pl.Series([100.0, 100.5, 101.0, 101.5, 102.0])
    triggers = pl.Series([False, True, True, True, False])
    events = pl.Series([0])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=100)

    assert result["exit_timestamp"].to_list() == [2]
    assert result["exit_reason"].to_list() == ["converged"]


# ---------------------------------------------------------------------------
# Window boundary: (t, t+h] is half-open. A convergence exactly at the
# boundary counts; one bar past it does not (falls to timeout/undefined
# instead).
# ---------------------------------------------------------------------------


def test_convergence_exactly_at_horizon_boundary_counts():
    timestamps = pl.Series([0, 10])
    prices = pl.Series([100.0, 99.0])
    triggers = pl.Series([False, True])
    events = pl.Series([0])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=10)

    assert result["exit_reason"].to_list() == ["converged"]
    assert result["exit_timestamp"].to_list() == [10]


def test_trigger_at_entry_bar_itself_is_not_eligible():
    # The trigger is True at the entry bar (t=0), but convergence is only
    # evaluated strictly after entry -- an entry event fires precisely
    # because the divergence condition was NOT converged.
    timestamps = pl.Series([0, 5, 10])
    prices = pl.Series([100.0, 99.0, 98.0])
    triggers = pl.Series([True, False, False])
    events = pl.Series([0])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=10)

    assert result["exit_reason"].to_list() == ["timeout"]
    assert result["exit_timestamp"].to_list() == [10]


# ---------------------------------------------------------------------------
# When convergence never happens, the "timeout" row is identical to what
# forward_return reports at horizon_seconds=max_horizon_seconds -- this is
# the design invariant documented in the module docstring.
# ---------------------------------------------------------------------------


def test_timeout_return_matches_forward_return():
    timestamps = pl.Series(list(range(0, 200, 3)))
    prices = pl.Series([100.0 + 0.1 * i for i in range(len(timestamps))])
    triggers = pl.Series([False] * len(timestamps))
    events = pl.Series([timestamps[5], timestamps[20]])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=30)
    fwd = forward_return(prices, timestamps, horizon_seconds=30, kind="simple")

    entry_idx = [timestamps.to_list().index(e) for e in events.to_list()]
    expected = [fwd[i] for i in entry_idx]

    assert result["exit_reason"].to_list() == ["timeout", "timeout"]
    assert result["return"].to_list() == pytest.approx(expected)


# ---------------------------------------------------------------------------
# Multiple events, mixed outcomes.
# ---------------------------------------------------------------------------


def test_multiple_events_mixed_outcomes():
    timestamps = pl.Series([0, 5, 10, 15, 20, 100, 105, 110])
    prices = pl.Series([100.0, 99.0, 98.0, 97.5, 99.0, 200.0, 199.0, 205.0])
    triggers = pl.Series([False, False, False, False, True, False, False, True])
    events = pl.Series([0, 100])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=20)

    assert result["exit_reason"].to_list() == ["converged", "converged"]
    assert result["exit_timestamp"].to_list() == [20, 110]


# ---------------------------------------------------------------------------
# Datetime timestamps (the real curated data uses `pl.Datetime` columns).
# ---------------------------------------------------------------------------


def test_datetime_timestamps():
    base = datetime(2024, 1, 1, 9, 30, 0, tzinfo=timezone.utc)
    offsets = [0, 3, 6, 9, 12]
    timestamps = pl.Series([base + timedelta(seconds=o) for o in offsets])
    prices = pl.Series([100.0, 100.5, 101.0, 101.5, 102.0])
    triggers = pl.Series([False, False, True, False, False])
    events = pl.Series([base])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=60)

    assert result["exit_reason"].to_list() == ["converged"]
    assert result["exit_timestamp"].to_list() == [base + timedelta(seconds=6)]
    assert result["holding_seconds"].to_list() == [6.0]


# ---------------------------------------------------------------------------
# Empty events.
# ---------------------------------------------------------------------------


def test_empty_events_returns_empty_frame():
    timestamps = pl.Series([0, 1, 2])
    prices = pl.Series([100.0, 101.0, 102.0])
    triggers = pl.Series([False, False, False])
    events = pl.Series([], dtype=pl.Int64)

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=10)

    assert len(result) == 0
    assert result.columns == [
        "entry_timestamp",
        "exit_timestamp",
        "exit_reason",
        "holding_seconds",
        "return",
    ]


# ---------------------------------------------------------------------------
# Null convergence_triggers treated as not-converged (defensive).
# ---------------------------------------------------------------------------


def test_null_convergence_triggers_treated_as_false():
    timestamps = pl.Series([0, 5, 10])
    prices = pl.Series([100.0, 99.0, 98.0])
    triggers = pl.Series([False, None, False], dtype=pl.Boolean)
    events = pl.Series([0])

    result = first_passage_exit(events, triggers, prices, timestamps, max_horizon_seconds=10)

    assert result["exit_reason"].to_list() == ["timeout"]


# ---------------------------------------------------------------------------
# Validation.
# ---------------------------------------------------------------------------


def test_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        first_passage_exit(
            pl.Series([0]),
            pl.Series([False, True, False]),
            pl.Series([100.0, 101.0]),
            pl.Series([0, 1]),
            max_horizon_seconds=10,
        )


def test_raises_on_unsorted_timestamps():
    with pytest.raises(ValueError):
        first_passage_exit(
            pl.Series([0]),
            pl.Series([False, False, False]),
            pl.Series([100.0, 101.0, 102.0]),
            pl.Series([0, 2, 1]),
            max_horizon_seconds=10,
        )


def test_raises_on_non_positive_max_horizon():
    with pytest.raises(ValueError):
        first_passage_exit(
            pl.Series([0]),
            pl.Series([False]),
            pl.Series([100.0]),
            pl.Series([0]),
            max_horizon_seconds=0,
        )
