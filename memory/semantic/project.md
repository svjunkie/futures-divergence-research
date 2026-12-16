# Project

Durable, project-level facts that don't fit `data-sources.md` or
`databento-api.md`. See CLAUDE.md Section 12.3.

## Verified facts (decisions made)

* **Chronological development/holdout split (2026-08-21, ADR-0006):** the
  acquired GC/YM `ohlcv-1s` sample (2024-06-01 – 2026-02-01) is split into a
  development period (2024-06-01 – 2025-08-31) and an untouched
  out-of-sample holdout (2025-09-01 – 2026-02-01, ~25% of the window). All
  exploratory work, feature tuning, and event studies must stay within the
  development period until a result is finalized and ready for out-of-sample
  confirmation. Enforced/referenced via `configs/research.yaml`, not just
  documented — see CLAUDE.md Section 14 (authority hierarchy: code/config
  outranks the ADR if they ever diverge).
* **Session-scoped return windows are the required methodology going
  forward (2026-08-21, ADR-0007):** `trailing_return`/`forward_return`
  (`features/returns.py`) and `divergence()` (`features/divergence.py`)
  gained an opt-in `session_ids` parameter (from the new
  `data.sessions.session_id`, `min_gap_seconds=900` calibrated from the
  validated gap distribution) that nulls any window crossing a trading
  session boundary — the account this research targets is forced flat at
  every session close, so a window spanning the daily CME halt or weekly
  close doesn't correspond to an achievable trade. Default (no
  `session_ids`) behavior is unchanged. RSI (`momentum.py`) is deliberately
  and permanently exempted — see ADR-0007's "Alternatives considered."

## Preliminary empirical findings (single-experiment observations, not yet generalized)

* **H001's divergence and RSI(14)<50 conditions are strongly correlated, not
  independent (EXP-001, 2026-08-21; confirmed under session-scoped windows
  by EXP-002, 2026-08-21) — but this degree of redundancy is GC-specific,
  not universal (qualified by EXP-003, 2026-08-21):** in the
  development-period GC/YM sample, 94.3% of raw bars where the divergence
  trigger fired (`divergence <= -2.0`) already had `RSI(14) < 50`
  (EXP-001); 94.4% under EXP-002's session-scoped divergence — unchanged.
  As a result, divergence-only and divergence+RSI-combined event groups
  performed almost identically (mean 120s forward return +0.166 vs. +0.173
  bps in EXP-001; +0.174 vs. +0.179 bps in EXP-002), while RSI-only alone
  was markedly weaker (+0.080 bps in both) — RSI(14)<50 adds little
  incremental information once a large negative GC/YM displacement is
  already conditioned on, for this exact threshold/period combination, and
  this holds regardless of whether return windows are session-scoped.
  EXP-003's H002 run (YM-as-target, GC-as-reference, otherwise identical
  parameters) found a meaningfully lower overlap — 89.9% — and a
  correspondingly larger (though still small) RSI contribution beyond
  divergence alone (`(d)-(c)` at h=120s: +0.017 bps for YM vs.
  +0.005-0.007 bps for GC). So "RSI is nearly redundant with divergence at
  these thresholds" should be read as an empirical GC/H001 finding, not
  assumed to generalize to every target instrument — worth re-checking
  again if divergence/RSI parameters change materially (e.g. a much
  shorter RSI period, or a much smaller divergence threshold, could
  plausibly decorrelate the two conditions further on either instrument).
* **A "2-sigma" divergence event, as specified in EXP-001, is not rare in
  wall-clock terms (EXP-001, 2026-08-21):** ~32,000 independent
  (300s-cooldown-deduplicated) divergence-only events occurred over the
  ~15-month development period — roughly one every ~20 minutes on average
  during active trading. The standardizing volatility window (300 bars,
  itself bar-count- not time-based) adapts quickly enough that "2 standard
  deviations of recent divergence" is a fairly common local occurrence, not
  an unusual tail event in the way "2-sigma" might suggest under a
  stationary-normal intuition. (EXP-002's session-scoped divergence trims
  this to ~32,472 raw independent divergence-only events — same order of
  magnitude, not materially different.)
