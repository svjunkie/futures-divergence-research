from __future__ import annotations

import math

import polars as pl
import pytest

from trading_research.features.divergence import divergence


def _std2(a: float, b: float) -> float:
    """Sample std (ddof=1) of a 2-element window, closed form.

    For n=2, mean=(a+b)/2, both squared deviations equal ((a-b)/2)**2, so
    variance = (a-b)**2 / 2 (dividing the sum of 2 equal terms by n-1=1),
    and std = |a-b| / sqrt(2).
    """
    return abs(a - b) / math.sqrt(2)


# ---------------------------------------------------------------------------
# Basic case: GC (target) displaces down while YM (reference) displaces up.
# ---------------------------------------------------------------------------
#
# Synchronized timestamps (no gaps) so trailing_return's own asof lookup is
# trivial here -- this test is about the sign/magnitude of the divergence
# calculation and the causal-standardization lag, not cross-series
# alignment (see the gapped test below for that).

TARGET_TS = pl.Series([0, 1, 2, 3, 4])
TARGET_PRICES = pl.Series([100.0, 95.0, 85.0, 80.0, 60.0])
REFERENCE_TS = pl.Series([0, 1, 2, 3, 4])
REFERENCE_PRICES = pl.Series([100.0, 105.0, 108.0, 120.0, 121.0])


def test_divergence_reflects_opposite_displacement_with_correct_sign() -> None:
    result = divergence(
        TARGET_PRICES,
        TARGET_TS,
        REFERENCE_PRICES,
        REFERENCE_TS,
        lookback_seconds=2,
        standardize_window=2,
    ).to_list()

    # lookback_seconds=2 needs an anchor at t-2 -> null until t=2. The
    # standardizing volatility (window=2, then shifted by 1 for causality)
    # additionally needs 2 non-null raw-divergence observations strictly
    # before t, so only the final position (t=4) is non-null here.
    assert result[0] is None
    assert result[1] is None
    assert result[2] is None
    assert result[3] is None
    assert result[4] is not None

    # Hand-computable expected value at t=4:
    #   target trailing_return(t=4, anchor t=2) = log(60/85)
    #   reference trailing_return(t=4, anchor t=2) = log(121/108)
    #   raw_divergence(t=4) = the above difference
    #   standardizing vol = std([raw_divergence(t=2), raw_divergence(t=3)])
    #     (lagged by 1 bar so t=4's own raw_divergence is excluded)
    target_trail_2 = math.log(85.0 / 100.0)
    target_trail_3 = math.log(80.0 / 95.0)
    target_trail_4 = math.log(60.0 / 85.0)
    ref_trail_2 = math.log(108.0 / 100.0)
    ref_trail_3 = math.log(120.0 / 105.0)
    ref_trail_4 = math.log(121.0 / 108.0)

    rd2 = target_trail_2 - ref_trail_2
    rd3 = target_trail_3 - ref_trail_3
    rd4 = target_trail_4 - ref_trail_4

    expected = rd4 / _std2(rd2, rd3)
    assert result[4] == pytest.approx(expected)

    # Gold sold off hard while the Dow rallied -- the target-minus-reference
    # displacement should come out negative.
    assert result[4] < 0


def test_divergence_output_length_matches_target() -> None:
    result = divergence(
        TARGET_PRICES,
        TARGET_TS,
        REFERENCE_PRICES,
        REFERENCE_TS,
        lookback_seconds=2,
        standardize_window=2,
    )
    assert len(result) == len(TARGET_PRICES) == len(TARGET_TS)


# ---------------------------------------------------------------------------
# Gapped timestamps on both sides, with different tick patterns -- exercises
# asof correctness twice: once inside each series' own trailing_return, and
# once in the cross-series join_asof alignment.
# ---------------------------------------------------------------------------
#
# Target ticks: 0,1,2,4,5 (gap at 3). Reference ticks: 0,2,3,5 (different
# pattern -- gaps at 1 and 4). lookback_seconds=2.


