from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import polars as pl
import pytest

from trading_research.features.returns import (
    forward_return,
    log_return,
    simple_return,
    trailing_return,
)

# ---------------------------------------------------------------------------
# simple_return / log_return
# ---------------------------------------------------------------------------


def test_simple_return_known_values():
    prices = pl.Series([100.0, 110.0, 99.0])
    result = simple_return(prices).to_list()

    assert result[0] is None
    assert result[1] == pytest.approx(0.10)
    assert result[2] == pytest.approx(-0.1)


def test_log_return_known_values():
    prices = pl.Series([100.0, 110.0, 99.0])
    result = log_return(prices).to_list()

    assert result[0] is None
    assert result[1] == pytest.approx(math.log(110.0 / 100.0))
    assert result[2] == pytest.approx(math.log(99.0 / 110.0))


def test_simple_return_preserves_length():
    prices = pl.Series([100.0, 101.0, 102.0, 103.0])
    assert len(simple_return(prices)) == len(prices)


def test_log_return_single_element_is_null():
    result = log_return(pl.Series([100.0])).to_list()
    assert result == [None]


# ---------------------------------------------------------------------------
# trailing_return / forward_return -- gapped timestamps
# ---------------------------------------------------------------------------
#
# Mirrors the real ohlcv-1s data: bars only exist when a trade occurs, so
# second :03 is missing here (timestamps jump 2 -> 4). This is the exact
# shape that breaks row-offset (`shift(n)`) arithmetic: at ts=2 (row index
# 2), "2 rows forward" lands on row 4 (ts=5), but the correct asof answer
# for horizon_seconds=2 is the first observation at or after ts=4, which is
# row 3 (ts=4, price=104) -- one row earlier than the naive answer.
TIMESTAMPS = pl.Series([0, 1, 2, 4, 5])
PRICES = pl.Series([100.0, 101.0, 102.0, 104.0, 105.0])


def test_trailing_return_asof_correct_across_gap():
    # lookback=2 at t=4 (row 3): target = 4 - 2 = 2, whose latest
    # at-or-before observation is row 2 (ts=2, price=102). A naive
    # row-offset (row 3 - 2 = row 1, ts=1, price=101) would be wrong.
    result = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=2, kind="simple")
    assert result[3] == pytest.approx(104.0 / 102.0 - 1)


def test_trailing_return_all_anchors_simple_and_log():
    simple = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=2, kind="simple")
    log = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=2, kind="log")

    # t=0 (target=-2) and t=1 (target=-1): no observation at or before
    # target -> null.
    assert simple[0] is None
    assert simple[1] is None

    # t=2 (target=0): anchor is row 0 (ts=0, price=100).
    assert simple[2] == pytest.approx(102.0 / 100.0 - 1)
    assert log[2] == pytest.approx(math.log(102.0 / 100.0))

    # t=4 (target=2): anchor is row 2 (ts=2, price=102).
    assert simple[3] == pytest.approx(104.0 / 102.0 - 1)
    assert log[3] == pytest.approx(math.log(104.0 / 102.0))

    # t=5 (target=3): latest observation at or before ts=3 is row 2
    # (ts=2, price=102) since ts=4 is after the target.
    assert simple[4] == pytest.approx(105.0 / 102.0 - 1)
    assert log[4] == pytest.approx(math.log(105.0 / 102.0))


def test_forward_return_asof_correct_across_gap():
    # horizon=2 at t=2 (row 2): target = 2 + 2 = 4, whose earliest
    # at-or-after observation is row 3 (ts=4, price=104). A naive
    # row-offset (row 2 + 2 = row 4, ts=5, price=105) would be wrong.
    result = forward_return(PRICES, TIMESTAMPS, horizon_seconds=2, kind="simple")
    assert result[2] == pytest.approx(104.0 / 102.0 - 1)