* **EXP-001's measured H001 effect is far smaller than a plausible GC
  round-trip transaction cost (EXP-001, 2026-08-21; confirmed by EXP-002,
  2026-08-21):** the largest mean forward-return effect across all 6 tested
  horizons was +0.22 bps (h=180s) in both EXP-001 and EXP-002 (matching to
  2 decimal places), against a GC tick size of roughly 0.4-0.5 bps and at
  least a comparable bid/ask spread. No execution simulation was run — this
  finding alone is sufficient to say the raw signal, as specified, would
  not be expected to survive realistic costs without a materially larger
  effect being found first (e.g. via richer microstructure data or a
  different signal formulation).
* **Session-scoping return windows (ADR-0007) barely moves H001's numbers,
  which is itself informative (EXP-002, 2026-08-21):** removing the
  possibility that EXP-001's small positive effect was an artifact of
  windows silently spanning a session boundary changed the h=120s combined
  mean return by +0.006 bps (+0.173 -> +0.179) and the combined-group event
  count by 1.5-1.9% (more shrinkage at longer horizons, as ADR-0007
  predicted, from a mix of `divergence()` gaining nulls near session
  boundaries and the forward-return outcome itself being excluded when its
  window would cross a boundary) — both changes are noise relative to the
  effect size and to EXP-001's own (first-pass, non-bootstrapped)
  confidence intervals. This is evidence *against* EXP-001's result being a
  session-boundary-leakage artifact.

* **H001's GC mean-reversion effect does not generalize with comparable
  strength to YM (EXP-003, 2026-08-21) — corroborating H001's mechanism as
  at least partially gold-specific, not a generic cross-asset pattern:**
  H002 (the target/reference swap of H001 — YM as the instrument measured
  for displacement/momentum/forward return, GC as reference) was tested
  under the identical event-study methodology as EXP-002. The literal H002
  comparison (combined divergence+RSI mean forward YM return >
  unconditional) holds at its own stated horizon (h=120s: +0.076 bps vs.
  +0.018 bps unconditional) and at 5 of 6 tested horizons — this is not a
  null result. But the effect is materially weaker than H001/EXP-002's at
  every horizon (8-53% of the magnitude, e.g. +0.076 vs. +0.179 bps at
  h=120s), decays toward zero by h=300s where H001's grows instead, shows
  a smaller/less durable win-probability separation from 50%, and fails
  the literal directional comparison outright at h=300s (the only one of
  six horizons where EXP-002's combined group never failed it). Read
  together with H001's own gold-specific motivation (an overshoot-and-
  revert dynamic tied to exhausted selling pressure in gold specifically),
  this is evidence the H001 effect is meaningfully asset-specific in
  degree — not entirely absent in YM (same sign, mostly consistent
  direction), but clearly not a symmetric, instrument-agnostic pattern
  either. Neither H001's nor H002's effect clears the "tradable edge" bar
  on its own; H002's is smaller still.

* **H001's combined-condition effect is robust to time-of-day and
  volatility/liquidity/VIX regime splits, and to a repeated-draw stress
  test of the control methodology itself (EXP-004/EXP-005/EXP-006,
  2026-08-21):** splitting EXP-002's combined event set (31,518 raw
  events) by three UTC-hour session buckets (EXP-004) and by three
  independent regime axes — GC realized-volatility tercile, a new
  volume/trade-intensity proxy, VIX regime (EXP-005) — leaves the mean
  forward-return effect positive in all 18 and all 54 respective
  bucket×horizon cells, with no reversal and no bucket/horizon near the
  ~20-30 event fragility threshold. Separately, EXP-006 built a 200-draw
  empirical null from repeated hour-of-day-matched `random_time_control`
  samples and found EXP-002's observed mean return exceeds that null
  distribution's 99th percentile at every one of the 6 horizons (empirical
  p < 1/200 = 0.005) — a materially stronger statistical statement than
  "beats one control draw at seed=0," addressing the CI-optimism caveat
  flagged since EXP-001. Together these rule out several natural
  "artifact" explanations (one session's liquidity pattern, one volatility
  regime, ordinary control-sampling noise) without changing the economic
  conclusion: every split's largest cell remains well under a plausible GC
  round-trip transaction cost.