def test_divergence_gapped_timestamps_pick_correct_reference_anchor() -> None:
    target_ts = pl.Series([0, 1, 2, 4, 5])
    target_prices = pl.Series([100.0, 101.0, 102.0, 103.0, 104.0])
    reference_ts = pl.Series([0, 2, 3, 5])
    reference_prices = pl.Series([200.0, 210.0, 220.0, 230.0])

    result = divergence(
        target_prices,
        target_ts,
        reference_prices,
        reference_ts,
        lookback_seconds=2,
        standardize_window=2,
    ).to_list()

    assert len(result) == len(target_ts)

    # Reference's own trailing_return(lookback=2) at its native ticks:
    #   ref ts=0 -> null (t-2=-2, no anchor)
    #   ref ts=2 -> anchor ts=0 -> log(210/200)
    #   ref ts=3 -> anchor: last ref ts <= 1 -> ts=0 -> log(220/200)
    #   ref ts=5 -> anchor: last ref ts <= 3 -> ts=3 -> log(230/220)
    #
    # Asof-aligned (backward) onto target timestamps:
    #   target ts=4 -> last ref ts <= 4 is ts=3, i.e. value log(220/200) --
    #   NOT ts=2's log(210/200) (which a naive "nearest" match might pick)
    #   and not ts=5 (which is in the future relative to target ts=4).
    #   target ts=5 -> exact match at ref ts=5 -> log(230/220).
    target_trail_2 = math.log(102.0 / 100.0)  # anchor target ts=0
    target_trail_4 = math.log(103.0 / 102.0)  # anchor target ts=2
    target_trail_5 = math.log(104.0 / 102.0)  # anchor target ts=2 (t-2=3 -> ts=2)

    ref_aligned_at_2 = math.log(210.0 / 200.0)  # ref anchor ts=0
    ref_aligned_at_4 = math.log(220.0 / 200.0)  # ref anchor ts=3, not ts=2
    ref_aligned_at_5 = math.log(230.0 / 220.0)  # ref anchor ts=5 (exact)

    rd_at_2 = target_trail_2 - ref_aligned_at_2
    rd_at_4 = target_trail_4 - ref_aligned_at_4
    rd_at_5 = target_trail_5 - ref_aligned_at_5

    # positions: [ts=0 (null), ts=1 (null), ts=2, ts=4, ts=5]
    assert result[0] is None
    assert result[1] is None

    # Standardizing vol at ts=5 (position 4) is lagged by 1 bar -> built
    # from raw_divergence at positions 2 and 3 (ts=2 and ts=4).
    expected_last = rd_at_5 / _std2(rd_at_2, rd_at_4)
    assert result[4] == pytest.approx(expected_last)

    # Position 2 (ts=2) and position 3 (ts=4) are null: the standardizing
    # window (2 trailing raw-divergence bars, then lagged by 1) is not yet
    # full for either.
    assert result[2] is None
    assert result[3] is None


# ---------------------------------------------------------------------------
# Insufficient trailing history at the start.
# ---------------------------------------------------------------------------


def test_divergence_insufficient_history_is_null() -> None:
    target_ts = pl.Series([0, 1])
    target_prices = pl.Series([100.0, 101.0])
    reference_ts = pl.Series([0, 1])
    reference_prices = pl.Series([100.0, 99.0])

    # lookback_seconds larger than the entire available range -> every
    # trailing_return anchor lookup fails -> every raw_divergence is null.
    result = divergence(
        target_prices,
        target_ts,
        reference_prices,
        reference_ts,
        lookback_seconds=5,
        standardize_window=2,
    ).to_list()

    assert result == [None, None]


# ---------------------------------------------------------------------------
# Target timestamp earlier than any reference observation.
# ---------------------------------------------------------------------------


def test_divergence_target_before_reference_start_is_null_not_error() -> None:
    target_ts = pl.Series([0, 1, 2])
    target_prices = pl.Series([100.0, 101.0, 102.0])
    reference_ts = pl.Series([10, 11, 12])
    reference_prices = pl.Series([50.0, 51.0, 52.0])

    result = divergence(
        target_prices,
        target_ts,
        reference_prices,
        reference_ts,
        lookback_seconds=1,
        standardize_window=2,
    )

    # No exception, and every position is null: no reference observation
    # exists at or before any of these target timestamps, so the
    # backward asof join has no match anywhere.
    assert result.to_list() == [None, None, None]
    assert len(result) == 3


# ---------------------------------------------------------------------------
# Output length/alignment matches target when target and reference have
# different lengths (common in practice -- GC and YM tick at different
# rates).
# ---------------------------------------------------------------------------


