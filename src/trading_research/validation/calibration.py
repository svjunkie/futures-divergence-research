"""Probabilistic-forecast evaluation: log loss, Brier score, calibration, and
a likelihood-ratio test for nested binomial models.

CLAUDE.md Section 10: M0-M5's incremental-information framework is
evaluated by out-of-sample log loss, Brier score, calibration, and
likelihood-improvement -- "a higher classification accuracy alone is not
sufficient evidence of a useful trading signal." This module implements
those four evaluation primitives, pure numpy/scipy/polars (this project's
declared stack, CLAUDE.md Section 3.2) -- no scikit-learn dependency is
added; these are simple enough to implement directly and keep this
project's dependency surface small.

None of these functions fit a model or make a trading decision (ADR-0004)
-- they take already-computed true labels and predicted probabilities (or,
for the likelihood-ratio test, already-fit log-likelihoods) and evaluate
them.
"""

from __future__ import annotations

import numpy as np
import polars as pl
from scipy import stats

_PROBA_CLIP = 1e-15


def _validate_true_pred(y_true: np.ndarray, y_pred_proba: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    y_true = np.asarray(y_true)
    y_pred_proba = np.asarray(y_pred_proba, dtype=np.float64)
    if y_true.shape[0] != y_pred_proba.shape[0]:
        raise ValueError(
            f"y_true and y_pred_proba must have equal length, got "
            f"{y_true.shape[0]} and {y_pred_proba.shape[0]}"
        )
    y_true = y_true.astype(np.float64)
    if not np.all((y_true == 0.0) | (y_true == 1.0)):
        raise ValueError("y_true must contain only 0/1 (or boolean-castable) values")
    return y_true, y_pred_proba


def log_loss(y_true: np.ndarray, y_pred_proba: np.ndarray) -> float:
    """Binary cross-entropy: -mean(y*log(p) + (1-y)*log(1-p)).

    `y_pred_proba` is clipped to `[1e-15, 1 - 1e-15]` before taking logs.
    Without this, an exactly-0 or exactly-1 prediction against the
    opposite true label produces `log(0) = -inf`, which would silently
    turn the whole mean into `-inf`/`nan` rather than a very large (but
    finite, and therefore still comparable/averageable) penalty for one
    badly wrong prediction.

    Args:
        y_true: 0/1 (or boolean-castable) array of true labels.
        y_pred_proba: predicted probability of the positive class (label
            1), same length as `y_true`.

    Returns:
        The mean binary cross-entropy, as a Python float.

    Raises:
        ValueError: if lengths mismatch, or if `y_true` contains a value
            other than 0/1 (after boolean casting).
    """
    y_true, y_pred_proba = _validate_true_pred(y_true, y_pred_proba)
    p = np.clip(y_pred_proba, _PROBA_CLIP, 1.0 - _PROBA_CLIP)
    return float(-np.mean(y_true * np.log(p) + (1.0 - y_true) * np.log(1.0 - p)))


def brier_score(y_true: np.ndarray, y_pred_proba: np.ndarray) -> float:
    """Mean squared error between predicted probability and true label:
    mean((y_pred_proba - y_true)**2).

    Same validation as `log_loss`. Unlike `log_loss`, no clipping is
    needed -- the Brier score is bounded and finite for any
    `y_pred_proba` in `[0, 1]`, including the exact endpoints.

    Args:
        y_true: 0/1 (or boolean-castable) array of true labels.
        y_pred_proba: predicted probability of the positive class (label
            1), same length as `y_true`.

    Returns:
        The mean Brier score, as a Python float.

    Raises:
        ValueError: if lengths mismatch, or if `y_true` contains a value
            other than 0/1 (after boolean casting).
    """
    y_true, y_pred_proba = _validate_true_pred(y_true, y_pred_proba)
    return float(np.mean((y_pred_proba - y_true) ** 2))


def calibration_table(y_true: np.ndarray, y_pred_proba: np.ndarray, n_bins: int = 10) -> pl.DataFrame:
    """Predicted-probability-vs-realized-frequency calibration table.

    Bins observations into `n_bins` **quantile-based** (roughly equal-count)
    bins by `y_pred_proba`, not equal-width bins over `[0, 1]`. This
    project's label prevalence is generally far from 50/50 (e.g. H006's
    120s/0.5bps label; see the calling notebook for its own base rate) --
    with equal-width bins over the full unit interval, most predicted
    probabilities would cluster into one or two bins near the base rate
    while the rest sit empty or hold a handful of observations each,
    making their realized frequency estimates unstable. Quantile bins keep
    each bin's observation count (and therefore its realized-frequency
    estimate) meaningful by construction.

    Duplicate quantile boundaries (e.g. a very concentrated predicted-
    probability distribution, where two or more quantile cut points
    coincide) are handled by dropping the duplicate edges rather than
    raising -- this silently produces fewer than `n_bins` distinct bins
    in that case, which is preferable to either erroring on a degenerate
    but legitimate input or fabricating an empty bin between two identical
    edges.

    Args:
        y_true: 0/1 (or boolean-castable) array of true labels.
        y_pred_proba: predicted probability of the positive class (label
            1), same length as `y_true`.
        n_bins: target number of quantile bins. Must be >= 2. The actual
            number of bins in the returned table may be smaller if
            duplicate quantile boundaries were dropped (see above).

    Returns:
        A `pl.DataFrame`, one row per (non-degenerate) bin, sorted by bin
        index ascending, with columns:
          - `bin`: 0-indexed bin number (increasing with predicted
            probability).
          - `n`: number of observations in the bin.
          - `mean_predicted_proba`: mean `y_pred_proba` within the bin.
          - `realized_frequency`: mean `y_true` within the bin (the
            empirical positive rate).
          - `gap`: `mean_predicted_proba - realized_frequency`. A
            well-calibrated model has `gap` near zero in every bin; a
            positive `gap` means the model is overconfident in that bin
            (predicts higher than what actually happens), negative means
            underconfident.

    Raises:
        ValueError: if lengths mismatch, if `y_true` contains a value
            other than 0/1 (after boolean casting), or if `n_bins < 2`.
    """
    if n_bins < 2:
        raise ValueError(f"n_bins must be >= 2, got {n_bins}")
    y_true, y_pred_proba = _validate_true_pred(y_true, y_pred_proba)

    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(y_pred_proba, quantiles))
    # np.unique sorts ascending and drops duplicates -- see docstring for why
    # duplicate quantile boundaries (a concentrated y_pred_proba
    # distribution) are handled this way rather than raising.

    # searchsorted with the interior edges assigns each observation to a bin
    # in [0, len(edges) - 2]; the leftmost/rightmost edges are the global
    # min/max, so every observation falls within [edges[0], edges[-1]].
    bin_idx = np.searchsorted(edges[1:-1], y_pred_proba, side="right")

    rows = []
    for b in range(len(edges) - 1):
        mask = bin_idx == b
        n = int(mask.sum())
        if n == 0:
            continue
        mean_pred = float(np.mean(y_pred_proba[mask]))
        realized = float(np.mean(y_true[mask]))
        rows.append(
            {
                "bin": b,
                "n": n,
                "mean_predicted_proba": mean_pred,
                "realized_frequency": realized,
                "gap": mean_pred - realized,
            }
        )

    return pl.DataFrame(rows)