* **H001's effect is, if anything, stronger under elevated volatility/VIX
  stress than under calm conditions — the opposite of what H001's own
  Motivation predicts as the mechanism (EXP-005, 2026-08-21):** two
  independent volatility proxies (GC's own realized volatility and
  market-wide VIX) both show the h=180s mean forward-return effect roughly
  doubling from the calmest to the most stressed tercile (realized-vol:
  +0.16 -> +0.32 bps; VIX: +0.15 -> +0.45 bps). H001's Motivation (CLAUDE.md
  Section 18) frames the mean-reversion mechanism as depending on
  "liquidity remains normal" — this regime split does not corroborate that
  specific causal story, even though it does not falsify H001's literal
  statistical claim. A future hypothesis revision (or H003) should account
  for the effect being at least as present under stress as under calm
  conditions, not assume the calm-liquidity framing is load-bearing.

* **A higher divergence threshold (sigma=4.0 vs. 2.0) is not nearly as
  rare as a Gaussian intuition suggests, and produces a pooled effect
  that is larger but session-conditionally unstable in a way the sigma=2.0
  threshold was not (EXP-007/EXP-008, 2026-08-21):** raw independent
  combined events drop only ~18x going from sigma=2.0 to sigma=4.0 (GC-
  target: 31,518 -> 1,740; YM-target: 26,528 -> 1,503) — a stationary-
  normal assumption would predict roughly 700x, confirming EXP-001's
  fat-tail/adaptive-standardization finding generalizes to this threshold
  too, not just the original 2.0 one. At sigma=4.0 the pooled
  (un-bucketed) effect is larger and higher-win-probability than sigma=2.0
  at every horizon for both target instruments, and (for YM/H002
  specifically) fixes EXP-003's h=300s comparison failure — the sigma=4.0
  effect grows monotonically through h=300s for both instruments rather
  than decaying. But splitting by the same three time-of-day buckets used
  in EXP-004 (which found all 18 GC-target cells positive at sigma=2.0)
  reveals real sign instability at sigma=4.0 that did not exist at
  sigma=2.0: GC-target's US bucket (n=639) goes negative at 3/6 horizons;
  YM-target's London bucket (n=363) goes negative at *all* 6 horizons
  (~1.2 SE from zero, not conclusively established, but a genuine amber
  flag). Notably the *fragile session differs by target instrument* — GC's
  problem bucket is US, YM's is London, with each instrument's other two
  buckets staying clean — suggesting this is downstream of each
  instrument's own session-liquidity structure, not a fixed property of
  "sigma=4.0 near session boundaries" in general. No bucket/horizon cell
  approaches the ~20-30 event fragility floor at either threshold (minimum
  n in the hundreds), so this is not a small-sample artifact in the strict
  fragility sense — it is a real finding that pooled statistics can hide
  session-conditional heterogeneity even at "safe" sample sizes. Practical
  consequence for any planned real-time alerting use of sigma=4.0: a
  pooled/all-sessions statistic materially overstates or understates
  session-specific performance depending on which bucket and instrument is
  in play; a session-restricted variant (or per-session-conditioned
  alerting) would need its own a priori specification and further
  falsification (multi-seed control, more data) before being trusted
  operationally.