def test_divergence_length_matches_target_when_reference_is_shorter() -> None:
    target_ts = pl.Series([0, 1, 2, 3, 4])
    target_prices = pl.Series([100.0, 101.0, 102.0, 103.0, 104.0])
    reference_ts = pl.Series([0, 2, 4])
    reference_prices = pl.Series([200.0, 202.0, 204.0])

    result = divergence(
        target_prices,
        target_ts,
        reference_prices,
        reference_ts,
        lookback_seconds=2,
        standardize_window=2,
    )

    assert len(result) == 5


# ---------------------------------------------------------------------------
# Validation.
# ---------------------------------------------------------------------------


def test_divergence_raises_on_target_length_mismatch() -> None:
    with pytest.raises(ValueError):
        divergence(
            pl.Series([100.0, 101.0]),
            pl.Series([0, 1, 2]),
            REFERENCE_PRICES,
            REFERENCE_TS,
            lookback_seconds=2,
            standardize_window=2,
        )


def test_divergence_raises_on_reference_length_mismatch() -> None:
    with pytest.raises(ValueError):
        divergence(
            TARGET_PRICES,
            TARGET_TS,
            pl.Series([100.0, 101.0]),
            pl.Series([0, 1, 2]),
            lookback_seconds=2,
            standardize_window=2,
        )


def test_divergence_raises_on_unsorted_target_timestamps() -> None:
    with pytest.raises(ValueError):
        divergence(
            TARGET_PRICES,
            pl.Series([0, 2, 1, 3, 4]),
            REFERENCE_PRICES,
            REFERENCE_TS,
            lookback_seconds=2,
            standardize_window=2,
        )


def test_divergence_raises_on_unsorted_reference_timestamps() -> None:
    with pytest.raises(ValueError):
        divergence(
            TARGET_PRICES,
            TARGET_TS,
            REFERENCE_PRICES,
            pl.Series([0, 2, 1, 3, 4]),
            lookback_seconds=2,
            standardize_window=2,
        )


def test_divergence_raises_on_standardize_window_below_two() -> None:
    with pytest.raises(ValueError):
        divergence(
            TARGET_PRICES,
            TARGET_TS,
            REFERENCE_PRICES,
            REFERENCE_TS,
            lookback_seconds=2,
            standardize_window=1,
        )


# ---------------------------------------------------------------------------
# Session-awareness (ADR-0007) -- opt-in via target_session_ids/reference_session_ids.
# ---------------------------------------------------------------------------
#
# Existing (single-session) fixtures are unaffected when trivial (all-zero)
# session ids are passed -- there is no boundary anywhere, so the result
# must be identical to the no-session-args baseline.


def test_divergence_unaffected_within_single_session() -> None:
    trivial_target_sessions = pl.Series([0, 0, 0, 0, 0])
    trivial_reference_sessions = pl.Series([0, 0, 0, 0, 0])

    baseline = divergence(
        TARGET_PRICES, TARGET_TS, REFERENCE_PRICES, REFERENCE_TS,
        lookback_seconds=2, standardize_window=2,
    ).to_list()
    with_sessions = divergence(
        TARGET_PRICES, TARGET_TS, REFERENCE_PRICES, REFERENCE_TS,
        lookback_seconds=2, standardize_window=2,
        target_session_ids=trivial_target_sessions,
        reference_session_ids=trivial_reference_sessions,
    ).to_list()

    assert len(baseline) == len(with_sessions)
    for b, s in zip(baseline, with_sessions):
        if b is None:
            assert s is None
        else:
            assert s == pytest.approx(b)


# ---------------------------------------------------------------------------
# Cross-series session violation: GC (target) opens a new session before YM
# (reference) does. Target rows in the new session backward-asof-match a
# reference observation that's still in reference's *previous*, already-
# ended session -- the "Sunday-open GC vs. stale Friday-close YM" case
# ADR-0007 calls out. Detected by comparing each series' own session
# start/end *timestamps* (not raw integer session ids, which are numbered
# independently per series and have no cross-series meaning).
#
# Layout:
#   target session0: ts 0..7  (matches reference's session0 exactly)
#   target session1: ts 1000..1007            <- target opens here first
#   reference session0: ts 0..7
#   reference session1: ts 1005..1010          <- reference opens 5s later
#
# Target ts=1001..1004 fall in the gap where target has already started its
# new session but reference hasn't -- backward-asof still finds reference's
# stale session0 tail (ts=7), which ended (at 7) long before target's own
# session1 began (at 1000). That match must be nulled.