def likelihood_ratio_test(llf_full: float, llf_null: float, df_diff: int) -> dict:
    """Standard nested-model likelihood-ratio test.

    `lr_stat = 2 * (llf_full - llf_null)`, asymptotically chi-squared with
    `df_diff` degrees of freedom under the null hypothesis that the extra
    parameters in the full model are jointly zero. p-value from
    `scipy.stats.chi2.sf(lr_stat, df_diff)`.

    Args:
        llf_full: log-likelihood of the full (more-parameterized) model.
        llf_null: log-likelihood of the nested null (fewer-parameter)
            model, fit on the same data.
        df_diff: difference in number of free parameters between the full
            and null models. Must be > 0.

    Returns:
        `{"lr_stat": float, "df_diff": int, "p_value": float}`.

    Raises:
        ValueError: if `df_diff <= 0`, or if the resulting `lr_stat < 0`
            (the full model should never have lower log-likelihood than a
            model nested inside it -- a negative value signals a bug in
            how the two models were fit, e.g. the "null" wasn't actually
            fit on the same data or isn't actually nested in the "full"
            model, not a valid result to silently accept).
    """
    if df_diff <= 0:
        raise ValueError(f"df_diff must be > 0, got {df_diff}")

    lr_stat = 2.0 * (llf_full - llf_null)
    if lr_stat < 0:
        raise ValueError(
            f"lr_stat must be >= 0 (full model log-likelihood must be >= null "
            f"model log-likelihood for a properly nested pair), got "
            f"lr_stat={lr_stat} (llf_full={llf_full}, llf_null={llf_null})"
        )

    p_value = float(stats.chi2.sf(lr_stat, df_diff))
    return {"lr_stat": float(lr_stat), "df_diff": int(df_diff), "p_value": p_value}