* **A convergence-based exit (H003) is mechanically almost nothing like a
  fixed-horizon exit, but does not cleanly beat fixed horizons on mean
  return (EXP-009, 2026-08-21):** applying `signals.gc_mean_reversion.
  convergence_trigger`/`backtest.exits.first_passage_exit` (exit at first
  `divergence >= 0.0`, or a 300s timeout, whichever first) to H001/EXP-002's
  exact entry event set (n=31,401 after a single session-safe filter at
  300s) shows 99.91% of events converge well before the 300s cap — mean
  holding 39.4s, median 32.0s, far faster than even H001's shortest tested
  horizon (10s) would suggest is "typical." Despite that speed, the
  convergence exit's mean return beats only the three shortest fixed
  horizons (h10/h30/h60), not the three longest (h120/h180/h300) — 3 of 6,
  not all 6 as H003 literally claimed — though it beats 5 of 6 on
  return-per-holding-time. Its win probability (57.08%) is well above any
  fixed horizon's (47.5%-51.4%), but this is expected for any rule that
  only exits after a favorable move and should not be read as independent
  evidence of a better rule on its own. Practical takeaway: H001's
  underlying displacement-correction dynamic resolves much faster in
  wall-clock time than the six fixed horizons used throughout EXP-001–008
  suggested — most of the "effect" is already realized within ~30-40s, not
  spread evenly out to 300s — which is useful context for any future
  hypothesis about holding-time or exit design, even though this specific
  exit rule was not shown to be strictly better than the existing
  fixed-horizon baselines.

* **EXP-009's apparent post-convergence drift does not survive re-anchoring
  at the convergence timestamp itself — it was a shared-entry-anchor
  artifact, not a real continuation effect (EXP-010, 2026-08-21):**
  measuring GC's forward return from each event's own convergence point
  (instead of the original entry point) collapses the +0.10 to +0.22 bps
  curve EXP-009 reported down to a tiny, direction-inconsistent -0.03 to
  +0.04 bps that fails to separate from a matched hour-of-day random-time
  control at 3 of 6 horizons and reverses sign at h10 — the opposite
  direction from what a real continuation effect would predict. A
  necessary re-dedup step (candidate convergence timestamps within 300s of
  each other, same cooldown as the entry side) dropped 3.43% of events as
  non-independent, confirming that risk was real. Practical implication
  for [[exit design]]: a first-convergence exit (H003) is close to as good
  as this divergence/RSI signal construct gets — holding past first
  convergence in the hope of capturing further drift is not supported by
  the data, and further gains are more likely to require a different
  signal component than a more elaborate exit rule on the same entry.

* **H003's convergence-exit shape is robust to the threshold_sigma=2.0 vs.
  4.0 choice — same 3-of-6 split, still fast, still high win probability
  — but capital efficiency versus fixed horizons weakens as the threshold
  gets more selective (EXP-011, 2026-08-21):** re-running EXP-009's exact
  convergence-exit methodology at `threshold_sigma=4.0` (n=1,738 vs.
  EXP-009's 31,401 — an ~18x smaller sample) reproduces the same
  qualitative pattern: >99.8% of events converge before the 300s cap in
  both runs (mean holding ~39s either way), win probability stays well
  above any individual fixed horizon's, and the convergence exit beats the
  three shortest fixed horizons but loses to the three longest — identical
  3-of-6 split at both thresholds. The confidence interval is ~9x wider at
  sigma=4.0, so the specific loss magnitudes against h120/h180/h300 aren't
  independently significant here — this is a shape replication, not a
  stronger statistical confirmation. One real difference did emerge:
  return-per-holding-time beats only 4 of 6 fixed horizons at sigma=4.0
  (vs. 5 of 6 at sigma=2.0) — both short-horizon (h10/h30) fixed rates are
  themselves elevated at the rarer threshold (consistent with EXP-007's
  finding that sigma=4.0's entry-anchored effect is larger everywhere,
  including short horizons), so a fixed short exit becomes relatively more
  competitive, not less, as entries get more selective.

* **H003's exit-rule finding does not transfer cleanly to YM as target
  (H005/EXP-012, 2026-08-21) — GC and YM have genuinely distinct, not
  scaled-down-mirror, short-horizon convergence dynamics:** applying the
  same convergence-or-timeout exit to H002's YM-target event set (n=26,406
  after the session-safe filter) reproduces H003's *mechanism* (99.84%
  converge before the 300s cap, win probability well above any individual
  fixed horizon's) but not its *shape*: GC's convergence exit lost only to
  the three longest fixed horizons (a clean split), while YM's loses only
  to the two *middle* horizons (h60/h120) because YM's own fixed-horizon
  mean-return curve is non-monotonic in horizon (GC's grew through h180
  before rolling off only at h300; YM's already dips at h30, peaks at
  h120, then declines). Separately, YM converges consistently slower than
  GC across every metric checked (mean holding +9.6%, median +6.3%,
  timeout share roughly double in relative terms) — small, but real and
  same-direction on all three axes. Together with EXP-007/EXP-008's
  finding that each instrument's fragile *session* also differs (US for
  GC, London for YM at sigma=4.0), this reinforces a broader pattern: GC
  and YM's short-horizon liquidity/convergence structure is meaningfully
  instrument-specific, not a single dynamic that happens to be weaker on
  one side. Dollar terms confirm the usual conclusion — largest per-trade
  figure $1.61/contract (h120), economically trivial.

