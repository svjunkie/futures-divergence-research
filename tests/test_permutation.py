from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import polars as pl

from trading_research.validation.permutation import permutation_null_summary


def _hourly_pool(hour: int, n: int, base: datetime) -> pl.Series:
    """`n` one-second-spaced timestamps, all within a single UTC hour-of-day
    bucket, so `random_time_control`'s hour-of-day matching is trivially
    satisfied against a same-hour reference set."""
    assert n <= 3600, "must fit within a single hour at 1s spacing"
    start = base.replace(hour=hour, minute=0, second=0, microsecond=0)
    return pl.Series([start + timedelta(seconds=i) for i in range(n)])


def test_reproducibility_given_fixed_seed():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    pool = _hourly_pool(hour=10, n=500, base=base)
    reference = pool.gather(list(range(100)))  # 100 events at hour 10

    rng = np.random.default_rng(7)
    fwd = rng.normal(loc=0.0, scale=1.0, size=len(pool))

    result_1 = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={60: fwd},
        all_timestamps_for_lookup=pool,
        n_permutations=25,
        seed=123,
    )
    result_2 = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={60: fwd},
        all_timestamps_for_lookup=pool,
        n_permutations=25,
        seed=123,
    )

    assert result_1["draws"].to_list() == result_2["draws"].to_list()
    assert result_1["null_mean"].to_list() == result_2["null_mean"].to_list()
    assert result_1["null_std"].to_list() == result_2["null_std"].to_list()


def test_different_seed_gives_different_draws():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    pool = _hourly_pool(hour=10, n=500, base=base)
    reference = pool.gather(list(range(100)))

    rng = np.random.default_rng(7)
    fwd = rng.normal(loc=0.0, scale=1.0, size=len(pool))

    result_a = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={60: fwd},
        all_timestamps_for_lookup=pool,
        n_permutations=25,
        seed=1,
    )
    result_b = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={60: fwd},
        all_timestamps_for_lookup=pool,
        n_permutations=25,
        seed=2,
    )

    assert result_a["draws"].to_list() != result_b["draws"].to_list()


def test_output_shape_and_columns():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    pool = _hourly_pool(hour=10, n=200, base=base)
    reference = pool.gather(list(range(20)))

    rng = np.random.default_rng(0)
    fwd_60 = rng.normal(size=len(pool))
    fwd_120 = rng.normal(size=len(pool))

    result = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={60: fwd_60, 120: fwd_120},
        all_timestamps_for_lookup=pool,
        observed_mean_by_horizon={60: 0.0, 120: 0.0},
        n_permutations=30,
        seed=0,
    )

    assert result.height == 2
    assert result["horizon_seconds"].to_list() == [60, 120]
    expected_columns = {
        "horizon_seconds",
        "n_permutations",
        "n_valid_draws",
        "n_per_draw",
        "null_mean",
        "null_std",
        "null_p50",
        "null_p90",
        "null_p95",
        "null_p99",
        "draws",
        "observed_mean",
        "p_value",
    }
    assert expected_columns.issubset(set(result.columns))
    assert result["n_per_draw"].to_list() == [20, 20]
    assert result["n_permutations"].to_list() == [30, 30]
    for draws in result["draws"].to_list():
        assert len(draws) == 30


def test_no_observed_mean_omits_pvalue_columns():
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    pool = _hourly_pool(hour=10, n=100, base=base)
    reference = pool.gather(list(range(10)))
    fwd = np.zeros(len(pool))

    result = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={30: fwd},
        all_timestamps_for_lookup=pool,
        n_permutations=10,
        seed=0,
    )

    assert "observed_mean" not in result.columns
    assert "p_value" not in result.columns


def test_extreme_observed_mean_is_rejected_by_null_distribution():
    """A 'strong artificial trend' sanity check: if the observed mean is far
    outside anything the noise-only null distribution could plausibly
    produce, the empirical p-value should be at (or very near) zero. A
    forward-return array with i.i.d. small-noise values around 0 stands in
    for a spurious/no-information series; an observed mean far in its tail
    (e.g. +10) should never be matched or exceeded by a same-size,
    same-hour-of-day random draw from that same noise pool."""
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    pool = _hourly_pool(hour=10, n=2000, base=base)
    reference = pool.gather(list(range(200)))

    rng = np.random.default_rng(42)
    fwd = rng.normal(loc=0.0, scale=1.0, size=len(pool))  # pure noise, mean ~0

    result = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={120: fwd},
        all_timestamps_for_lookup=pool,
        observed_mean_by_horizon={120: 10.0},  # far outside noise range
        n_permutations=200,
        seed=0,
    )

    row = result.row(0, named=True)
    assert row["p_value"] == 0.0
    assert abs(row["null_mean"]) < 0.5  # noise mean should be roughly 0, not exactly


def test_observed_mean_matching_null_mean_gives_moderate_pvalue():
    """Counterpoint to the extreme case above: if the 'observed' value is
    just the null distribution's own mean (i.e. indistinguishable from
    noise), the empirical p-value should land roughly in the middle of
    (0, 1), not near either extreme -- confirming the test doesn't always
    reject."""
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    pool = _hourly_pool(hour=10, n=2000, base=base)
    reference = pool.gather(list(range(200)))

    rng = np.random.default_rng(42)
    fwd = rng.normal(loc=0.0, scale=1.0, size=len(pool))

    prelim = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={120: fwd},
        all_timestamps_for_lookup=pool,
        n_permutations=200,
        seed=0,
    )
    null_mean = prelim.row(0, named=True)["null_mean"]

    result = permutation_null_summary(
        reference_event_timestamps=reference,
        available_timestamps=pool,
        precomputed_forward_returns_by_horizon={120: fwd},
        all_timestamps_for_lookup=pool,
        observed_mean_by_horizon={120: null_mean},
        n_permutations=200,
        seed=0,
    )

    p_value = result.row(0, named=True)["p_value"]
    assert 0.1 < p_value < 0.9