def test_forward_return_all_targets_simple_and_log():
    simple = forward_return(PRICES, TIMESTAMPS, horizon_seconds=2, kind="simple")
    log = forward_return(PRICES, TIMESTAMPS, horizon_seconds=2, kind="log")

    # t=0 (target=2): row 2 (ts=2, price=102).
    assert simple[0] == pytest.approx(102.0 / 100.0 - 1)
    assert log[0] == pytest.approx(math.log(102.0 / 100.0))

    # t=1 (target=3): earliest observation at or after ts=3 is row 3
    # (ts=4, price=104), since ts=3 doesn't exist.
    assert simple[1] == pytest.approx(104.0 / 101.0 - 1)
    assert log[1] == pytest.approx(math.log(104.0 / 101.0))

    # t=4 (target=6) and t=5 (target=7): no observation at or after
    # target -> null (series ends at ts=5).
    assert simple[3] is None
    assert simple[4] is None


def test_trailing_return_insufficient_history_is_null_not_error():
    result = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=1000)
    assert result.to_list() == [None] * len(PRICES)


def test_forward_return_insufficient_future_is_null_not_error():
    result = forward_return(PRICES, TIMESTAMPS, horizon_seconds=1000)
    assert result.to_list() == [None] * len(PRICES)


def test_trailing_return_single_element_is_null():
    result = trailing_return(pl.Series([100.0]), pl.Series([0]), lookback_seconds=1)
    assert result.to_list() == [None]


def test_forward_return_single_element_is_null():
    result = forward_return(pl.Series([100.0]), pl.Series([0]), horizon_seconds=1)
    assert result.to_list() == [None]


def test_trailing_return_empty_series():
    result = trailing_return(pl.Series([], dtype=pl.Float64), pl.Series([], dtype=pl.Int64), lookback_seconds=2)
    assert len(result) == 0


def test_forward_return_empty_series():
    result = forward_return(pl.Series([], dtype=pl.Float64), pl.Series([], dtype=pl.Int64), horizon_seconds=2)
    assert len(result) == 0


def test_trailing_return_unsorted_timestamps_raises():
    unsorted_ts = pl.Series([0, 2, 1, 4, 5])
    with pytest.raises(ValueError):
        trailing_return(PRICES, unsorted_ts, lookback_seconds=2)


def test_forward_return_unsorted_timestamps_raises():
    unsorted_ts = pl.Series([0, 2, 1, 4, 5])
    with pytest.raises(ValueError):
        forward_return(PRICES, unsorted_ts, horizon_seconds=2)


def test_trailing_return_mismatched_lengths_raises():
    with pytest.raises(ValueError):
        trailing_return(PRICES, pl.Series([0, 1, 2]), lookback_seconds=2)


def test_forward_return_mismatched_lengths_raises():
    with pytest.raises(ValueError):
        forward_return(PRICES, pl.Series([0, 1, 2]), horizon_seconds=2)


def test_trailing_return_preserves_length():
    result = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=2)
    assert len(result) == len(PRICES)


def test_forward_return_preserves_length():
    result = forward_return(PRICES, TIMESTAMPS, horizon_seconds=2)
    assert len(result) == len(PRICES)


# ---------------------------------------------------------------------------
# Datetime timestamps (the real curated data uses `pl.Datetime` columns,
# not raw integer seconds).
# ---------------------------------------------------------------------------


def test_trailing_return_with_datetime_timestamps():
    base = datetime(2024, 1, 1, 9, 30, 0, tzinfo=timezone.utc)
    offsets = [0, 1, 2, 4, 5]
    datetime_ts = pl.Series([base + timedelta(seconds=o) for o in offsets])

    result = trailing_return(PRICES, datetime_ts, lookback_seconds=2, kind="simple")

    assert result[0] is None
    assert result[1] is None
    assert result[3] == pytest.approx(104.0 / 102.0 - 1)


def test_forward_return_with_datetime_timestamps():
    base = datetime(2024, 1, 1, 9, 30, 0, tzinfo=timezone.utc)
    offsets = [0, 1, 2, 4, 5]
    datetime_ts = pl.Series([base + timedelta(seconds=o) for o in offsets])

    result = forward_return(PRICES, datetime_ts, horizon_seconds=2, kind="simple")

    assert result[2] == pytest.approx(104.0 / 102.0 - 1)
    assert result[3] is None
    assert result[4] is None