* **M0 (a dense, continuous-feature logistic regression) independently
  confirms H001's divergence/RSI relationship without depending on H001's
  original threshold at all — and its calibration pattern points directly
  at what M1 should investigate first (H006/EXP-013, 2026-08-21):** fit on
  every GC timestamp with non-null divergence/RSI/120s-forward-return-label
  (n=9,312,564, not H001's sparse triggered event set), both coefficients
  are negative and highly significant (as H001 predicts), and the model
  beats an intercept-only null out-of-sample on both log loss (0.686970 vs.
  0.687579) and Brier score (0.246919 vs. 0.247220) — small improvements,
  but a genuinely different, stronger form of evidence than "survives
  event-study falsification" since no boolean threshold is involved. The
  calibration table is more informative than the headline win/loss: every
  bin is underconfident, but the gap triples from the bottom decile of
  predicted probability (-0.0010) to the top decile (-0.0301) rather than
  staying uniform — M0's linear-in-standardized-features form
  systematically understates the label probability exactly where its own
  signal is strongest. Practical implication for [[incremental
  information framework]] (M1-M5): the first productive move may be
  addressing this non-linearity/interaction structure directly (or M1's
  new feature interacting with the existing ones), not simply bolting on
  another feature family unchanged. Economic sanity check confirms the
  usual conclusion — real signal (~3x flagged-vs-unconditional return
  ratio) but an order of magnitude below anything tradable ($4.59 vs.
  $1.58 per contract).

* **Divergence's predictive content for H006's label is mostly convex, not
  linear — a pre-specified nonlinear term earns its place over M0, though
  the gain is small (H007/EXP-014, 2026-08-21):** adding
  `neg_div_sq_z = standardized(min(divergence,0)^2)` — motivated by
  EXP-007's independent finding that sigma=2.0→4.0 more than doubled the
  pooled effect, not by mining M0's own calibration curve — beats M0 on a
  nested LR test (p=2.4e-22) and improves out-of-sample log loss/Brier/
  top-decile calibration, though by roughly 10x less than M0's own gain
  over the null. Once this term is included, `divergence_z`'s own linear
  coefficient collapses to insignificance (p=0.74) — nearly all of
  divergence's information content in this 120s/0.5bps label is convex,
  not linear. Process note worth remembering: the coefficient came back
  positive where a naive prior expectation said negative: because the new
  feature is non-negative by construction and grows with more extreme
  negative displacement, positive is actually the sign that produces the
  predicted amplifying relationship — confirmed by directly comparing
  model-implied probabilities, not by trusting the raw sign. A secondary,
  explicitly non-confirmatory model (+ RSI² + divergence×RSI interaction)
  scored even better but is flagged as needing its own hypothesis (a
  candidate future [[H008]]), not folded into this result.

* **A single a priori train/test split is not enough to call an M-series
  addition confirmatory — a two-fold check reversed H007's own follow-on
  result (H008/EXP-015, 2026-08-21):** M0.2 (M0.1 + `rsi_z²` +
  `divergence_z*rsi_z`) looked promising on EXP-014's original split
  (LR-significant, better log loss/Brier/calibration than M0.1), but
  EXP-014 explicitly flagged that result as non-confirmatory since the
  exact numbers were already observed. Refit entirely fresh on a reversed
  fold (train/test roles swapped, no reuse of any prior standardization or
  coefficient), M0.2 passes only 2 of 4 pre-specified criteria: the LR
  test stays significant and log-loss improves marginally, but Brier gets
  worse and the calibration gap not only worsens but **flips sign**
  (underconfident on the original fold, overconfident on the reversed
  one). H008 is rejected under its own stated rule. The one piece that did
  replicate in both folds: `neg_div_sq_z` (H007's convex term) loses
  significance once `rsi_z²`/the interaction term are added, in both
  directions — a stable overlap finding, even though the added terms'
  overall benefit is not stable. Practical implication for any future
  [[incremental information framework]] work: hold every new M-series term
  to at least a two-fold (ideally walk-forward) standard before calling it
  confirmatory — a single chronological split, even a proper a priori one,
  is not enough to distinguish a real small effect from a split-specific
  artifact at these magnitudes.

* **A session-safe ARX model clears its own pre-specified "decent fit" bar
  — and finds that autoregressive lag structure, not divergence/RSI,
  carries the real information (H009/EXP-016, 2026-08-21):** direct
  per-horizon `sm.OLS` forecasts of GC's forward return, using session-safe
  `trailing_return` at 10/30/60s as AR terms plus `divergence_z`/`rsi_z` as
  exogenous terms, beat both a zero-return and a training-mean-return
  baseline on out-of-sample RMSE at 5/6 horizons and have a significant
  AR-lag coefficient at 6/6 — both pre-specified thresholds (≥4/6) cleared.
  `trailing_return_60_z` dominates the coefficient table and grows with
  horizon; `divergence_z`/`rsi_z` are smaller and flip sign across
  horizons, unlike the stable AR terms — a genuinely different picture
  from the M0-family models (H006-H008), where divergence/RSI carried all
  the signal. As with every result in this hypothesis family, the
  improvement magnitude is tiny (~0.06% relative RMSE) — real structure,
  not an accurate forecast. Decided *not* to use `statsmodels.AutoReg`
  directly: its built-in lag construction has no notion of a session
  boundary and would silently leak across the daily halt/weekly close
  (ADR-0007) — used session-safe `trailing_return` as explicit lag
  features in an OLS/ARX-in-spirit model instead. Also discovered
  `statsmodels.stats.diagnostic.acorr_ljungbox` is O(n²) with no
  lag-truncation fast path — intractable above roughly 10^5-10^6 rows; an
  FFT-accelerated reimplementation of its own formula (verified
  numerically identical at smaller n) is the pattern to reuse for any
  future Ljung-Box work at this project's scale. This result gates a
  contingent classification-rule follow-on ([[H010]]) — see that
  hypothesis for the actual economic test.
- [[H010]] (EXP-017): the ARX classification rule (trade when
  `max(predicted_h10...predicted_h300) > 0.5 bps`, exit at `h*=argmax`)
  fails its own pre-specified criterion decisively — mean realized return
  at `h*` is -0.0595 bps, not positive, nowhere near the cost bar. The
  rule's `h*` selection is 93.24% concentrated on h=300, driven by the
  fitted intercept term growing ~2 orders of magnitude across horizons —
  closer to "always predict h=300" than genuine multi-horizon information
  use. The winner's-curse mechanical signature (R_multi flags 1.386x more
  often than a single-horizon control) is confirmed, but the
  realized-quality degradation that story predicts is not (R_multi's loss
  is smaller, not larger, than the control's) — a mixed result, and a
  caution against assuming "fires more often" implies "worse." Combined
  with H009's already-tiny absolute fit improvements, this closes the
  ARX/classification-rule line with a clear negative result: detectable
  autoregressive structure does not translate into a tradable rule at this
  cost bar/sample/specification. The flagged samples (2,307 / 1,664 rows)
  are 2-3 orders of magnitude smaller than any prior M-series/ARX
  evaluation sample, so this specific verdict is more exposed to a
  reversed-fold check ([[H008]]'s standard) than prior dense-sample
  results — treat as a first-pass read pending a second fold.
- [[H011]] data validation (EXP-020, 2026-08-22): ZN.v.0/6E.v.0
  `ohlcv-1s` (Acquisition 002) pass the same gap/timestamp/session-overlap
  checks GC/YM got, with no data-quality blocker for feature construction.
  But two findings are real, not "same as GC/YM": ZN and 6E are markedly
  sparser at the 1-second level (`pct_1s` ~35% vs. GC/YM's ~54-55%), and
  ZN specifically is the thinnest-trading of the four symbols, driving
  most of a four-way GC/YM/ZN/6E session-overlap shortfall (ZN-involving
  pairs at 91.8-92.4% Jaccard overlap vs. 95.9-96.8% for GC/YM/6E pairs —
  larger than GC/YM's own ~1-3% overnight asymmetry, not the same order
  of magnitude). H011's Step 3 asof/backward-join must account for this
  rather than assume the ZN leg behaves like the already-validated GC/YM
  case. Separately, ADR-0007's `min_gap_seconds=900` session-boundary
  threshold (originally calibrated on GC/YM alone) was independently
  re-checked against ZN/6E's own gap distribution and confirmed to still
  hold, despite ZN's heavier ordinary-sparsity tail — `session_id()` can
  be called on ZN/6E with the unmodified value.
- [[H011]] Step 3 (EXP-021, 2026-08-22): `epsilon_GC,t` implemented
  (`features/cross_asset.py`, per-session OLS refit — never the current
  session's own data, refit granularity chosen to match ADR-0007's
  session boundaries rather than a per-row rolling window) and run on the
  real GC/YM/ZN/6E development-period data (357 GC sessions, 9.4M rows,
  10.6s). 6.8% null rate, mean/std close to `divergence()`'s own, and a
  0.20 correlation with `divergence()` — positive but far from redundant,
  consistent with (not proof of) H011's orthogonal-information premise. A
  small, non-clustering fat tail (370/8.78M rows, `|z|>10`) needs handling
  before Step 4's logistic fit.
- [[H011]] Step 4 (EXP-022, 2026-08-22): `divergence_z + rsi_z +
  cross_asset_residual_z` beats a freshly-refit M0 on a nested LR test
  decisively (`lr_stat=675.99, p=4.98e-149`), with out-of-sample log
  loss/Brier gains (~15% of M0's own gain over null) and calibration
  improvement (13.15% relative top-decile-gap shrinkage) both larger than
  H007's convexity-term precedent. `cross_asset_residual_z`'s coefficient
  is negative, the same mean-reversion-consistent sign as `divergence_z`'s
  own established coefficient — not a contradiction of this project's
  framing. All improvements remain small in absolute terms (pseudo-R²
  0.0004269→0.0004987).
- [[H011]] Step 5 (EXP-023, 2026-08-22): two-fold confirmation, H008's
  standard adopted unchanged — **NOT CONFIRMED**. On the reversed fold,
  3 of 4 pre-specified criteria pass (LR test significant, log loss
  improves, Brier improves, all in the same direction as Step 4 though
  roughly half the magnitude); the top-decile calibration gap does not
  improve (a narrow ~9% relative miss). Per the strict all-four rule,
  this is decisive: H011 is rejected. `cross_asset_residual_z`'s
  coefficient sign/significance replicate robustly across the reversal —
  the strongest part of the result — but calibration flips direction
  entirely between folds (Fold A underconfident, Fold B overconfident),
  a flip also present in the Fold-B M0 baseline, so it reads as a
  property of this label/split's calibration behavior in general (the
  same pattern H008's own Fold B found), not specific to this feature.
  H011's Step-4 result remains exploratory, not established; Step 6
  (economic check) was not run.
- EXP-024 (H003 cost sanity check, 2026-08-22): EXP-009's mean return
  ($5.02/contract, 95% CI [$4.18, $5.86]/contract at GC's dev-period mean
  close) sits entirely below this project's own established $10/contract
  minimal round-trip floor (one tick, spread-only — the same floor used
  in H010/EXP-017), and falls short of a fuller pessimistic estimate
  (~$25/contract) by ~4-5x. Reinforces H003's rejection independently;
  settles that EXP-009 is not operationalizable as-is and doesn't justify
  further execution-data investment.
- [[H012]] (EXP-025, 2026-08-22): the single closest-to-viable number this
  project had found — EXP-008's flagged YM/sigma=4.0/US-session h=300s
  figure — does not survive a two-fold chronological check. Pooled over
  the full development period it looked like the strongest economic
  result yet (+0.99 bps, $20.91/contract at h=300s, clearing YM's own
  $5/contract minimal cost floor from h=30s onward). Split at the dev
  period's calendar midpoint (2025-01-15) into two independent
  chronological folds, the pooled figure turns out to be almost entirely
  a second-half effect: Fold A never clears $5/contract at any horizon
  (negative at h=10s/h=120s), Fold B clears it at every horizon and
  reaches $37.88/contract at h=300s — the largest dollar figure recorded
  anywhere in this project. 0 of 6 horizons pass on both folds
  independently; H012 is rejected. Same qualitative failure mode as
  H008/H011 (a pooled statistic driven by roughly half the calendar
  period, not a stable phenomenon), now demonstrated for a pooled
  event-study dollar figure rather than a fitted model's calibration.
  Also surfaced and fixed a units error before computing any result: YM's
  own tick value is $5.00, not GC's $10.00 — the two instruments do not
  share a cost floor.

## Provenance

`docs/adr/0006-chronological-out-of-sample-holdout.md`,
`docs/adr/0007-session-scoped-return-windows.md`, `configs/research.yaml`,
`docs/data.md` (Acquisitions 001, 002), `docs/experiments.md`
EXP-001 through EXP-025, `docs/hypotheses.md`
H001/H002/H003/H004/H005/H006/H007/H008/H009/H010/H011/H012 (H013-H016
proposed, not yet run),
`notebooks/03_rsi_event_study.ipynb`,
`notebooks/04_rsi_event_study_sessions.ipynb`,
`notebooks/05_ym_gc_event_study.ipynb`,
`notebooks/06_time_of_day_falsification.ipynb`,
`notebooks/07_regime_falsification.ipynb`,
`notebooks/08_signal_permutation.ipynb`,
`notebooks/09_gc_ym_sigma4_time_of_day.ipynb`,
`notebooks/10_ym_gc_sigma4_time_of_day.ipynb`,
`notebooks/11_convergence_exit.ipynb`,
`notebooks/12_convergence_drift.ipynb`,
`notebooks/13_convergence_exit_sigma4.ipynb`,
`notebooks/14_convergence_exit_ym_target.ipynb`,
`notebooks/15_m0_baseline.ipynb`,
`notebooks/16_m0_1_convexity_term.ipynb`,
`notebooks/17_m0_2_two_fold.ipynb`,
`notebooks/18_arx_baseline.ipynb`,
`notebooks/19_arx_classification_rule.ipynb`,
`notebooks/20_cross_asset_cost_estimates.ipynb`,
`notebooks/21_cross_asset_download.ipynb`,
`notebooks/22_cross_asset_data_exploration.ipynb`,
`notebooks/23_h011_cross_asset_residual.ipynb`,
`notebooks/24_h011_m_series_evaluation.ipynb`,
`notebooks/25_h011_two_fold_confirmation.ipynb`,
`configs/experiments/gc_h011_cross_asset_v001.yaml`,
`configs/experiments/gc_h011_logit_v001.yaml`,
`configs/experiments/gc_h011_logit_v002.yaml`,
`src/trading_research/features/cross_asset.py`,
`notebooks/26_exp009_cost_sanity_check.ipynb`,
`notebooks/27_h012_ym_session_threshold_check.ipynb`.
