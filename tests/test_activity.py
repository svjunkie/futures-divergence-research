from __future__ import annotations

from datetime import datetime, timedelta, timezone

import polars as pl
import pytest

from trading_research.features.activity import rolling_volume

# Mirrors test_returns.py's gappy fixture: bars only exist when a trade
# occurs, so second :03 is missing here (timestamps jump 2 -> 4). This is
# the exact shape that breaks row-offset (`shift(n)`) arithmetic.
TIMESTAMPS = pl.Series([0, 1, 2, 4, 5])
VOLUMES = pl.Series([10.0, 5.0, 7.0, 3.0, 9.0])


def test_rolling_volume_asof_correct_across_gap():
    # window_seconds=2 at t=4 (row 3): target = 4 - 2 = 2. Window is
    # (2, 4] -- the bar at ts=2 (volume 7) is EXCLUDED (target is an open
    # boundary), so the window contains only row 3 itself (volume 3). A
    # naive row-offset ("2 rows back") would incorrectly include row 1
    # (ts=1, volume 5).
    result = rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=2)
    assert result[3] == pytest.approx(3.0)


def test_rolling_volume_known_values():
    result = rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=2).to_list()

    # t=0 (target=-2): window (-2, 0] -> only row 0. sum=10.
    assert result[0] == pytest.approx(10.0)
    # t=1 (target=-1): window (-1, 1] -> rows 0,1. sum=10+5=15.
    assert result[1] == pytest.approx(15.0)
    # t=2 (target=0): window (0, 2] -> rows 1,2 (row 0 at ts=0 excluded,
    # boundary is open). sum=5+7=12.
    assert result[2] == pytest.approx(12.0)
    # t=4 (target=2): window (2, 4] -> row 3 only (row 2 at ts=2 excluded).
    assert result[3] == pytest.approx(3.0)
    # t=5 (target=3): window (3, 5] -> rows 3,4. sum=3+9=12.
    assert result[4] == pytest.approx(12.0)


def test_rolling_volume_own_row_always_included():
    # A single-row window still sums to at least that row's own volume,
    # regardless of history.
    result = rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=1)
    assert result[0] == pytest.approx(10.0)


def test_rolling_volume_large_window_sums_entire_history():
    result = rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=1000)
    assert result.to_list() == pytest.approx([10.0, 15.0, 22.0, 25.0, 34.0])


def test_rolling_volume_preserves_length_and_alignment():
    result = rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=2)
    assert len(result) == len(VOLUMES)


def test_rolling_volume_single_element_series():
    result = rolling_volume(pl.Series([10.0]), pl.Series([0]), window_seconds=2)
    assert result.to_list() == pytest.approx([10.0])


def test_rolling_volume_empty_series():
    result = rolling_volume(
        pl.Series([], dtype=pl.Float64), pl.Series([], dtype=pl.Int64), window_seconds=2
    )
    assert len(result) == 0


def test_rolling_volume_mismatched_lengths_raises():
    with pytest.raises(ValueError):
        rolling_volume(VOLUMES, pl.Series([0, 1, 2]), window_seconds=2)


def test_rolling_volume_unsorted_timestamps_raises():
    unsorted_ts = pl.Series([0, 2, 1, 4, 5])
    with pytest.raises(ValueError):
        rolling_volume(VOLUMES, unsorted_ts, window_seconds=2)


def test_rolling_volume_rejects_nonpositive_window():
    with pytest.raises(ValueError):
        rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=0)
    with pytest.raises(ValueError):
        rolling_volume(VOLUMES, TIMESTAMPS, window_seconds=-5)


def test_rolling_volume_null_inside_window_propagates_to_null():
    volumes_with_null = pl.Series([10.0, None, 7.0, 3.0, 9.0])

    result = rolling_volume(volumes_with_null, TIMESTAMPS, window_seconds=2).to_list()

    # t=1's window (-1, 1] contains rows 0,1 -- row 1's own volume is null
    # -> null.
    assert result[1] is None
    # t=2's window (0, 2] contains rows 1,2 -- row 1's null is inside this
    # window too -> null, even though row 2 itself is non-null.
    assert result[2] is None
    # t=4's window (2, 4] contains only row 3 -- no null in range -> defined.
    assert result[3] == pytest.approx(3.0)


def test_rolling_volume_with_datetime_timestamps():
    base = datetime(2024, 1, 1, 9, 30, 0, tzinfo=timezone.utc)
    offsets = [0, 1, 2, 4, 5]
    datetime_ts = pl.Series([base + timedelta(seconds=o) for o in offsets])

    result = rolling_volume(VOLUMES, datetime_ts, window_seconds=2)

    assert result[3] == pytest.approx(3.0)
    assert result[4] == pytest.approx(12.0)
