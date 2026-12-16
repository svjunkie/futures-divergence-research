# Detailed Findings: GC/YM Short-Horizon Divergence Research Program

**Date:** 2026-08-23
**Scope:** All hypotheses (H001–H016), experiments (EXP-000–EXP-025), features, target variables, and market-structure findings recorded in this repository through commit `2dadb0e` ("draft H012-H016 and run H012").

---

## 1. Executive Summary

### 1.1 Headline finding: no durable, cost-clearing edge has been found

Across **sixteen hypotheses** and **twenty-five logged experiments**, spanning boolean event studies, logistic classification, autoregressive forecasting, cross-asset residual modeling, and conjunctive event conditioning — **no formulation tested to date has produced a mean per-trade dollar return that clears this project's own $10/contract minimal round-trip cost floor on a properly out-of-sample, appropriately-confirmed basis.** This is stated plainly because the project's own hypothesis vocabulary is easy to misread: a "supported" status in this research program overwhelmingly means *"statistically real, economically negligible,"* not *"a validated trading edge."* Nowhere in H001–H016 does "supported" mean the latter.

The strongest single quantitative anchor for this conclusion is **EXP-024**: H003's convergence-exit rule (EXP-009), the single most favorable-looking mean return produced by the core divergence/RSI signal family, converts to $5.02/contract (95% CI [$4.18, $5.86]) at GC's mean development-period price. **The entire confidence interval sits below the project's own $10/contract minimal floor** — one tick of spread, no commission — and is 4–5x short of a more complete ~$25/contract pessimistic estimate. Every other economically-flavored result in the program is smaller still, with one conspicuous, and conspicuously refuted, exception: EXP-025 (H012) initially found a pooled $20.91/contract figure for a session-and-threshold-restricted YM variant — the strongest number the project ever produced — but a two-fold chronological split showed it was concentrated almost entirely in one half of the development period (Fold A never cleared $5/contract; Fold B reached $37.88/contract), and the pre-specified two-fold bar rejected it outright (0 of 6 horizons passed on both folds).

Three other hypotheses (H008, H011, H012) independently reproduced the same failure mode — a result that looks confirmatory on a single split evaporates or reverses on a second, independent fold — making "single-split findings in this data are not trustworthy at these effect sizes" one of the most load-bearing empirical lessons of the entire program, not a one-off surprise.

### 1.2 What HAS been established

This is not a null research program. A small, statistically robust GC/YM divergence effect exists and survived an unusually thorough falsification gauntlet:

- **H001** (GC diverges negatively vs. YM + RSI(14)<50 → higher forward GC return) holds at every one of six tested horizons (10–300s), against both an unconditional baseline and an hour-of-day-matched random-time control, under both wall-clock (EXP-001) and session-scoped (EXP-002) return-window methodologies.
- It survives **time-of-day** (EXP-004: all 18 bucket×horizon cells positive), **volatility/liquidity/VIX regime** (EXP-005: all 54 cells positive), and a **200-draw permutation null** (EXP-006: observed effect exceeds the null's 99th percentile at every horizon, empirical p < 0.005) — a materially stronger statement than "beats a single control draw."
- It is independently reproduced in a completely different statistical framework: **M0** (H006), a dense logistic regression over every valid GC timestamp (not H001's sparse triggered event set), finds the same signed, significant relationship and beats an intercept-only null on log loss and Brier score out-of-sample.
- The magnitude, however, never exceeds **+0.22 bps** at any horizon in the base sigma=2.0 specification — well under half of a single plausible round-trip transaction cost, before commissions, slippage, or latency are even considered.

### 1.3 Market structure findings

Independent of any single hypothesis's trading conclusion, the program characterized real, generalizable properties of this market microstructure:

- **Fat tails.** Raising the divergence trigger from 2σ to 4σ reduces the raw event count by only ~18x (EXP-007/EXP-008), far short of the ~700x a stationary-Gaussian assumption predicts — divergence is heavy-tailed, and the adaptive (rolling) standardization window means "2σ" is a common, not rare, local occurrence (~one event every ~20 minutes of active trading).
- **Session-dependent, instrument-specific structure.** GC's effect is roughly 2x stronger in the thin Asian/overnight session than in the liquid US session (EXP-004); at the 4σ threshold, GC's fragile session is US while YM's is London (EXP-007/EXP-008) — the fragile bucket differs by *instrument*, evidence this is downstream of each instrument's own liquidity structure, not a universal property of "4σ near a session boundary."
- **Convergence dynamics are fast and instrument-specific.** Under a convergence-or-timeout exit, >99.8% of both GC's and YM's events resolve well before a 300s cap — GC median 32.0s / mean 39.4s (EXP-009), YM median 34.0s / mean 43.2s (EXP-012) — consistently slower for YM across every metric checked, a small but real, non-mirror-image difference.
- **Cross-asset data is structurally different.** ZN (rates) and 6E (FX) trade far more sparsely than GC/YM at the 1-second level (~35% vs. ~54–55% of consecutive rows exactly 1s apart), and ZN specifically drives a four-way session-overlap shortfall that required dedicated validation before use (EXP-020).
- **Continuous-contract roll mechanics are benign but non-trivial**: `instrument_id` value jumps reflect a documented 2023 CME Globex `SecurityID`-range expansion, not a data defect, and gap fragmentation is mildly elevated around every roll boundary for every symbol tested.

### 1.4 Methodological lessons worth carrying forward

- **A single a priori train/test split is not sufficient at these effect sizes.** H008 (M0.2), H011 (cross-asset residual), and H012 (session/threshold-restricted YM) each looked confirmatory on a first split and failed a second, independent chronological fold. This recurred three separate times across three unrelated feature families and result types (a fitted model's calibration, a fitted model's calibration again, and a pooled event-study dollar figure) — strong enough evidence that a two-fold (or better) standard should be the default requirement for any future claim in this project, not an occasional extra check.
- **Same-anchor artifacts can manufacture the appearance of a real effect.** H004 found that EXP-009's apparent "post-convergence drift" (mean return still growing at h=180s well after 32s-median convergence) was almost entirely an artifact of every fixed horizon sharing the same original entry anchor, not a real continuation effect — it collapsed to noise once re-anchored at the actual convergence timestamp.
- **A priori parameter discipline (ADR-0005) repeatedly earned its keep**: every reported negative or null result (H003, H004, H008, H010, H011, H012) was accepted as the study's real answer rather than triggering an undocumented re-tune, and the project's hypothesis log preserves every rejected idea with the same care as the supported ones.
- **Cheap cost-floor sanity checks (EXP-024) are worth running early**, before any execution-simulation or microstructure-data investment — it settled H003's operational status in one calculation using data already on hand.

### 1.5 What's actually left to try

- The **2025-09-01 onward out-of-sample holdout (ADR-0006) has not been touched** — this is a major, deliberately reserved validation step that remains available, but per the project's own discipline it should not be spent until development-period work is exhausted (H016 exists specifically to make that stopping decision explicit).
- **H013–H016 are drafted but not yet run** — a further linear-model stacking attempt (H013), an extreme-tail-only economic check (H014, contingent on H013), a genuinely different conjunctive (AND, not linear-sum) test across three independently-real ingredients (H015), and a project-level synthesis hypothesis (H016) that formally asks "does any tested mechanism clear $10/contract anywhere" with a pre-committed stopping rule.
- **YM-vs-cash-DJI** and **news/event-window falsification** remain blocked on data acquisition, not merely unscheduled.
- **Phase B microstructure data (`mbp-1`)** is not justified by any result to date — CLAUDE.md's own rule (Section 16, Step 10) is explicit that a weak signal does not justify richer, costlier data, and the project's DataBento credit is nearly exhausted ($2.76 of $125 remaining) regardless.

---

## 2. Project & Methodology Overview

### 2.1 Research question

Do short-horizon divergences between COMEX gold futures (`GC`) and E-mini Dow futures (`YM`), optionally combined with momentum (RSI), order-flow/liquidity/volatility signals, and cross-asset (rates/USD) information, predict subsequent short-horizon GC returns — and if so, does the effect survive realistic transaction costs? The hypothesis originates from a retail trading-education methodology (`docs/trading-strategy.md`) but the project is explicitly designed to test, not assume, its validity (CLAUDE.md, project overview).

### 2.2 Falsification-before-optimization (ADR-0005)

The project follows a strict ordering: **event study → conditional return analysis → controls/falsification tests → simple statistical models (logistic regression, M0→M5) → realistic execution simulation → strategy optimization**. No parameter search over entries/exits/stops/thresholds begins until an idea has cleared the earlier stages. Every hypothesis in `docs/hypotheses.md` states its test plan, thresholds, and support criteria *before* results are inspected — a discipline explicitly enforced by cross-referencing a priori config files (`configs/experiments/*.yaml`) against what each hypothesis's Statement/Test plan claims.

### 2.3 Data

- **Acquisition 001** (DataBento, `GLBX.MDP3`, `ohlcv-1s`, volume-based continuous contracts `GC.v.0`/`YM.v.0` per ADR-0003): 2024-06-01 through 2026-02-01, cost $86.40.
- **Acquisition 002**: `ZN.v.0` (10-Year T-Note, rates proxy) + `6E.v.0` (Euro FX, inverse-USD proxy), development period only (2024-06-01–2025-08-31), cost $35.85, for H011's cross-asset residual model.
- **ADR-0006** splits the acquired window: **development period 2024-06-01–2025-08-31** (all exploratory work) vs. **untouched out-of-sample holdout 2025-09-01–2026-02-01** (~25% of the window, reserved for a single final confirmation, not yet spent).
- **ADR-0007** introduces session-scoped return windows: `trailing_return`/`forward_return`/`divergence` gain an opt-in `session_ids` parameter (from `data.sessions.session_id`, `min_gap_seconds=900`) that nulls any window silently crossing the daily CME halt or weekly close — because the target account is forced flat at every session close, a window spanning a halt doesn't correspond to an achievable trade. RSI is deliberately and permanently exempted (it is a state description, not a claimed holding period).

### 2.4 Standard event-study protocol (`docs/methodology.md`)

For a qualifying, cooldown-deduplicated event (`backtest.events.detect_events`, 300s cooldown throughout), forward returns are computed at horizons **{10, 30, 60, 120, 180, 300}s** and summarized (`backtest.metrics.event_study_summary`): n, mean/median return, win probability, std, a first-pass normal-approximation CI, MFE/MAE, and quantiles. Every event study compares at minimum five groups: all-timestamps, RSI-only, divergence-only, combined (divergence+RSI), and an hour-of-day-matched random-time control (`validation.controls.random_time_control`).

### 2.5 Incremental-information (M0–M5) framework

Once event-study infrastructure and its baseline falsification tests are established, `docs/methodology.md` Section 4 prescribes simple, interpretable statistical models built incrementally: `M0 = divergence + RSI`, `M1 = M0 + order-flow`, ... `M5 = M4 + time/event context`, targeting `Y_t = 1{R_{GC,t+h} > TransactionCosts}`, evaluated by out-of-sample log loss, Brier score, calibration, likelihood-ratio tests, and economic expected value — never by classification accuracy alone.

---

## 3. Hypotheses Tested

### Summary table

| Hyp. | Statement (short) | Status | Key metric | Economically tradable? |
|---|---|---|---|---|
| H001 | GC diverges neg. vs YM + RSI<50 → higher fwd GC return | Supported, narrowly | +0.22 bps max (h180) | No — <½ round-trip cost |
| H002 | Target/reference swap of H001 (YM target) | Supported, narrowly, weaker than H001 | +0.076–0.22 bps range; fails literal claim at h300 | No |
| H003 | Convergence-or-timeout exit beats fixed horizons (GC) | Rejected (literal); mixed result | Beats 3/6 fixed horizons on mean return, 5/6 on return/time | No — EXP-024: entire CI < $10 floor |
| H004 | Real post-convergence drift continues after convergence | Rejected | Collapses to -0.03 to +0.04 bps re-anchored (vs. +0.10–0.22 bps) | N/A (artifact) |
| H005 | H003 analogue on YM target | Rejected (literal); different shape than H003 | Beats 4/6 fixed horizons, different pattern | No — $1.61/contract max |
| H006 | M0 (dense logistic: divergence+RSI) beats null | Supported, narrowly | Log loss 0.686970 vs 0.687579 (null) | No — $4.59/contract flagged mean |
| H007 | M0.1 (+ convexity term) beats M0 | Supported, narrowly | LR p=2.4e-22; ~10x smaller gain than M0's own | No |
| H008 | M0.2 (+RSI²+interaction) beats M0.1, two-fold confirmed | Rejected — 2/4 criteria on Fold B | Brier worse, calibration gap flips sign on Fold B | No |
| H009 | ARX model (AR lags + divergence/RSI) beats baselines | Supported | RMSE beats both baselines 5/6 horizons; AR lag sig. 6/6 | No — tiny abs. RMSE gains |
| H010 | ARX-derived max-over-horizons classification rule | Rejected | Mean realized return at h* = -0.0595 bps | No — loses money |
| H011 | Cross-asset residual (ZN/6E) beats divergence alone, two-fold confirmed | Rejected — 3/4 criteria on Fold B | Calibration gap fails to improve on Fold B | No — Step 6 not run |
| H012 | Session+threshold restricted YM (sigma=4, US session) clears $10 floor, two-fold confirmed | Rejected — 0/6 horizons pass both folds | Pooled $20.91/contract; Fold A negative, Fold B $37.88 | No — pooled figure was an artifact |
| H013 | M1 (M0.1 + AR lags + activity) beats M0.1, two-fold | Proposed, not yet run | — | — |
| H014 | Extreme-tail (top 0.1%/1%) of best-confirmed model clears $10, both folds | Proposed, contingent on H013 | — | — |
| H015 | Conjunctive (AND) event: 4σ divergence + AR momentum + cross-asset residual sign | Proposed | — | — |
| H016 | Synthesis: no tested mechanism clears $10/contract anywhere | Proposed, rollup only | — | — |

### 3.1 H001/H002 — the core divergence+RSI mean-reversion pair

**H001** (GC target, YM reference) is this project's founding hypothesis, directly testing the retail-webinar methodology (`docs/trading-strategy.md`). Under the a priori config (`divergence_threshold_sigma=2.0`, RSI(14)<50, 300s cooldown), the combined divergence+RSI condition beats both an unconditional baseline and a random-time control at every one of six horizons, in both the pre-session-scoping (EXP-001) and session-scoped (EXP-002) methodologies, which agree to two decimal places. Divergence alone (+0.166 bps @ h120) performs almost identically to combined (+0.173 bps); RSI-only alone is markedly weaker (+0.080 bps) — the two raw trigger conditions overlap 94.3–94.4% of the time, so RSI(14)<50 is close to redundant on top of divergence for GC. At `threshold_sigma=4.0` (EXP-007), the pooled effect roughly doubles (+0.449 bps @ h120) but a time-of-day split reveals the US session goes negative at 3 of 6 horizons — a real, session-conditional instability that did not exist at sigma=2.0.

**H002** is the deliberate target/reference swap (YM as the instrument measured, GC as reference) — a specificity check on whether H001's mechanism is gold-specific or a generic cross-asset pattern. It holds at its own stated horizon and 5 of 6 horizons overall, but at every horizon the magnitude is 8–53% of H001's, decays at long horizons where H001's grows, and fails the literal directional comparison at h=300s. This corroborates H001's proposed mechanism (gold overshooting-and-reverting on exhausted selling pressure) as at least partially asset-specific rather than a symmetric, generic pattern. At sigma=4.0 (EXP-008), H002's effect strengthens substantially and no longer fails at h=300s, but a session split shows London (not US, as in H001's sigma=4.0 case) goes negative at all 6 horizons — the fragile session differs by target instrument, evidence of genuinely instrument-specific session-liquidity structure rather than a fixed property of the threshold.

### 3.2 H003/H004/H005 — the exit-rule family

**H003** asks whether exiting at first convergence (divergence crossing back through zero) or a 300s timeout, whichever comes first, beats fixed-horizon exits on H001's entry event. The literal claim fails (3 of 6 horizons beaten, not all 6) but the underlying finding is more informative than the verdict: 99.91% of events converge in a mean 39.4s / median 32.0s — far faster than any of the six fixed horizons the project had been using to measure this signal, reframing how quickly the displacement-correction dynamic actually resolves in wall-clock time. **H004** used this exit-timestamp data to test whether real continuation exists after convergence (motivated by EXP-009's forward-return curve still growing at h=180s); re-anchoring the outcome at the actual convergence point collapsed the effect to noise, showing EXP-009's apparent drift was a same-entry-anchor artifact, not a real second signal component. **H005** repeats H003's test on H002's YM-target event set: the mechanism (fast, self-terminating convergence) replicates, but the specific shape does not — GC's convergence exit loses only to the three longest fixed horizons; YM's loses only to the two *middle* horizons, because YM's own fixed-horizon curve is non-monotonic where GC's is not. GC and YM are shown to have genuinely distinct, not scaled-mirror, short-horizon convergence dynamics (also reflected in YM's consistently slower mean/median convergence and higher timeout share).