# ---------------------------------------------------------------------------
# Session-awareness (ADR-0007) -- opt-in via `session_ids`.
# ---------------------------------------------------------------------------
#
# Same TIMESTAMPS/PRICES fixture as above (gaps at ts=3). We introduce a
# session boundary between ts=2 and ts=4 (rows 2 and 3) -- i.e. a session
# split lands exactly where the trailing/forward window tests above
# previously crossed only an *ordinary* gap, not a session boundary. This
# directly demonstrates the opt-in behavior change: the same window that
# was non-null without `session_ids` becomes null once the anchor/future
# observation is shown to be in a different session.

SESSION_IDS = pl.Series([0, 0, 0, 1, 1])  # boundary between row 2 (ts=2) and row 3 (ts=4)


def test_trailing_return_null_when_anchor_crosses_session_boundary():
    # Without session_ids: t=4 (row 3), lookback=2 -> anchor row 2 (ts=2,
    # price=102) -- non-null (see test_trailing_return_asof_correct_across_gap).
    without_sessions = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=2, kind="simple")
    assert without_sessions[3] is not None

    # With session_ids: row 3 is session 1, its anchor (row 2) is session 0
    # -- crosses the boundary -> must now be null.
    with_sessions = trailing_return(
        PRICES, TIMESTAMPS, lookback_seconds=2, kind="simple", session_ids=SESSION_IDS
    )
    assert with_sessions[3] is None


def test_trailing_return_unaffected_within_single_session():
    # t=2 (row 2), lookback=2 -> anchor row 0 (ts=0, price=100). Rows 0-2
    # are all session 0 -- no boundary crossed, so passing session_ids
    # changes nothing here.
    without_sessions = trailing_return(PRICES, TIMESTAMPS, lookback_seconds=2, kind="simple")
    with_sessions = trailing_return(
        PRICES, TIMESTAMPS, lookback_seconds=2, kind="simple", session_ids=SESSION_IDS
    )
    assert with_sessions[2] == pytest.approx(without_sessions[2])
    assert with_sessions[2] is not None


def test_forward_return_null_when_future_crosses_session_boundary():
    # Without session_ids: t=2 (row 2), horizon=2 -> future row 3 (ts=4,
    # price=104) -- non-null (see test_forward_return_asof_correct_across_gap).
    without_sessions = forward_return(PRICES, TIMESTAMPS, horizon_seconds=2, kind="simple")
    assert without_sessions[2] is not None

    # With session_ids: row 2 is session 0, its future match (row 3) is
    # session 1 -- crosses the boundary -> must now be null.
    with_sessions = forward_return(
        PRICES, TIMESTAMPS, horizon_seconds=2, kind="simple", session_ids=SESSION_IDS
    )
    assert with_sessions[2] is None


def test_forward_return_unaffected_within_single_session():
    # t=3 (row 3, ts=4), horizon=1 -> future row 4 (ts=5, price=105). Rows
    # 3-4 are both session 1 -- no boundary crossed.
    without_sessions = forward_return(PRICES, TIMESTAMPS, horizon_seconds=1, kind="simple")
    with_sessions = forward_return(
        PRICES, TIMESTAMPS, horizon_seconds=1, kind="simple", session_ids=SESSION_IDS
    )
    assert with_sessions[3] == pytest.approx(without_sessions[3])
    assert with_sessions[3] is not None


def test_trailing_return_session_ids_mismatched_length_raises():
    with pytest.raises(ValueError):
        trailing_return(
            PRICES, TIMESTAMPS, lookback_seconds=2, session_ids=pl.Series([0, 0, 1])
        )


def test_forward_return_session_ids_mismatched_length_raises():
    with pytest.raises(ValueError):
        forward_return(
            PRICES, TIMESTAMPS, horizon_seconds=2, session_ids=pl.Series([0, 0, 1])
        )
