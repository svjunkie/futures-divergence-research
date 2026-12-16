from __future__ import annotations

import math

import numpy as np
import pytest

from trading_research.validation.calibration import (
    brier_score,
    calibration_table,
    likelihood_ratio_test,
    log_loss,
)

# ---------------------------------------------------------------------------
# log_loss: hand-computable cases.
# ---------------------------------------------------------------------------


def test_log_loss_perfect_predictions_near_zero():
    y_true = np.array([1, 0, 1, 0])
    y_pred_proba = np.array([1.0, 0.0, 1.0, 0.0])

    result = log_loss(y_true, y_pred_proba)

    # Clipped to [1e-15, 1 - 1e-15], so not exactly 0, but tiny.
    assert 0.0 <= result < 1e-10


def test_log_loss_all_predictions_at_half_equals_ln2():
    y_true = np.array([1, 0, 1, 0, 1])
    y_pred_proba = np.full(5, 0.5)

    result = log_loss(y_true, y_pred_proba)

    # -log(0.5) = ln(2), regardless of y_true, when every prediction is 0.5.
    assert result == pytest.approx(math.log(2), abs=1e-12)


def test_log_loss_clipping_prevents_inf_on_confidently_wrong_prediction():
    y_true = np.array([0.0])
    y_pred_proba = np.array([1.0])  # confidently wrong

    result = log_loss(y_true, y_pred_proba)

    assert math.isfinite(result)
    # Clipped p = 1 - 1e-15 -> -log(1 - p) ~= 34.5. Compare against the same
    # floating-point clipped quantity (not the abstract 1e-15) since
    # `1.0 - (1.0 - 1e-15)` is not bit-exact due to float64 rounding.
    clipped_p = 1.0 - 1e-15
    assert result == pytest.approx(-math.log(1.0 - clipped_p), rel=1e-9)


def test_log_loss_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        log_loss(np.array([1, 0]), np.array([0.5, 0.5, 0.5]))


def test_log_loss_raises_on_non_binary_y_true():
    with pytest.raises(ValueError):
        log_loss(np.array([0, 1, 2]), np.array([0.1, 0.5, 0.9]))


def test_log_loss_accepts_boolean_y_true():
    y_true = np.array([True, False, True])
    y_pred_proba = np.array([0.9, 0.1, 0.8])

    result = log_loss(y_true, y_pred_proba)

    assert math.isfinite(result)
    assert result > 0.0


# ---------------------------------------------------------------------------
# brier_score: hand-computable cases.
# ---------------------------------------------------------------------------


def test_brier_score_perfect_predictions_is_zero():
    y_true = np.array([1, 0, 1, 0])
    y_pred_proba = np.array([1.0, 0.0, 1.0, 0.0])

    result = brier_score(y_true, y_pred_proba)

    assert result == pytest.approx(0.0, abs=1e-15)


def test_brier_score_all_predictions_at_half_is_quarter():
    y_true = np.array([1, 0, 1, 0, 1])
    y_pred_proba = np.full(5, 0.5)

    result = brier_score(y_true, y_pred_proba)

    # (0.5 - 1)^2 = (0.5 - 0)^2 = 0.25 for every element.
    assert result == pytest.approx(0.25, abs=1e-12)


def test_brier_score_no_clipping_needed_at_exact_endpoints():
    # Brier score is well-defined (finite) at p=0/1 unlike log_loss.
    y_true = np.array([0.0])
    y_pred_proba = np.array([1.0])

    result = brier_score(y_true, y_pred_proba)

    assert result == pytest.approx(1.0, abs=1e-15)


def test_brier_score_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        brier_score(np.array([1, 0]), np.array([0.5, 0.5, 0.5]))


def test_brier_score_raises_on_non_binary_y_true():
    with pytest.raises(ValueError):
        brier_score(np.array([0, 1, 5]), np.array([0.1, 0.5, 0.9]))


# ---------------------------------------------------------------------------
# calibration_table: synthetic well-calibrated input.
# ---------------------------------------------------------------------------


def test_calibration_table_perfectly_calibrated_synthetic_input():
    # 10 probability levels, 100 observations each. Within each level, the
    # true positive count is set to exactly level * 100 -- by construction,
    # realized_frequency == mean_predicted_proba in every bin.
    levels = np.linspace(0.05, 0.95, 10)
    y_true_parts = []
    y_pred_parts = []
    for level in levels:
        n_positive = round(level * 100)
        y_true_parts.append(np.array([1] * n_positive + [0] * (100 - n_positive)))
        y_pred_parts.append(np.full(100, level))
    y_true = np.concatenate(y_true_parts)
    y_pred_proba = np.concatenate(y_pred_parts)

    result = calibration_table(y_true, y_pred_proba, n_bins=10)

    assert result.height == 10
    assert result["n"].sum() == 1000
    assert result["n"].to_list() == [100] * 10
    # Bin index increases with predicted probability.
    assert result["bin"].to_list() == sorted(result["bin"].to_list())
    assert result["mean_predicted_proba"].to_list() == sorted(result["mean_predicted_proba"].to_list())
    # Perfectly calibrated by construction -> gap ~ 0 in every bin.
    for gap in result["gap"].to_list():
        assert abs(gap) < 1e-9
    # Realized frequency should be monotonically non-decreasing with bin.
    freqs = result["realized_frequency"].to_list()
    assert freqs == sorted(freqs)


def test_calibration_table_handles_duplicate_quantile_boundaries():
    # A concentrated predicted-probability distribution (only two distinct
    # values) produces duplicate quantile edges when n_bins=10 -- must not
    # raise, and must return fewer than n_bins bins (dropped-duplicate-edges
    # behavior, documented in the module docstring).
    y_pred_proba = np.array([0.5] * 50 + [0.9] * 50)
    y_true = np.array([0] * 25 + [1] * 25 + [1] * 40 + [0] * 10)

    result = calibration_table(y_true, y_pred_proba, n_bins=10)

    assert result.height < 10
    assert result["n"].sum() == 100


def test_calibration_table_raises_on_length_mismatch():
    with pytest.raises(ValueError):
        calibration_table(np.array([1, 0]), np.array([0.5, 0.5, 0.5]), n_bins=5)


def test_calibration_table_raises_on_n_bins_too_small():
    with pytest.raises(ValueError):
        calibration_table(np.array([1, 0, 1]), np.array([0.1, 0.5, 0.9]), n_bins=1)


# ---------------------------------------------------------------------------
# likelihood_ratio_test: hand-computable case plus validation errors.
# ---------------------------------------------------------------------------


def test_likelihood_ratio_test_hand_computable_case():
    # lr_stat = 2 * (-100 - (-110)) = 20, df_diff=2.
    # chi2(df=2).sf(20) has closed form exp(-x/2) = exp(-10).
    result = likelihood_ratio_test(llf_full=-100.0, llf_null=-110.0, df_diff=2)

    assert result["lr_stat"] == pytest.approx(20.0)
    assert result["df_diff"] == 2
    assert result["p_value"] == pytest.approx(math.exp(-10.0), rel=1e-9)


def test_likelihood_ratio_test_raises_on_nonpositive_df_diff():
    with pytest.raises(ValueError):
        likelihood_ratio_test(llf_full=-100.0, llf_null=-110.0, df_diff=0)


def test_likelihood_ratio_test_raises_on_negative_lr_stat():
    # llf_full < llf_null -> lr_stat < 0 -> should raise, not silently accept.
    with pytest.raises(ValueError):
        likelihood_ratio_test(llf_full=-120.0, llf_null=-110.0, df_diff=2)