### 3.3 H006–H010 — the M-series statistical-modeling family

This family moves from boolean event conditioning to dense, continuous-feature probabilistic modeling. **H006 (M0)** independently confirms H001's relationship in a genuinely different framework — every valid GC timestamp, not H001's sparse triggered subset — and its calibration table (systematically worsening underconfidence from the bottom to top predicted-probability decile) becomes the diagnostic that motivates the next step. **H007 (M0.1)** adds a single, independently-motivated convexity term (`min(divergence,0)²`, motivated by EXP-007's earlier finding that a higher divergence threshold more than doubles the effect) and beats M0 on a nested LR test — divergence's predictive content turns out to be predominantly convex, not linear. **H008 (M0.2)** attempts a further RSI²/interaction extension and is the project's first hard two-fold failure: it looked strong on the original split (already reported non-confirmatorily in EXP-014) but on a reversed fold, Brier moves the wrong direction and the calibration gap not only worsens but flips sign entirely. **H009** pivots to a genuinely autoregressive framing (direct-forecast OLS/ARX using session-safe trailing-return lags), clearing its own pre-specified fit-quality bar and finding that AR lag terms — not divergence/RSI — carry the real predictive weight in this framing, a materially different picture from the M0-family models. **H010**, the contingent classification-rule follow-on H009 authorized, fails decisively: the max-over-six-horizons rule's mean realized return at its own selected exit horizon is -0.0595 bps, and 93% of its "multi-horizon" selections collapse to a single horizon (h=300) driven by a growing intercept term, not genuine cross-horizon information.

### 3.4 H011 — cross-asset residual (the first non-GC/YM-only mechanism)

H011 is the first hypothesis to test a mechanism outside bilateral GC/YM technical displacement: regressing GC's contemporaneous return on YM, ZN (rates), and 6E (FX/USD proxy) and using the residual `ε_GC,t` in place of divergence. By every Step-4 metric (nested LR test, log loss/Brier gain, calibration shrinkage), it outperforms H007's convexity-term precedent — the strongest first-pass M-series result in the project. It fails, however, on the same two-fold standard that caught H008: 3 of 4 pre-specified criteria pass on the reversed fold (LR test, log loss, Brier all replicate, roughly half the original magnitude), but the top-decile calibration gap does not improve (a narrow ~9% relative miss), and the project's own all-four-must-pass rule makes this decisive. The calibration-direction flip between folds is also present in the fold's own M0 baseline, suggesting it is a property of this label/split's behavior in general, not specific to the cross-asset feature.

### 3.5 H012 — the session/threshold-restricted YM operationalization check

H012 directly followed up on the single closest-to-viable number the project had produced (EXP-008's flagged US-session, sigma=4.0, h=300s YM figure, +0.99 bps). Restricted and converted to YM's own $5-tick economics, the pooled figure reached $20.91/contract — the strongest economic result the project had shown to that point. A two-fold split at the calendar midpoint overturned it entirely: Fold A never cleared $5/contract at any horizon (negative at two of six), while Fold B reached $37.88/contract at h=300s — the single largest dollar figure recorded anywhere in this program. The pre-specified support bar (both folds positive, >$5/contract, win>50%) failed at 0 of 6 horizons. This is the third instance of the same failure mode (after H008 and H011), now demonstrated for a pooled event-study dollar figure rather than a fitted model's calibration statistic — strong, repeated evidence that pooled statistics in this dataset can conceal a result that is really "one anomalous half of the calendar period," not a stable phenomenon.

### 3.6 H013–H016 — drafted, not yet run

These four hypotheses are fully specified (statement, motivation, test plan, pre-specified support criteria) in `docs/hypotheses.md` but carry **Status: proposed** — no experiment has been run against any of them.

- **H013**: extends M0.1 with session-safe AR lag terms (H009's dominant predictor family, never yet tested in the classification framework) and an activity/trade-intensity feature (built for EXP-005's regime split, never used as a first-class predictor), with two-fold confirmation built in from the start rather than added retroactively.
- **H014**: contingent on H013. Tests whether the most extreme 0.1%/1% tail of predicted probability (not the average flagged subset every prior check used) clears the $10/contract floor, on both folds independently.
- **H015**: a deliberately different mechanism — a three-way conjunctive (AND) boolean condition combining H001's 4σ divergence, H009's AR momentum direction, and H011's cross-asset residual sign — testing whether a rare conjunction of independently-real-but-individually-small effects produces a tradable edge that a linear-sum model (the entire M-series approach) is structurally blind to.
- **H016**: a project-level synthesis with no new experiment of its own — a pre-committed rollup rule (any single clean positive result across H001–H015 falsifies it; universal failure supports it) explicitly designed to prevent motivated "just one more feature" extension once H012–H015 report.

---

## 4. Target Variables Considered

| Target | Construction | Used by |
|---|---|---|
| **Fixed-horizon forward return** | `features.returns.forward_return(kind="simple")`, session-scoped per ADR-0007, at {10,30,60,120,180,300}s | H001, H002, all event studies |
| **Convergence-or-timeout exit return** | `backtest.exits.first_passage_exit`: exit at first `divergence >= -exit_threshold_sigma` or a `max_horizon_seconds` timeout, whichever first | H003, H005, EXP-011 |
| **Post-convergence re-anchored return** | Fixed-horizon forward return, re-anchored at the deduplicated convergence timestamp rather than the original entry | H004 |
| **Binary cost-exceedance label** | `backtest.labels.exceeds_cost_label`: `Y_t = 1{forward_return > cost_bps/1e4}` (strict inequality), fixed a priori at 120s/0.5bps throughout the M-series | H006–H011, H013, H014 |
| **Direct multi-horizon AR/ARX regression target** | `sm.OLS(forward_return(h), ...)` per horizon, six independent fits | H009, H010 |
| **Dollar-denominated per-contract return** | `data.contracts.bps_return_to_dollars` / `fractional_return_to_dollars`, using each instrument's real CME-published multiplier/tick | EXP-024, H012, all economic sanity checks |

Every target variable is session-scoped wherever it represents a claimed holding period (ADR-0007) — a window silently spanning the CME daily halt or weekly close would misrepresent what's achievable given the account's forced-flat constraint. The one deliberate, documented exception is RSI, which is a state description exempted from session-scoping.

---

## 5. Independent Variables / Features Screened

| Feature | Module | Definition | Incremental value found? |
|---|---|---|---|
| **Divergence (D_t)** | `features/divergence.py` | Target's own trailing return minus asof-aligned, session-boundary-null-aware reference trailing return, causally standardized by a *lagged* (never concurrent) rolling volatility estimate | Yes — the dominant carrier of H001's signal; not symmetric under target/reference swap (H002's D_t is a genuinely different statistical object, not `-1×` H001's) |
| **RSI(14)** | `features/momentum.py` | Wilder's RSI, bar-sequence-based (not time-based), deliberately cross-session (ADR-0007 exemption) | Minimal beyond divergence for GC (94%+ raw overlap); somewhat more for YM (89.9% overlap, `(d)-(c)` ~3x larger) |
| **Negative-divergence convexity (`neg_div_sq_z`)** | Engineered in H007 (`min(divergence,0)²`, own standardization) | Motivated by EXP-007's independent finding that a higher threshold more than doubles the pooled effect | Yes, statistically (LR p=2.4e-22) but ~10x smaller gain than M0's own gain over null; divergence's linear term becomes insignificant once included — most of divergence's content is convex |
| **RSI² / divergence×RSI interaction** | Engineered in H008 (M0.2) | Exploratory nonlinear extension, not independently pre-motivated | Not confirmed — fails two-fold check; overlaps with (does not add to) the convexity term |
| **Activity / trade-intensity** | `features/activity.py` (`rolling_volume`) | Trailing sum of volume over a genuine wall-clock window (asof/gap-correct, not row-offset) | Used only as a regime-conditioning axis so far (EXP-005: no clean directional pattern, unlike the two volatility proxies); never tested as a first-class predictor (proposed for H013) |
| **Volatility regime** | `features/volatility.py` (`realized_volatility`, `standardized_return`) + external VIX | GC's own rolling-window realized vol; VIX regime buckets | The effect is *stronger*, not weaker, under high volatility/VIX stress in both independent proxies — opposite of H001's own stated calm-liquidity mechanism, a genuine tension not yet resolved |
| **AR/autoregressive lag terms** | Session-safe `features.returns.trailing_return` at 10/30/60s, used as OLS regressors | H009's own novel construction — chose explicit session-safe lag features over `statsmodels.AutoReg` (which has no session-boundary awareness and would leak across the daily halt) | Yes — the single dominant predictor family in the ARX framing (H009), larger and more stable across horizons than divergence/RSI, but the derived classification rule built on it (H010) failed decisively |
| **Cross-asset residual (`ε_GC,t`)** | `features/cross_asset.py` (`cross_asset_residual`), GC return regressed on YM/ZN/6E, per-session-refit OLS (never the current session's own data), causally standardized | H011 — genuinely different mechanism (cross-market co-movement, not a transformation of GC/YM prices alone); the strongest first-pass M-series gain in the project, but fails two-fold confirmation on calibration alone |

---

## 6. Market Structure & Data Characterization Findings

- **Fat-tailed, adaptively-standardized divergence.** A "2σ" divergence event occurs roughly every 20 minutes of active trading (~32,000 independent events over ~15 months); raising the threshold to 4σ reduces the raw event count only ~18x, not the ~700x a stationary-normal assumption would predict — confirmed independently for both GC-target and YM-target formulations.
- **Session-conditional, instrument-specific liquidity structure.** GC's mean-reversion effect is roughly 2x stronger in the thin Asian/overnight session than in the highest-liquidity US session, with London in between (EXP-004). At the higher 4σ threshold, the fragile (sign-unstable) session differs by target instrument — US for GC, London for YM — evidence this reflects each instrument's own liquidity structure, not a fixed threshold property.
- **Volatility-regime dependence contradicts the stated causal mechanism.** Two independent volatility proxies (GC's own realized vol and market-wide VIX) both show the effect getting *larger*, not smaller, under stress — the opposite of H001's Motivation, which explicitly frames the mechanism as depending on "liquidity remains normal." This is a genuine, unresolved tension between the statistical result and the proposed economic story.
- **Instrument-specific convergence dynamics.** GC converges (returns to zero divergence) faster than YM on every metric checked (mean holding 39.4s vs. 43.2s, median 32.0s vs. 34.0s, timeout share 0.09% vs. 0.16%) — small but consistent, same-direction differences across all three axes, not noise pointing different ways.
- **Continuous-contract roll mechanics.** `instrument_id` value jumps in the curated data reflect CME's 2023 Globex `SecurityID`-range expansion (effective 2023-05-15), verified against raw `.dbn.zst` metadata — not a data-quality defect. Gap fragmentation (more short/medium intra-session quiet periods) is mildly elevated around every volume-based continuous-contract roll boundary, for all four symbols tested, plausibly a brief post-roll liquidity-handoff effect.
- **ZN/6E are structurally sparser than GC/YM.** Only ~35% of consecutive ZN/6E rows are exactly 1 second apart, versus ~54–55% for GC/YM; ZN specifically is the thinnest-trading of the four symbols and drives most of a four-way session-overlap shortfall (ZN-involving pairs at 91.8–92.4% Jaccard overlap vs. 95.9–96.8% for GC/YM/6E pairs).
- **The session-boundary threshold (900s = 15 minutes) generalizes.** Originally calibrated on GC/YM's gap distribution alone, it was independently re-checked against ZN/6E's own (heavier-tailed) sparsity pattern and confirmed to still hold without modification — a reminder that a calibrated constant needed re-verification rather than blind reuse, even though it turned out to transfer cleanly.

---

## 7. Methodological Lessons & Process Notes

1. **Two-fold (or better) confirmation should be the default bar, not an occasional extra check.** H008, H011, and H012 each looked confirmatory on a single a priori split and failed on a second, independent chronological fold — three separate feature families and result types (a fitted model's calibration twice, a pooled event-study dollar figure once). H013 has already adopted two-fold confirmation from the start rather than as a retroactive follow-on, which this history strongly endorses as the correct default going forward.
2. **Same-anchor artifacts can manufacture spurious-looking persistence.** H004's collapse on re-anchoring at the true convergence timestamp (rather than the shared original entry point) is a specific, generalizable pattern: any fixed-horizon measurement sharing an anchor with a variable underlying process (like time-to-convergence) can produce the *appearance* of a growing effect purely from slow-resolving cases still being "in motion" at longer horizons, with no separate mechanism required.
3. **A priori parameter discipline (ADR-0005) consistently paid for itself.** Every negative/null result (H003, H004, H008, H010, H011, H012) was accepted and documented as the study's real answer, not silently re-tuned — this is what makes the accumulated hypothesis log trustworthy as a record rather than a survivor-biased highlight reel.
4. **Session-scoping (ADR-0007) had a real but small effect on H001's own numbers** — evidence *against* the original (pre-session-scoping) result being a boundary-leakage artifact, not evidence that session-scoping was unnecessary. It became load-bearing precisely because it changed almost nothing about the headline finding while closing a real methodological gap (a window silently spanning a halt/close doesn't correspond to an achievable trade).
5. **Permutation-based null distributions (EXP-006) are a materially stronger falsification tool than a single control draw.** The project's first-pass CI already flagged its own optimism (treating correlated intraday events as IID); building a 200-draw empirical null of the control methodology itself directly addressed that caveat in a way a single random-time-control comparison could not.
6. **Cheap cost-floor sanity checks are worth running before any execution-simulation investment.** EXP-024 settled H003's operational status with a single calculation using data already in hand, closing the loop on whether `mbp-1` microstructure data purchase would be justified — the answer (no) was reached without spending any further acquisition budget.
7. **Units/instrument-specific cost floors matter and are easy to get wrong.** EXP-025 (H012) caught and corrected a units error before computing any result — GC's $10.00 tick value is not YM's $5.00 — a small but real reminder that dollar-floor comparisons must always use the traded instrument's own contract spec (`data.contracts.get_contract_spec`), not a borrowed figure from a different instrument.

---

## 8. Open Questions & Future Work

Prioritized, concrete next steps, consistent with the project's own stated discipline (ADR-0005, ADR-0006, CLAUDE.md Section 16 Step 10):

1. **Do not open the 2025-09-01 onward out-of-sample holdout yet.** It is the project's single untouched confirmation sample (ADR-0006) and should be reserved until development-period work is judged exhausted — which is exactly the question H016 exists to answer explicitly, with a pre-committed stopping rule, rather than leaving it to an implicit, potentially motivated judgment call.
2. **Run H013–H015 before deciding H016.** H013 (AR lags + activity in the M-series, two-fold from the start) and H015 (the conjunctive, non-linear-sum test across three independently-real ingredients) are the two genuinely untested mechanisms remaining within this dataset; H014 is contingent on H013's outcome. All three are cheap (no new data, reused feature code) relative to any further data acquisition.
3. **YM-vs-cash-DJI** and **news/event-window falsification** remain explicitly blocked on data acquisition (a DJI cash-index source and an economic-calendar reference dataset, respectively), not merely unscheduled — worth resolving only if H013–H015 produce something worth further scrutinizing.
4. **Phase B microstructure data (`mbp-1`) is not justified by any result to date.** CLAUDE.md Section 16 Step 10 is explicit: a weak signal does not justify richer, costlier data. No hypothesis in this program has cleared even a fraction of a realistic transaction cost on a confirmed basis, and remaining DataBento credit ($2.76 of $125) is functionally exhausted regardless — any further data acquisition would need a fresh credit allocation and a much stronger justification than currently exists.
5. **If H012–H015 all report negative (per H016's own rollup criterion), the recommended redirection is toward either (a) richer microstructure data on a different, better-justified basis, or (b) a genuinely different instrument/data source** — not continued linear-model variants against the same GC/YM/ZN/6E `ohlcv-1s` inputs, which H016's own Motivation argues is a mined-out vein at this point.
6. **`docs/engineering-backlog.md`'s two open items** (resolving human-readable contract codes for `instrument_id`s; fixing a leftover placeholder segment in the R2 storage path) are both low-priority and do not block any research decision above.