_CROSS_TARGET_TS = pl.Series([0, 1, 2, 3, 4, 5, 6, 7, 1000, 1001, 1002, 1003, 1004, 1005, 1006, 1007])
_CROSS_TARGET_PRICES = pl.Series(
    [200.0, 202.0, 204.0, 206.0, 208.0, 210.0, 212.0, 214.0, 500.0, 505.0, 510.0, 515.0, 520.0, 525.0, 530.0, 535.0]
)
_CROSS_TARGET_SESSIONS = pl.Series([0] * 8 + [1] * 8)

_CROSS_REFERENCE_TS = pl.Series([0, 1, 2, 3, 4, 5, 6, 7, 1005, 1006, 1007, 1008, 1009, 1010])
_CROSS_REFERENCE_PRICES = pl.Series(
    [100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 300.0, 301.0, 302.0, 303.0, 304.0, 305.0]
)
_CROSS_REFERENCE_SESSIONS = pl.Series([0] * 8 + [1] * 6)


def test_divergence_cross_series_session_violation_is_nulled() -> None:
    # Index 9 -> target ts=1001. Target's own trailing_return here IS valid
    # (anchored at ts=1000, same target session) -- so if this position
    # comes out null, it must be because of the *cross-series* reference
    # check specifically, not target's own within-series session logic.
    without_sessions = divergence(
        _CROSS_TARGET_PRICES, _CROSS_TARGET_TS, _CROSS_REFERENCE_PRICES, _CROSS_REFERENCE_TS,
        lookback_seconds=1, standardize_window=2,
    ).to_list()
    with_sessions = divergence(
        _CROSS_TARGET_PRICES, _CROSS_TARGET_TS, _CROSS_REFERENCE_PRICES, _CROSS_REFERENCE_TS,
        lookback_seconds=1, standardize_window=2,
        target_session_ids=_CROSS_TARGET_SESSIONS,
        reference_session_ids=_CROSS_REFERENCE_SESSIONS,
    ).to_list()

    # Directly demonstrates the opt-in behavior change: same data, same
    # index, non-null without session args -> null with them.
    assert without_sessions[9] is not None
    assert with_sessions[9] is None

    # The whole gap window (target session1 has started, reference hasn't
    # yet) is nulled under session-awareness.
    for i in (9, 10, 11, 12):
        assert with_sessions[i] is None


def test_divergence_session_args_must_be_supplied_together() -> None:
    with pytest.raises(ValueError):
        divergence(
            _CROSS_TARGET_PRICES, _CROSS_TARGET_TS, _CROSS_REFERENCE_PRICES, _CROSS_REFERENCE_TS,
            lookback_seconds=1, standardize_window=2,
            target_session_ids=_CROSS_TARGET_SESSIONS,
        )
    with pytest.raises(ValueError):
        divergence(
            _CROSS_TARGET_PRICES, _CROSS_TARGET_TS, _CROSS_REFERENCE_PRICES, _CROSS_REFERENCE_TS,
            lookback_seconds=1, standardize_window=2,
            reference_session_ids=_CROSS_REFERENCE_SESSIONS,
        )


def test_divergence_target_session_ids_length_mismatch_raises() -> None:
    with pytest.raises(ValueError):
        divergence(
            _CROSS_TARGET_PRICES, _CROSS_TARGET_TS, _CROSS_REFERENCE_PRICES, _CROSS_REFERENCE_TS,
            lookback_seconds=1, standardize_window=2,
            target_session_ids=pl.Series([0, 0, 1]),
            reference_session_ids=_CROSS_REFERENCE_SESSIONS,
        )


def test_divergence_reference_session_ids_length_mismatch_raises() -> None:
    with pytest.raises(ValueError):
        divergence(
            _CROSS_TARGET_PRICES, _CROSS_TARGET_TS, _CROSS_REFERENCE_PRICES, _CROSS_REFERENCE_TS,
            lookback_seconds=1, standardize_window=2,
            target_session_ids=_CROSS_TARGET_SESSIONS,
            reference_session_ids=pl.Series([0, 0, 1]),
        )
