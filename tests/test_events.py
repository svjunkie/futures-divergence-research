from __future__ import annotations

from datetime import datetime, timedelta, timezone

import polars as pl
import pytest

from trading_research.backtest.events import detect_events

# ---------------------------------------------------------------------------
# A trigger that stays True for multiple consecutive bars fires only once,
# then fires again once the cooldown has elapsed (regardless of the trigger
# never going False in between).
# ---------------------------------------------------------------------------


def test_persistent_trigger_fires_once_then_again_after_cooldown():
    timestamps = pl.Series([0, 1, 2, 3, 10])
    triggers = pl.Series([True, True, True, True, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=5)

    # t=1,2,3 are within 5s of the t=0 event -> suppressed. t=10 is 10s
    # after t=0 (>= cooldown) and the trigger is still True -> fires again.
    assert result.to_list() == [0, 10]


# ---------------------------------------------------------------------------
# A trigger that goes True -> False -> True within the cooldown window does
# not produce a second event.
# ---------------------------------------------------------------------------


def test_trigger_off_then_on_within_cooldown_does_not_refire():
    timestamps = pl.Series([0, 1, 2, 3, 4])
    triggers = pl.Series([True, False, True, False, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=10)

    # All True bars after t=0 are within 10s of the last fired event.
    assert result.to_list() == [0]


def test_trigger_off_then_on_after_cooldown_refires():
    timestamps = pl.Series([0, 1, 2, 11, 12])
    triggers = pl.Series([True, False, False, False, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=10)

    # t=12 is 12s after t=0 (>= cooldown) -> fires again.
    assert result.to_list() == [0, 12]


# ---------------------------------------------------------------------------
# Boundary: exactly `cooldown_seconds` elapsed is sufficient to refire
# (">=", not ">"). One second short of the boundary is not sufficient.
# ---------------------------------------------------------------------------


def test_boundary_exactly_cooldown_seconds_refires():
    timestamps = pl.Series([0, 5])
    triggers = pl.Series([True, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=5)

    assert result.to_list() == [0, 5]


def test_boundary_one_second_short_of_cooldown_does_not_refire():
    timestamps = pl.Series([0, 4])
    triggers = pl.Series([True, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=5)

    assert result.to_list() == [0]


# ---------------------------------------------------------------------------
# No triggers at all -> no events. All triggers True with cooldown=0 -> every
# bar fires (degenerate case, sanity check).
# ---------------------------------------------------------------------------


def test_no_triggers_produces_no_events():
    timestamps = pl.Series([0, 1, 2, 3])
    triggers = pl.Series([False, False, False, False])

    result = detect_events(triggers, timestamps, cooldown_seconds=5)

    assert result.to_list() == []


def test_zero_cooldown_fires_every_triggered_bar():
    timestamps = pl.Series([0, 1, 2, 3])
    triggers = pl.Series([True, True, True, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=0)

    assert result.to_list() == [0, 1, 2, 3]


# ---------------------------------------------------------------------------
# Null triggers are treated as not-triggered (defensive; upstream signal code
# is documented to already resolve nulls to False, but detect_events should
# not error or misbehave if a null slips through).
# ---------------------------------------------------------------------------


def test_null_triggers_treated_as_false():
    timestamps = pl.Series([0, 1, 2])
    triggers = pl.Series([None, True, None], dtype=pl.Boolean)

    result = detect_events(triggers, timestamps, cooldown_seconds=5)

    assert result.to_list() == [1]


# ---------------------------------------------------------------------------
# Datetime timestamps (the real curated data uses `pl.Datetime` columns).
# ---------------------------------------------------------------------------


def test_detect_events_with_datetime_timestamps():
    base = datetime(2024, 1, 1, 9, 30, 0, tzinfo=timezone.utc)
    offsets = [0, 1, 2, 3, 10]
    timestamps = pl.Series([base + timedelta(seconds=o) for o in offsets])
    triggers = pl.Series([True, True, True, True, True])

    result = detect_events(triggers, timestamps, cooldown_seconds=5)

    assert result.to_list() == [
        base,
        base + timedelta(seconds=10),
    ]


# ---------------------------------------------------------------------------
# Validation.
# ---------------------------------------------------------------------------


def test_detect_events_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        detect_events(pl.Series([True, False]), pl.Series([0, 1, 2]), cooldown_seconds=5)


def test_detect_events_raises_on_unsorted_timestamps():
    with pytest.raises(ValueError):
        detect_events(
            pl.Series([True, True, True]),
            pl.Series([0, 2, 1]),
            cooldown_seconds=5,
        )


def test_detect_events_raises_on_negative_cooldown():
    with pytest.raises(ValueError):
        detect_events(pl.Series([True]), pl.Series([0]), cooldown_seconds=-1)
