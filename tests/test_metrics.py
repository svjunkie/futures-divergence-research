from __future__ import annotations

import math

import polars as pl
import pytest

from trading_research.backtest.metrics import event_study_summary

# ---------------------------------------------------------------------------
# Test A: hand-computable mean/median/win-probability/std/CI/quantiles.
#
# Regularly spaced bars (10s apart), highs == lows == closes (no intrabar
# spike) so MFE/MAE reduce to the same value as the forward return -- this
# isolates the summary-statistics logic from the MFE/MAE window-scanning
# logic (covered separately in Test B). A 4th event at the very last
# timestamp (t=60) has no bar 10s later, so its forward return is null and
# it must be excluded from n and from every other statistic.
# ---------------------------------------------------------------------------

_TS_A = pl.Series([0, 10, 20, 30, 40, 50, 60])
_CLOSE_A = pl.Series([100.0, 110.0, 100.0, 90.0, 100.0, 120.0, 100.0])


def test_event_study_summary_hand_computable_stats():
    event_timestamps = pl.Series([0, 20, 40, 60])  # t=60 has no forward bar

    result = event_study_summary(
        event_timestamps=event_timestamps,
        prices=_CLOSE_A,
        highs=_CLOSE_A,
        lows=_CLOSE_A,
        timestamps=_TS_A,
        horizons_seconds=[10],
    )

    row = result.row(0, named=True)

    # Returns by hand:
    #   t=0  -> 10:  110/100 - 1 =  0.10
    #   t=20 -> 30:   90/100 - 1 = -0.10
    #   t=40 -> 50:  120/100 - 1 =  0.20
    #   t=60 -> (no bar at/after t=70) -> null, excluded
    assert row["horizon_seconds"] == 10
    assert row["n"] == 3

    assert row["mean_return"] == pytest.approx(0.2 / 3)
    assert row["median_return"] == pytest.approx(0.10)
    assert row["win_probability"] == pytest.approx(2 / 3)

    # std (ddof=1) of [0.10, -0.10, 0.20], mean = 0.2/3:
    mean = 0.2 / 3
    variance = ((0.10 - mean) ** 2 + (-0.10 - mean) ** 2 + (0.20 - mean) ** 2) / 2
    expected_std = math.sqrt(variance)
    assert row["std_return"] == pytest.approx(expected_std)

    half_width = 1.96 * expected_std / math.sqrt(3)
    assert row["ci_low"] == pytest.approx(mean - half_width)
    assert row["ci_high"] == pytest.approx(mean + half_width)

    # numpy "linear" percentile of sorted [-0.10, 0.10, 0.20]:
    assert row["p10"] == pytest.approx(-0.06)
    assert row["p25"] == pytest.approx(0.00)
    assert row["p75"] == pytest.approx(0.15)
    assert row["p90"] == pytest.approx(0.18)

    # highs == lows == closes here -> MFE/MAE collapse to the same value as
    # the forward return itself.
    assert row["mfe_mean"] == pytest.approx(mean)
    assert row["mae_mean"] == pytest.approx(mean)


# ---------------------------------------------------------------------------
# Test B: MFE/MAE window scanning across multiple bars, with highs/lows that
# diverge from the close series (the interesting case Test A intentionally
# avoids).
# ---------------------------------------------------------------------------


def test_event_study_summary_mfe_mae_scans_full_window():
    timestamps = pl.Series([0, 10, 20, 30])
    closes = pl.Series([100.0, 105.0, 110.0, 95.0])
    highs = pl.Series([100.0, 108.0, 115.0, 96.0])
    lows = pl.Series([100.0, 103.0, 107.0, 90.0])

    result = event_study_summary(
        event_timestamps=pl.Series([0]),
        prices=closes,
        highs=highs,
        lows=lows,
        timestamps=timestamps,
        horizons_seconds=[30],
    )

    row = result.row(0, named=True)

    # Window (0, 30] covers bars at t=10,20,30: highs=[108,115,96],
    # lows=[103,107,90]. Entry price = close(0) = 100.
    assert row["n"] == 1
    assert row["mean_return"] == pytest.approx(95.0 / 100.0 - 1)  # -0.05
    assert row["median_return"] == pytest.approx(-0.05)
    assert row["win_probability"] == pytest.approx(0.0)
    assert row["mfe_mean"] == pytest.approx(115.0 / 100.0 - 1)  # max high = 115
    assert row["mae_mean"] == pytest.approx(90.0 / 100.0 - 1)  # min low = 90

    # n=1 -> sample std (ddof=1) and the CI built from it are undefined.
    assert math.isnan(row["std_return"])
    assert math.isnan(row["ci_low"])
    assert math.isnan(row["ci_high"])

    # A single-value distribution's percentiles are all that value.
    for q in ("p10", "p25", "p75", "p90"):
        assert row[q] == pytest.approx(-0.05)


# ---------------------------------------------------------------------------
# No events -> empty-but-shaped result (n=0, NaN stats), not an error.
# ---------------------------------------------------------------------------


def test_event_study_summary_no_events_is_empty_not_error():
    result = event_study_summary(
        event_timestamps=pl.Series([], dtype=pl.Int64),
        prices=_CLOSE_A,
        highs=_CLOSE_A,
        lows=_CLOSE_A,
        timestamps=_TS_A,
        horizons_seconds=[10, 30],
    )

    assert result["horizon_seconds"].to_list() == [10, 30]
    assert result["n"].to_list() == [0, 0]
    assert all(math.isnan(v) for v in result["mean_return"].to_list())


# ---------------------------------------------------------------------------
# Multiple horizons in one call -> one row per horizon, in order given.
# ---------------------------------------------------------------------------


def test_event_study_summary_multiple_horizons_one_row_each():
    result = event_study_summary(
        event_timestamps=pl.Series([0, 20]),
        prices=_CLOSE_A,
        highs=_CLOSE_A,
        lows=_CLOSE_A,
        timestamps=_TS_A,
        horizons_seconds=[10, 20, 30],
    )

    assert result["horizon_seconds"].to_list() == [10, 20, 30]
    assert len(result) == 3


# ---------------------------------------------------------------------------
# Validation.
# ---------------------------------------------------------------------------


def test_event_study_summary_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        event_study_summary(
            event_timestamps=pl.Series([0]),
            prices=pl.Series([100.0, 101.0]),
            highs=pl.Series([100.0]),
            lows=pl.Series([100.0]),
            timestamps=pl.Series([0, 10]),
            horizons_seconds=[10],
        )


def test_event_study_summary_raises_on_unsorted_timestamps():
    with pytest.raises(ValueError):
        event_study_summary(
            event_timestamps=pl.Series([0]),
            prices=pl.Series([100.0, 101.0, 102.0]),
            highs=pl.Series([100.0, 101.0, 102.0]),
            lows=pl.Series([100.0, 101.0, 102.0]),
            timestamps=pl.Series([0, 20, 10]),
            horizons_seconds=[10],
        )
