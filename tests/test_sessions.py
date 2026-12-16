from __future__ import annotations

from datetime import datetime, timedelta, timezone

import polars as pl
import pytest

from trading_research.data.sessions import session_id, time_of_day_bucket


def test_session_id_single_large_gap_produces_two_sessions():
    # Closely spaced timestamps (1s apart) except one 100s gap in the middle.
    timestamps = pl.Series([0, 1, 2, 102, 103, 104])
    result = session_id(timestamps, min_gap_seconds=10).to_list()

    assert result == [0, 0, 0, 1, 1, 1]


def test_session_id_multiple_gaps_produce_multiple_sessions():
    # Gaps at two points -> three sessions.
    timestamps = pl.Series([0, 1, 2, 102, 103, 300, 301])
    result = session_id(timestamps, min_gap_seconds=10).to_list()

    assert result == [0, 0, 0, 1, 1, 2, 2]


def test_session_id_threshold_exactly_at_gap_is_same_session():
    # A gap of exactly min_gap_seconds stays within the same session
    # (inclusive boundary on the "same session" side -- only a gap
    # *strictly greater* than the threshold starts a new one).
    timestamps = pl.Series([0, 10])
    result = session_id(timestamps, min_gap_seconds=10).to_list()

    assert result == [0, 0]


def test_session_id_threshold_plus_one_starts_new_session():
    timestamps = pl.Series([0, 11])
    result = session_id(timestamps, min_gap_seconds=10).to_list()

    assert result == [0, 1]


def test_session_id_single_element_is_session_zero():
    result = session_id(pl.Series([0]), min_gap_seconds=10).to_list()
    assert result == [0]


def test_session_id_empty_series():
    result = session_id(pl.Series([], dtype=pl.Int64), min_gap_seconds=10)
    assert len(result) == 0


def test_session_id_unsorted_timestamps_raises():
    timestamps = pl.Series([0, 2, 1, 4])
    with pytest.raises(ValueError):
        session_id(timestamps, min_gap_seconds=10)


def test_session_id_non_positive_threshold_raises():
    timestamps = pl.Series([0, 1, 2])
    with pytest.raises(ValueError):
        session_id(timestamps, min_gap_seconds=0)
    with pytest.raises(ValueError):
        session_id(timestamps, min_gap_seconds=-5)


def test_session_id_preserves_length():
    timestamps = pl.Series([0, 1, 2, 102, 103])
    result = session_id(timestamps, min_gap_seconds=10)
    assert len(result) == len(timestamps)


def test_session_id_no_gaps_is_single_session():
    timestamps = pl.Series([0, 1, 2, 3, 4, 5])
    result = session_id(timestamps, min_gap_seconds=10).to_list()
    assert result == [0, 0, 0, 0, 0, 0]


def test_session_id_with_datetime_timestamps():
    base = datetime(2024, 1, 1, 9, 30, 0, tzinfo=timezone.utc)
    offsets = [0, 1, 2, 3700, 3701]  # ~1hr gap, mirroring the real daily halt
    datetime_ts = pl.Series([base + timedelta(seconds=o) for o in offsets])

    result = session_id(datetime_ts, min_gap_seconds=900).to_list()

    assert result == [0, 0, 0, 1, 1]


def test_session_id_dtype_is_int64():
    timestamps = pl.Series([0, 1, 2])
    result = session_id(timestamps, min_gap_seconds=10)
    assert result.dtype == pl.Int64


# --- time_of_day_bucket -----------------------------------------------------

# Mirrors configs/experiments/gc_ym_rsi_time_of_day_v001.yaml's
# regime.time_of_day_buckets_utc (EXP-004): US 13-20 UTC, London 7-13 UTC,
# Asian/overnight wraps 20-7 UTC.
_BOUNDARIES = {
    "us": (13, 20),
    "london": (7, 13),
    "asian_overnight": (20, 7),
}


def _ts(hour: int, minute: int = 0) -> datetime:
    return datetime(2024, 1, 1, hour, minute, tzinfo=timezone.utc)


def test_time_of_day_bucket_labels_each_non_wrapping_bucket():
    timestamps = pl.Series([_ts(7), _ts(10), _ts(13), _ts(19)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES).to_list()
    assert result == ["london", "london", "us", "us"]


def test_time_of_day_bucket_london_lower_boundary_inclusive():
    timestamps = pl.Series([_ts(6), _ts(7)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES).to_list()
    assert result == ["asian_overnight", "london"]


def test_time_of_day_bucket_london_upper_boundary_exclusive():
    # Hour 12 is still "london" ([7, 13)); hour 13 rolls over to "us".
    timestamps = pl.Series([_ts(12), _ts(13)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES).to_list()
    assert result == ["london", "us"]


def test_time_of_day_bucket_us_upper_boundary_exclusive():
    # Hour 19 is still "us" ([13, 20)); hour 20 rolls over to the
    # wraparound "asian_overnight" bucket.
    timestamps = pl.Series([_ts(19), _ts(20)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES).to_list()
    assert result == ["us", "asian_overnight"]


def test_time_of_day_bucket_wraparound_covers_both_sides_of_midnight():
    # asian_overnight = [20, 24) union [0, 7) -- exercise hours on both
    # sides of the midnight wrap, plus its own boundaries.
    timestamps = pl.Series([_ts(20), _ts(23), _ts(0), _ts(6)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES).to_list()
    assert result == ["asian_overnight"] * 4


def test_time_of_day_bucket_unmatched_hour_is_null():
    # Boundaries that don't cover all 24 hours -- hour 5 falls outside.
    partial_boundaries = {"us": (13, 20)}
    timestamps = pl.Series([_ts(5), _ts(15)])
    result = time_of_day_bucket(timestamps, partial_boundaries).to_list()
    assert result == [None, "us"]


def test_time_of_day_bucket_preserves_length_and_dtype():
    timestamps = pl.Series([_ts(1), _ts(2), _ts(3)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES)
    assert len(result) == len(timestamps)
    assert result.dtype == pl.Utf8
    assert result.name == "time_of_day_bucket"


def test_time_of_day_bucket_minute_within_hour_does_not_affect_bucket():
    timestamps = pl.Series([_ts(13, 0), _ts(13, 59)])
    result = time_of_day_bucket(timestamps, _BOUNDARIES).to_list()
    assert result == ["us", "us"]
