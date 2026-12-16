# Experiment Log

Compact, append-only records of research episodes. Prefer referencing the
canonical experiment record here from `memory/episodic/` rather than
duplicating full results. Log negative results with the same care as positive
ones — see CLAUDE.md Section 12.2 and Section 17.

Each entry should be reproducible from: Git commit + configuration
(`configs/experiments/<experiment_id>.yaml`) + dataset version.

Template:

```markdown
## EXP-NNN: <short title>

- **Date:** YYYY-MM-DD
- **Hypothesis:** H0NN (docs/hypotheses.md)
- **Config:** configs/experiments/<experiment_id>.yaml
- **Git commit:** <sha>
- **Dataset:** <dataset id/version>
- **Outcome:** <key metric(s)>
- **Lesson:** <what this tells us, even if negative>
```

---

## EXP-000: Sample data window selection

- **Date:** 2026-08-21
- **Hypothesis:** N/A
- **Config:** N/A
- **Git commit:** `3952c9d`
- **Dataset:** N/A
- **Outcome:** Decision: use DataBento free credits to acquire data from 2024-06-01 through 2026-02-01
- **Lesson:** There is no perfect window for data acquisition, but by deploying ~70% of credits included at sign-up, we can acquire enough recent data to explore various combinations of equity and commodity (gold) volatility regimes

---

## EXP-001: First H001 event study — GC/YM divergence + RSI

- **Date:** 2026-08-21
- **Hypothesis:** H001 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_rsi_v001.yaml
- **Git commit:** `6fb8499`
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, filtered to the development period only (2024-06-01 –
  2025-08-31, ADR-0006) — 9,425,052 GC rows / 7,761,107 YM rows.
- **Outcome:** Combined divergence+RSI condition (H001's exact condition,
  a priori config: `threshold_sigma=2.0`, RSI(14)`<50`, `cooldown=300s`)
  shows a higher mean forward GC return than both an unconditional baseline
  and an hour-of-day-matched random-time control, consistently across all
  6 horizons (10-300s). At h=120s: combined +0.173 bps (n=31,997, win
  51.0%) vs. all-timestamps +0.001 bps (n=20,011, win 48.6%) vs. random
  control -0.007 bps (n=31,996, win 47.9%). Effect magnitude is small
  relative to GC's own tick size/spread — well under a plausible round-trip
  transaction cost — so this is a real-looking but not yet economically
  interesting effect. Divergence alone (n=32,983) performs almost
  identically to divergence+RSI combined (+0.166 vs +0.173 bps @ h=120s);
  RSI alone is markedly weaker (+0.080 bps). No horizon/group fell below
  ~20-30 independent events (all groups had thousands to tens of
  thousands), so this isn't a small-sample artifact in that sense — but the
  reported CIs are a first-pass normal approximation, not a day-block
  bootstrap.
- **Lesson:** The literal H001 comparison holds up, run once with a priori
  parameters and no tuning — but the effect is orders of magnitude too
  small to be a trading edge on its own, and RSI(14)<50 contributes almost
  nothing beyond the divergence filter (94.3% overlap between the two raw
  trigger conditions) — the divergence displacement itself is carrying
  essentially all of H001's incremental information. Next: a whole-day-
  block bootstrap CI, roll-date/regime falsification checks, and (only if
  those hold up) a first cost estimate — before any threshold optimization
  (ADR-0005). See `notebooks/03_rsi_event_study.ipynb` for full results.

---

## EXP-002: H001 event study re-run under session-scoped return windows (ADR-0007)

- **Date:** 2026-08-21
- **Hypothesis:** H001 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_rsi_v002.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same 9,425,052 GC rows / 7,761,107 YM rows as EXP-001.
- **Outcome:** Exact re-run of EXP-001's methodology
  (`notebooks/04_rsi_event_study_sessions.ipynb`) with one change per
  [ADR-0007](adr/0007-session-scoped-return-windows.md): `divergence()` and
  the event-study outcome (GC forward return) are computed session-aware,
  using `data.sessions.session_id` with `min_gap_seconds=900` (calibrated
  from the gap distribution — see the config file and the notebook's
  Section 1 for the fine-grained gap-bucket evidence). H001's literal
  comparison still holds at every horizon: at h=120s, combined +0.179 bps
  (n=31,467, win 51.04%) vs. all-timestamps +0.003 bps (n=19,994, win
  48.59%) vs. random control +0.028 bps (n=31,476, win 48.85%) —
  compare EXP-001's +0.173 bps (n=31,997, win 51.02%) / +0.001 bps
  (n=20,011) / -0.007 bps (n=31,996). The largest effect across all
  horizons is again +0.22 bps at h=180s, matching EXP-001 to 2 decimal
  places. Raw-trigger overlap between divergence and RSI(14)<50 is 94.4%
  (vs. 94.3% in EXP-001) — the RSI-redundancy finding is unchanged.
  `gc_divergence`'s null count rose from 322 (EXP-001) to 103,502 (1.10% of
  rows), and combined-group event counts shrink modestly and monotonically
  with horizon (31,509 at h=10s down to 31,401 at h=300s, a 1.53%→1.86%
  reduction vs. EXP-001's horizon-flat ~31,997), exactly matching ADR-0007's
  predicted consequence. No group/horizon falls anywhere near the ~20-30
  event fragility threshold.
- **Lesson:** Session-scoping the return windows changes *how the numbers
  are computed*, not *what they show*: H001's literal comparison, the
  RSI-redundancy finding, and the "effect too small to matter economically"
  conclusion all survive intact, with magnitudes moving by amounts (single
  thousandths of a bp on mean return, low single-digit percent on sample
  size) that are noise relative to EXP-001's own first-pass confidence
  intervals. This is evidence *against* the EXP-001 result being an
  artifact of session-boundary window leakage, not evidence that it was
  one. EXP-001 remains a valid, preserved record of the pre-session-scoping
  methodology (ADR-0007); EXP-002 is the current methodology going forward.
  See `notebooks/04_rsi_event_study_sessions.ipynb` for full results.

---

## EXP-003: First H002 event study — YM/GC divergence + RSI (target/reference swap of H001/EXP-002)

- **Date:** 2026-08-21
- **Hypothesis:** H002 (docs/hypotheses.md)
- **Config:** configs/experiments/ym_gc_rsi_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same 9,425,052 GC rows / 7,761,107 YM rows as EXP-001/EXP-002.
- **Outcome:** H002 is the target/reference swap of H001/EXP-002 — YM
  becomes the instrument measured for displacement/momentum/forward return,
  GC becomes the reference market. Identical methodology to EXP-002
  (`notebooks/05_ym_gc_event_study.ipynb`): same 5 comparison groups, same 6
  horizons, session-scoped windows from the start (ADR-0007,
  `min_gap_seconds=900`, reused from EXP-002's calibration, not
  re-derived), same a priori config values (`threshold_sigma=2.0`,
  `rsi_period=14`/`threshold=50`, `cooldown=300s`), run once, no tuning. At
  h=120s: combined +0.076 bps (n=26,455, win 50.10%) vs. all-timestamps
  +0.018 bps (n=19,977, win 49.01%) vs. random control +0.010 bps
  (n=26,501, win 48.30%) — H002's literal comparison (combined mean forward
  YM return > unconditional) holds at its own stated horizon. Compare
  EXP-002's H001 result at the same horizon: combined +0.179 bps (win
  51.04%) — roughly **2.4x** EXP-003's effect size, with a larger
  win-probability separation from 50% (1.04pp vs. 0.10pp). Per-horizon
  combined-group mean return (EXP-003 vs. EXP-002, bps): h10 +0.051/+0.10,
  h30 +0.040/+0.12, h60 +0.074/+0.14, h120 +0.076/+0.18, h180 +0.053/+0.22,
  h300 +0.016/+0.20 — EXP-003's effect is 8-53% of EXP-002's magnitude at
  every horizon, peaks around h=60-120s then decays toward zero by h=300s
  (unlike EXP-002's, which grows through h=180s and stays elevated at
  h=300s), and the literal (d)>(a) comparison fails outright at h=300s
  (combined +0.0156 bps < all-timestamps +0.0291 bps) — the one horizon
  among six where H002's directional claim does not hold, even loosely.
  Win probability crosses 50% only at h=120s/180s for EXP-003, vs. h=60s
  onward for EXP-002. Raw divergence/RSI trigger overlap is lower for YM
  than GC (89.9% vs. 94.4%) — the two conditions are somewhat less
  redundant on YM's own history. No group/horizon falls near the ~20-30
  event fragility threshold (all groups retain tens of thousands of
  independent events at every horizon).
- **Lesson:** H002's literal comparison holds — at its own stated horizon
  and at 5 of 6 tested horizons overall — so this is not a null result. But
  the effect is materially weaker than H001/EXP-002's at every horizon (8-
  53% of the magnitude), has a different shape across horizons (decaying at
  long horizons where H001's grows), and fails the literal directional
  comparison at h=300s where H001's did not. Per H002's own Motivation,
  this lands closer to "materially weaker" than "comparably strong,"
  corroborating H001's mechanism as at least partially gold-specific rather
  than a generic short-horizon pattern shared by any two correlated
  diverging futures — while the same-signed, mostly-consistent-direction
  result at 5/6 horizons means H001's effect isn't *entirely* unrelated to
  a shared cross-asset component either. Economically, EXP-003's largest
  effect (+0.076 bps) is well under half of EXP-002's own already-too-
  small-to-trade largest effect (+0.22 bps) — no execution simulation is
  warranted here either. See `notebooks/05_ym_gc_event_study.ipynb` for
  full results and the complete EXP-003 vs. EXP-002 comparison.

---

## EXP-004: Time-of-day falsification split of H001's combined event set

- **Date:** 2026-08-21
- **Hypothesis:** H001 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_rsi_time_of_day_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same 9,425,052 GC rows / 7,761,107 YM rows as EXP-001–003.
- **Outcome:** EXP-002's exact combined divergence+RSI event set (31,518
  raw events, a priori config unchanged) split into three fixed UTC-hour
  session buckets chosen from `notebooks/01_data_exploration.ipynb`'s
  existing diurnal-liquidity characterization (US 13:00-20:00 UTC, London
  07:00-13:00 UTC, Asian/overnight 20:00-07:00 UTC — not fit to this
  experiment's outcome). At h=120s (n / mean / win): US 11,397 / +0.130 bps
  / 50.90%; London 8,983 / +0.145 bps / 50.04%; Asian/overnight 11,138 /
  +0.257 bps / 51.99%; vs. EXP-002's overall combined 31,467 / +0.179 bps /
  51.04%. All 18 (bucket × horizon) cells are positive, and every bucket
  beats its own *local* (bucketed) all-timestamps baseline at every
  horizon, not just the single global baseline (US +0.142, London +0.172,
  Asian/overnight +0.207 bps above local baseline at h=120s). No
  bucket/horizon falls near the fragility threshold.
- **Lesson:** The effect is not concentrated in one session — it holds
  broadly, roughly 2x stronger in the thin, highest-liquidity-asymmetry
  Asian/overnight session than in the highest-liquidity US session, with
  London in between near the overall reference. This is evidence against
  H001 being an artifact of one session's specific liquidity/order-flow
  pattern. The magnitude gradient (strongest where liquidity is thinnest)
  is itself worth carrying into future work — a larger raw-price effect in
  a thinner-liquidity session is not obviously inconsistent with worse
  achievable execution once realistic spread/slippage is applied.
  Economically unchanged: even the strongest cell (+0.293 bps,
  Asian/overnight at h=180s) stays well under a plausible GC round-trip
  transaction cost. Resolves the "Time-of-day" item in H001's falsification
  backlog. See `notebooks/06_time_of_day_falsification.ipynb` for full
  results.

---

## EXP-005: Regime falsification — GC realized-vol, volume/liquidity, and VIX terciles

- **Date:** 2026-08-21
- **Hypothesis:** H001 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_rsi_regime_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006), plus `data/reference/vix_daily.csv` for the VIX axis — same
  9,425,052 GC rows / 7,761,107 YM rows as EXP-001–004.
- **Outcome:** EXP-002's exact combined event set (31,518 raw events)
  split independently (not cross-tabulated) by three regime axes, cut
  points chosen a priori (not fit to this experiment's outcome): GC
  realized-volatility terciles (300-bar window, reused from the config's
  own `standardize_window`); a new volume/trade-intensity proxy
  (`features.activity.rolling_volume`, 60s window); VIX regime (calm <15 /
  elevated 15-25 / stressed ≥25, standard industry convention). At h=120s
  (mean bps, low/mid/high or calm/elevated/stressed): realized-vol
  0.17/0.18/0.20; volume-intensity 0.21/0.15/0.18; VIX 0.16/0.18/0.24. At
  h=180s the pattern sharpens: realized-vol 0.16/0.22/0.32; VIX
  0.15/0.22/0.45. All 54 (9 buckets × 6 horizons) cells are positive, no
  reversal anywhere; smallest bucket (VIX-stressed) still has n≈2,380 per
  horizon, ~80-100x the fragility threshold.
- **Lesson:** H001's literal claim survives every regime split — the
  effect is not concentrated in, or dependent on, any one volatility/
  liquidity regime. But the *direction* of the (mild) variation that does
  exist is the more interesting finding: two independent volatility
  proxies (GC's own realized vol and market-wide VIX) both show the effect
  is modestly **larger**, not smaller, in higher-volatility/higher-stress
  conditions — the opposite of H001's own Motivation, which frames the
  mechanism as depending on "liquidity remains normal." Two independent
  estimators agreeing on direction makes this more than a single
  measurement-choice artifact. The volume/trade-intensity liquidity proxy
  shows no comparably clean pattern. Net effect: H001's statistical claim
  is not falsified by regime, but its stated causal story (calm,
  normal-liquidity, exhausted-selling mean reversion) is not corroborated
  by these splits either — a future revision of the mechanism should
  account for the effect being at least as present under elevated
  volatility as under calm conditions. See
  `notebooks/07_regime_falsification.ipynb` for full results.

---

## EXP-006: Signal-permutation null distribution for H001's combined-condition effect

- **Date:** 2026-08-21
- **Hypothesis:** H001 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_rsi_v002.yaml (reused directly —
  permutation count/seed are validation-methodology parameters, documented
  as notebook-level constants)
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same 9,425,052 GC rows / 7,761,107 YM rows as EXP-001–005.
- **Outcome:** Built an empirical permutation null by drawing 200
  independent hour-of-day-matched `random_time_control` samples (seeds
  0-199, same size as EXP-002's combined event set, 31,518) and computing
  each draw's mean forward GC return at all 6 horizons (new module
  `validation/permutation.py`, precomputing `forward_return` once per
  horizon for tractability). EXP-002's observed combined-group mean was
  freshly recomputed from raw data (not copied from docs) and matched
  EXP-002's original report exactly (h=120s: +0.179 bps, n=31,467,
  win=51.04%). At **every** horizon, the observed mean exceeds the null
  distribution's 99th percentile: h=10s +0.105 vs. null p99 +0.019 bps;
  h=120s +0.179 vs. +0.072 bps; h=300s +0.198 vs. +0.135 bps. 0 of 200
  draws matched or exceeded the observed value at any horizon (empirical
  p < 1/200 = 0.005, the finest resolution 200 draws can distinguish — not
  a literal zero).
- **Lesson:** This is a materially stronger statement than "beats a single
  random-time-control draw at seed=0" (EXP-002's original report): EXP-002's
  effect *size* is not plausibly explained by the ordinary sampling
  variability of the control methodology itself, directly addressing the
  CI-optimism caveat flagged in `event_study_summary`'s docstring (the
  first-pass normal-approximation CI treats each event as an independent
  draw). Scope limitation, stated deliberately: this reuses the existing
  hour-of-day-matched control rather than an unconstrained shuffle, so it
  does **not** by itself show the divergence/RSI trigger carries
  information beyond time-of-day — that question is already answered by
  EXP-002's own (b)/(c)/(e) groups. What EXP-006 adds is narrower but
  real: EXP-002's effect size survives a repeated-draw stress test of the
  control methodology's own noise floor. Economic conclusion is unchanged
  — statistically distinguishable from control-methodology noise is not
  the same as economically tradable; the largest effect (+0.225 bps at
  h=180s) remains well under a plausible GC round-trip transaction cost.
  Resolves the "Signal permutation" item in H001's falsification backlog.
  See `notebooks/08_signal_permutation.ipynb` for full results.

---

## EXP-007: H001 at threshold_sigma=4.0 — base comparison and time-of-day split

- **Date:** 2026-08-21
- **Hypothesis:** H001 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_rsi_v003.yaml,
  configs/experiments/gc_ym_rsi_time_of_day_v002.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same 9,425,052 GC rows / 7,761,107 YM rows as EXP-001–006.
- **Outcome:** Single, documented, a priori parameter change from
  EXP-002/EXP-004 — `divergence_threshold_sigma=4.0` instead of 2.0,
  motivated by a planned alerting workflow wanting rarer, higher-conviction
  events; every other parameter unchanged. Raw independent combined
  (divergence+RSI) events drop from 31,518 (sigma=2.0) to 1,740 — an ~18x
  reduction, far short of the ~700x a stationary-Gaussian-tail assumption
  would predict (consistent with EXP-001's fat-tail/adaptive-standardization
  finding). The pooled combined-group effect is larger at every horizon and
  higher win probability than sigma=2.0: at h=120s, sigma=4.0 mean +0.449
  bps (n=1,740, win 54.43%) vs. sigma=2.0's +0.179 bps (win 51.04%,
  reproduced exactly from EXP-002 in the same run). Per-horizon combined
  mean (sigma=4.0 vs. sigma=2.0, bps): h10 0.273/0.105, h30 0.248/0.121,
  h60 0.254/0.138, h120 0.449/0.179, h180 0.313/0.225, h300 0.329/0.198.
  Splitting the sigma=4.0 combined set by the same three UTC-hour time-of-day
  buckets as EXP-004: London (n=487) and Asian/overnight (n=614) stay
  positive and beat their own local baseline at all 6 horizons, but the
  **US bucket (n=639) goes negative at 3 of 6 horizons** (h30 -0.179, h60
  -0.124, h180 -0.011 bps) and falls below its own local baseline at 2 of
  6 — something that never happened anywhere in EXP-004's sigma=2.0 split.
  The single-seed random-time control also went negative at several
  horizons (h120: -0.170 bps), which sigma=2.0's control never did. No
  cell approaches the ~20-30 event fragility threshold (minimum n=487 per
  bucket-horizon cell), but clearing that floor by 15-20x does not
  guarantee a stable sign for a small mean effect once split three ways.
- **Lesson:** The pooled sigma=4.0 number looks more attractive than
  sigma=2.0 on every axis, but does not survive the already-established
  time-of-day falsification cut as cleanly — a real, honestly-reported
  qualification, not a reason to discard the threshold. An alerting
  workflow firing across all sessions would inherit the US-session sign
  instability; one restricted to London/Asian-overnight hours would rely
  on the two buckets that stayed clean at every horizon. Both thresholds
  remain far below a plausible GC round-trip transaction cost at every
  horizon/bucket examined — no execution simulation is warranted by this
  result alone. Natural follow-ups if sigma=4.0 is adopted operationally:
  a multi-seed random control (not just one), per-bucket RSI/divergence
  decomposition, and regime conditioning at this threshold. See
  `notebooks/09_gc_ym_sigma4_time_of_day.ipynb` for full results.

---

## EXP-008: H002 at threshold_sigma=4.0 — base comparison and time-of-day split (inverted EXP-003)

- **Date:** 2026-08-21
- **Hypothesis:** H002 (docs/hypotheses.md)
- **Config:** configs/experiments/ym_gc_rsi_v002.yaml,
  configs/experiments/ym_gc_rsi_time_of_day_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same 9,425,052 GC rows / 7,761,107 YM rows as EXP-001–007.
- **Outcome:** The YM-target/GC-reference (H002) analogue of EXP-007, same
  single a priori change (`divergence_threshold_sigma=4.0`, was 2.0 in
  EXP-003). Raw independent combined events drop from 26,528 (EXP-003) to
  1,503 — an ~18x reduction, matching EXP-007's GC-target reduction and the
  same fat-tail explanation. Unlike EXP-003 (whose effect peaked around
  h=60-120s and decayed to fail the literal comparison at h=300s), EXP-008's
  sigma=4.0 combined effect is **larger than EXP-003 at every horizon and
  grows monotonically through h=300s** with no comparison failures
  anywhere: at h=120s, +0.249 bps (n=1,503, win 53.10%) vs. EXP-003's
  +0.076 bps (win 50.10%); per-horizon (sigma=4.0 vs. EXP-003, bps): h10
  0.113/0.051, h30 0.086/0.040, h60 0.130/0.074, h120 0.249/0.076, h180
  0.417/0.053, h300 0.488/0.016. Divergence-only also strengthens
  substantially (+0.179 bps at h=120s vs. EXP-003's +0.059); RSI-only is
  exactly unchanged (expected — RSI doesn't depend on the divergence
  threshold). Splitting by the same three time-of-day buckets: the pooled
  improvement is driven overwhelmingly by the **US bucket** (n=730,
  reaching +0.99 bps at h=300s, ~2x the pooled figure), Asian/overnight
  (n=410) is modestly and non-monotonically positive, and the **London
  bucket (n=363) reverses sign at all 6 horizons** (-0.06 to -0.63 bps) —
  the opposite of EXP-004's H001 split, where all 18 bucket×horizon cells
  were positive with no reversal anywhere. London's reversal is only ~1.2
  standard errors from zero at this sample size (n=363, std≈8.4 bps at
  h=120s) — directionally suggestive, not conclusively established. No
  bucket/horizon cell comes within 3x the fragility threshold.
- **Lesson:** Two findings, one encouraging and one that should temper it.
  The sigma=4.0 base result is a genuinely different, stronger result than
  EXP-003's sigma=2.0 baseline — not just a smaller, noisier version of it
  — mirroring EXP-007's GC-target finding. But exactly which session
  drives the instability differs by target instrument: EXP-007 (GC-target)
  had its problem bucket in the **US** session; EXP-008 (YM-target) has
  its problem bucket in **London** instead, with US the strongest and
  cleanest bucket here. This is a genuine amber flag for the planned
  alerting use case specifically — a pooled sigma=4.0 statistic would
  overstate what a London-hours YM alert is worth and understate a
  US-session one — and the fact that the fragile session differs between
  H001 and H002 argues against treating either as a fixed, generalizable
  property of "sigma=4.0 near session boundary X"; it more likely reflects
  each instrument's own idiosyncratic session liquidity/order-flow
  structure. Economically, the pooled result stays under a plausible
  round-trip cost at every horizon (largest +0.488 bps at h=300s vs. a
  ~0.4-0.5 bps GC tick size plus spread), but is markedly closer to
  breakeven than EXP-003 ever was, and the US-bucket-only h=300s figure
  (+0.99 bps) approaches that cost estimate — motivation for further
  investigation (a US-session-only a priori variant, more data, realistic
  spread/slippage costing), not evidence of a tradable edge on its own.
  See `notebooks/10_ym_gc_sigma4_time_of_day.ipynb` for full results.

---

## EXP-009: H003 — convergence-or-timeout exit vs. fixed-horizon exits

- **Date:** 2026-08-21
- **Hypothesis:** H003 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_exit_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–008.
- **Outcome:** H001/EXP-002's exact entry pipeline reused unchanged
  (session-scoped divergence/RSI/combined-trigger detection,
  `min_gap_seconds=900`), reproducing EXP-002's raw independent combined
  event count exactly (n=31,518 — see note below). A single session-safe
  filter at h=300s (the longest window either comparison touches) drops
  117 events (0.371%) to n=31,401, making every shorter fixed horizon and
  `first_passage_exit`'s own `(t, t+300]` scan window session-safe with no
  further per-horizon shrinkage (asserted, held exactly). Exit-side
  parameters fixed a priori (`exit_threshold_sigma=0.0`,
  `max_horizon_seconds=300`, per ADR-0005 discipline).

  `exit_reason` distribution: 99.91% converge (n=31,374) before the 300s
  cap, 0.09% time out (n=27), 0% undefined. Convergence exit overall: mean
  +0.173 bps, median +0.392 bps, win probability 57.08% (95% CI [0.144,
  0.202] bps, first-pass normal approximation), mean holding 39.4s /
  median 32.0s — mechanically almost nothing like a fixed h=300s exit
  despite sharing its cap. Converged-only trades: mean +0.173 bps, win
  57.10%. The tiny timeout tail is net negative: mean -0.440 bps, win
  40.74% (n=27, wide CI).

  Fixed-horizon baseline, identical n=31,401 at every horizon: h10 +0.104
  bps (win 47.50%), h30 +0.121 bps (49.64%), h60 +0.138 bps (50.80%), h120
  +0.179 bps (51.02%), h180 +0.224 bps (51.36%), h300 +0.198 bps (51.35%).

  Head-to-head on mean return: convergence exit beats h10/h30/h60 (+0.068/
  +0.052/+0.035 bps) but trails h120/h180/h300 (-0.006/-0.051/-0.026 bps)
  — **3 of 6, not all 6**, so H003 does not hold in its literal strict
  form. On return-per-holding-time (bps per 60s), it beats 5 of 6 (all but
  h10, an extreme short-window rate artifact): convergence exit
  0.263 bps/60s vs. fixed h30-h300 ranging 0.040-0.242 bps/60s.

- **Lesson:** A genuine mixed result, not a clean win or loss for the
  convergence-exit idea. The win-probability gap (57.08% vs. 47.5-51.4%
  for any fixed horizon) is mechanically expected for any rule that only
  exits after price has already moved favorably — it is not by itself
  evidence the rule is "better." The mean-return shortfall against
  h120-h300 is well within this project's usual first-pass CI noise and
  plausibly explained by two mechanisms: exiting at first convergence caps
  some further favorable drift that a longer fixed hold incidentally
  captures after divergence has already crossed zero, and the small (27-
  event) timeout tail is net negative and drags the aggregate down. The
  most informative finding may be the `exit_reason` distribution itself:
  99.91% of H001's events converge in well under 40 seconds on average —
  far faster than even the shortest of the six fixed horizons most were
  being measured against — which reframes what H001's underlying
  displacement-correction dynamic actually looks like in wall-clock time.
  Process note: the task briefing's original sanity-check target (31,467)
  was found to be EXP-002's h=120s-specific post-outcome-filter count, not
  the raw independent event count at the pipeline stage where the
  assertion belonged (31,518, matching `notebooks/
  04_rsi_event_study_sessions.ipynb`'s own saved output exactly) — caught
  by cross-checking against that notebook's saved execution output rather
  than assumed, and corrected with the discrepancy documented inline.
  Full detail: `memory/episodic/EXP-009.yaml`,
  `notebooks/11_convergence_exit.ipynb`.

---

## EXP-010: H004 — post-convergence drift, re-anchored at the convergence timestamp

- **Date:** 2026-08-21
- **Hypothesis:** H004 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_convergence_drift_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–009.
- **Outcome:** EXP-009's entry pipeline and `"converged"` event subset
  reproduced exactly (raw independent 31,518 → session-safe 31,401 →
  converged 31,374, all three assertions passed byte-for-byte). Step 2's
  re-dedup of the candidate convergence timestamps (same a priori 300s
  cooldown used on the entry side) dropped 1,077 of them (3.43%) as
  insufficiently independent — confirming H004's Motivation was right to
  flag this as a real risk, not a formality.

  Re-anchoring the outcome at each event's own (deduplicated) convergence
  timestamp collapses EXP-009's apparent post-convergence drift almost
  entirely: convergence-anchored mean returns run -0.033 to +0.043 bps
  across the six horizons (vs. EXP-009's original-entry-anchored +0.104 to
  +0.224 bps) — negative at h10/h30, only marginally and inconsistently
  positive from h60 on, roughly 3-13x smaller wherever both are positive,
  with no growing-then-rolling-off hump analogous to EXP-009's h180 peak.
  Against a matched hour-of-day random-time control at the same six
  horizons, the convergence-anchored series beats the control on mean
  return at only 3 of 6 horizons (h60/h120/h180) and on win probability at
  a *different* 3 of 6 (h120/h180/h300) — the two "winning" sets disagree
  with each other — and is clearly below its control at h10 (delta -0.029
  bps), the opposite of H004's prediction. The single largest, directionally
  consistent delta is h120 (+0.034 bps beating its control), comparable to
  or smaller than that horizon's own first-pass CI half-width.

- **Lesson:** H004 is not supported — this favors "same-anchor artifact"
  over "real post-convergence continuation" as the explanation for
  EXP-009's h180 peak: a fixed-horizon outcome sharing its anchor with a
  highly variable underlying process (time-to-convergence, median 32s but
  dispersed) can manufacture the appearance of persistent directional drift
  purely from slow-resolving cases still being "in motion" at longer fixed
  horizons, with no separate economic mechanism required. Two results
  triangulate on this conclusion independently: the magnitude/shape
  comparison against EXP-009's own curve, and the convergence-anchored
  series' own failure to separate from its matched control. Does not fully
  rule out a small residual real-continuation component (h120's delta is
  the largest and directionally consistent with H004), but any such
  residual is an order of magnitude smaller than EXP-009's fixed-horizon
  figures and not statistically separated from the control at this sample
  size. Process note: unlike EXP-009's corrected assertion, this notebook's
  entry-pipeline reproduction matched all three target counts exactly on
  the first pass — confirming EXP-009's pipeline is now stably
  reproducible. Full detail: `memory/episodic/EXP-010.yaml`,
  `notebooks/12_convergence_drift.ipynb`.

---

## EXP-011: H003 at threshold_sigma=4.0 — convergence exit vs. fixed horizons (inverted EXP-009)

- **Date:** 2026-08-21
- **Hypothesis:** H003 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_ym_exit_sigma4_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–010.
- **Outcome:** EXP-009's exact convergence-exit methodology re-run at
  `divergence_threshold_sigma=4.0` instead of 2.0 — the same single a
  priori change EXP-007 applied to H001's plain event study. Raw
  independent combined events reproduced exactly (1,740, matching EXP-007's
  saved output). Session-safe filter at h=300s drops only 2 events (0.115%,
  vs. EXP-009's 0.371%) to n=1,738. `exit_reason`: 99.83% converge before
  the cap (mean holding 39.2s, median 31.0s — matching EXP-009's speed
  almost exactly), 0.17% (n=3) time out.

  Convergence exit overall: mean +0.280 bps, median +0.606 bps, win 57.59%
  (95% CI [0.020, 0.541] bps — ~9x wider than EXP-009's, as expected from
  the ~18x smaller n). Fixed-horizon baseline, same n=1,738 at every
  horizon: h10 +0.270 bps (52.36% win), h30 +0.245 bps (52.01%), h60 +0.251
  bps (51.55%), h120 +0.447 bps (54.43%), h180 +0.310 bps (53.80%), h300
  +0.329 bps (53.34%).

  Head-to-head: convergence exit beats the three shortest horizons
  (h10/h30/h60: +0.010/+0.036/+0.029 bps) and loses to the three longest
  (h120/h180/h300: -0.167/-0.029/-0.048 bps) — **the same 3-of-6 split as
  EXP-009**, so H003 still does not hold in its literal form at this
  threshold. On return-per-holding-time it beats 4 of 6 (loses h10 *and*
  h30 this time, vs. EXP-009's 5-of-6 losing only h10) — both short-horizon
  fixed rates are themselves elevated at sigma=4.0, a genuine (not-noise)
  difference from EXP-009, consistent with EXP-007's finding that
  sigma=4.0's entry-anchored effect is larger at every horizon including
  short ones.

- **Lesson:** H003's qualitative shape replicates cleanly across an ~18x
  change in sample size: same 3-of-6 mean-return split by horizon rank,
  still overwhelmingly fast convergence (>99.8% in both runs), still a win
  probability well above any individual fixed horizon's. This is a genuine
  robustness check, not an artifact of EXP-009's particular sample size or
  event mix. Two caveats temper it: the CI here is ~9x wider, so the
  specific magnitudes of the h120/h180/h300 shortfalls are statistical
  noise at this n even though the sign pattern matches; and capital
  efficiency versus fixed horizons is measurably weaker at sigma=4.0 (4/6
  vs. EXP-009's 5/6) because entries this selective make even a *short*
  fixed exit relatively more attractive, not less. Full detail:
  `memory/episodic/EXP-011.yaml`,
  `notebooks/13_convergence_exit_sigma4.ipynb`.

---

## EXP-012: H005 — convergence exit on H002's event (YM-target counterpart of EXP-009)

- **Date:** 2026-08-21
- **Hypothesis:** H005 (docs/hypotheses.md)
- **Config:** configs/experiments/ym_gc_exit_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–011.
- **Outcome:** H002/EXP-003's entry pipeline reproduced exactly (raw
  independent combined events: 26,528). Session-safe filter at h=300s
  (applied to YM's own session-scoped forward return) drops 122 events
  (0.460%) to n=26,406 — a higher drop rate than EXP-009's GC-side 0.371%,
  confirming YM's own session-boundary behavior isn't identical to GC's.
  `exit_reason`: 99.84% converge before the cap (mean holding 43.22s,
  median 34.0s), 0.16% (n=43) time out.

  Convergence exit overall: mean +0.059 bps, median +0.235 bps, win 54.11%
  (95% CI [0.023, 0.096] bps). Fixed-horizon baseline, same n=26,406 at
  every horizon: h10 +0.050 bps (46.45% win), h30 +0.040 bps (48.56%), h60
  +0.074 bps (49.66%), h120 +0.076 bps (50.10%), h180 +0.053 bps (50.28%),
  h300 +0.016 bps (49.85%) — **non-monotonic**, unlike GC/EXP-009's curve,
  which grew roughly monotonically through h180 before rolling off only at
  h300.

  Head-to-head on mean return: convergence exit beats 4 of 6 (h10/h30/
  h180/h300: +0.009/+0.020/+0.006/+0.044 bps) and loses only to the two
  *middle* horizons (h60/h120: -0.015/-0.017 bps) — **not** the clean
  "beats-short-loses-long" split EXP-009 found for GC; a genuinely
  different shape, not a weaker copy of it. On return-per-60s it beats 5 of
  6 (all but h10, the same short-window rate artifact seen throughout this
  family).

  Convergence-speed comparison (H005 Test plan item 3): YM converges
  consistently slower than GC on every metric — mean holding 43.22s vs.
  GC's 39.42s (+9.6%), median 34.0s vs. 32.0s (+6.3%), timeout share 0.16%
  vs. 0.09% — a real, small, same-direction difference across all three
  axes, not noise pointing different ways, though both instruments remain
  on the same tens-of-seconds convergence timescale.

  Dollar-denominated per-trade (item 4, YM.v.0's $5/point multiplier,
  price basis = sample mean close 42,270.92 points): convergence exit
  +$1.25/contract; fixed horizons range $0.33 (h300) to $1.61 (h120) —
  every figure economically trivial.

- **Lesson:** H005 replicates part of H003's shape (fast, >99.8%
  self-terminating convergence; win probability well above any individual
  fixed horizon's) but not the specific win/loss pattern against fixed
  horizons — YM's own fixed-horizon curve is non-monotonic in a way GC's
  wasn't, so "loses only to the longest horizons" doesn't transfer, even
  though the entry-side effect itself (H002) was already known to be
  weaker and structurally different from H001's (EXP-003). The
  convergence-speed difference (YM modestly slower than GC, consistently
  across mean/median/timeout-share) is a small but genuine new data point
  for the cross-instrument liquidity-structure story EXP-007/EXP-008
  already opened (each instrument's fragile *session* also differed
  there). Full detail: `memory/episodic/EXP-012.yaml`,
  `notebooks/14_convergence_exit_ym_target.ipynb`.

---

## EXP-013: H006 — M0 baseline (divergence + RSI logistic regression)

- **Date:** 2026-08-21
- **Hypothesis:** H006 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_m0_logit_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–012.
- **Outcome:** First statistical-modeling experiment in this project (not
  another event study). Two new, fully-tested library modules added:
  `backtest.labels.exceeds_cost_label` and `validation.calibration`
  (`log_loss`, `brier_score`, `calibration_table`, `likelihood_ratio_test`
  — pure numpy/scipy/polars, no scikit-learn dependency added). Evaluation
  sample: every GC bar with non-null divergence/RSI(14)/120s-forward-return
  label (n=9,312,564, 98.81% of all raw GC bars), label prevalence 44.00%.
  Chronological 80/20 split within the development period: train
  2024-06-01–2025-06-01 (n=7,402,980, prevalence 43.83%), test
  2025-06-02–2025-08-31 (n=1,909,584, prevalence 44.66%).

  M0 (standardized divergence/RSI, statsmodels Logit): both coefficients
  negative as H001 predicts (divergence_z -0.006793, p=1.8e-12; rsi_z
  -0.044420, p≈0), pseudo-R² 0.00043. LR test vs. intercept-only null:
  llr=4380.62, p≈0 (statsmodels built-in and an independent hand-rolled
  cross-check via the new `likelihood_ratio_test` function agree to 5
  decimal places). Out-of-sample: M0 beats the null on both proper scoring
  rules — log loss 0.686970 vs. 0.687579, Brier 0.246919 vs. 0.247220
  (small but real improvements). Calibration table (10 quantile bins):
  every bin underconfident (predicted < realized), gap growing
  monotonically from -0.0010 (bottom decile) to -0.0301 (top decile) — not
  uniform miscalibration, but a structured pattern concentrated exactly
  where the model's own signal is strongest. Economic sanity check
  (flag P(label)>train base rate, test set only): flagged mean forward
  return +0.136 bps ($4.59/contract) vs. unconditional +0.047 bps
  ($1.58/contract) — real, ~3x larger, still economically trivial.

- **Lesson:** M0 is the first evidence that the divergence/RSI relationship
  isn't an artifact of H001's own boolean-threshold event definition — a
  dense, continuous-feature model finds the same signed, significant
  relationship across every valid GC timestamp (9.3M rows), with a genuine
  (if tiny) out-of-sample improvement over the null on two proper scoring
  rules. That's stronger evidence than "survives event-study falsification
  tests," since it doesn't depend on H001's original threshold at all. The
  calibration table is the most informative single output: underconfidence
  triples from bottom to top decile rather than staying uniform, suggesting
  M0's linear-in-standardized-features form is leaving real structure on
  the table specifically where the signal is strongest — a natural
  candidate for a non-linear term or M1's first added feature, not just
  "add more features and re-fit the same functional form." With n in the
  millions, coefficient p-values are close to meaningless as an
  economic-significance signal on their own (textbook statistical- vs.
  practical-significance divergence) — which is why log loss/Brier/
  calibration/dollar figures are the headline metrics here, not p-values,
  per CLAUDE.md Section 10's own instruction. Full detail:
  `memory/episodic/EXP-013.yaml`, `notebooks/15_m0_baseline.ipynb`.

---

## EXP-014: H007 — M0.1 (convexity term for negative divergence)

- **Date:** 2026-08-21
- **Hypothesis:** H007 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_m0_1_logit_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–013.
- **Outcome:** EXP-013's sample/label/split/standardization reproduced
  exactly (assertions passed, all values match to floating-point
  tolerance). New feature `neg_div_sq_z` (standardized `min(divergence,
  0)²`, from raw divergence, own train-set mean/std): ~50.6%/50.5% exactly
  zero (train/test), as expected for a feature that only activates on
  negative divergence.

  M0.1 = `divergence_z + rsi_z + neg_div_sq_z`. Nested LR test vs. M0:
  lr_stat=94.52, p=2.4e-22 — M0.1 wins decisively. Out-of-sample: log loss
  0.686942 (vs. M0's 0.686970, null's 0.687579), Brier 0.246905 (vs.
  0.246919, 0.247220) — real but ~10x smaller improvement than M0's own
  gain over the null. Calibration top-decile gap: -0.029175 vs. M0's
  -0.030104 — shrank ~3% relative, not a resolution of the underlying
  growing-underconfidence shape (bins 6-8 still widen from -0.0086 to
  -0.0146). `neg_div_sq_z`'s coefficient is +0.037141 (p=2.0e-20) —
  positive, confirmed by direct numerical check to be the
  convexity-amplifying direction the hypothesis predicts (M0.1's
  probability increasingly exceeds M0's linear-only prediction as
  divergence_z goes more negative: +0.0025 at -2, +0.0091 at -3, +0.0190
  at -4). Notably, `divergence_z`'s own linear coefficient collapses from
  M0's -0.0068 to -0.0004 (p=0.74, no longer significant) once the convex
  term is included — most of divergence's predictive content in this
  label turns out to be convex, not linear. Economic check: flagged mean
  return $4.74/contract vs. M0's $4.59 vs. unconditional $1.58 — a few
  cents' difference, within sanity-check noise.

  A secondary, explicitly non-confirmatory model (+ `rsi_z²` +
  `divergence_z×rsi_z`) posts the best numbers of all four models tested
  (log loss 0.686910, top-decile gap -0.026195) but `neg_div_sq_z` loses
  significance inside it (p=0.22) — flagged for a possible future
  hypothesis, not folded into this result.

- **Lesson:** a single, pre-specified term motivated by an independent
  prior finding (EXP-007's sigma=2.0-vs-4.0 result) earns its place over
  M0 on a proper nested test — meaningfully more disciplined than mining
  M0's own calibration curve for a shape that fits, and the improvement is
  real. But the magnitude stays firmly in "statistically real, economically
  negligible" territory alongside every other result in this hypothesis
  family. The more interesting finding is process, not outcome: the task
  briefing's own prediction of the coefficient's sign was backwards, and a
  naive "negative predicted, positive found → contradicts H007" read would
  have been wrong — the agent verified what the sign actually implies for
  the modeled probability (via a direct comparison against M0's linear
  prediction) before accepting or rejecting the result, catching the error
  rather than propagating it. Full detail: `memory/episodic/EXP-014.yaml`,
  `notebooks/16_m0_1_convexity_term.ipynb`.

---

## EXP-015: H008 — M0.2 two-fold confirmatory test (RSI² + interaction)

- **Date:** 2026-08-21
- **Hypothesis:** H008 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_m0_2_logit_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–014.
- **Outcome:** Fold A (EXP-013/014's original split, reproduced as a
  pipeline sanity check only — not evidence): every value matched EXP-014's
  recorded secondary-model numbers exactly (coefficients, LR test vs. M0.1
  lr_stat=211.55/p=1.16e-46, OOS log loss 0.686910/Brier 0.246890,
  top-decile calibration gap -0.026195).

  Fold B (train on the former test period 2025-06-02–2025-08-31, test on
  the former train period 2024-06-01–2025-06-01, every standardization
  stat and coefficient refit fresh — the actual test): LR test still
  significant (lr_stat=147.49, p=9.4e-33), but the other three
  pre-specified criteria largely fail. Log-loss improvement passes only
  marginally (0.685478 vs. 0.685480, a delta two orders of magnitude
  smaller than Fold A's). Brier moves the **wrong direction** (M0.2
  0.246175 vs. M0.1's 0.246171 — M0.2 is worse). The top-decile calibration
  gap is **worse in magnitude** (0.025042 vs. M0.1's 0.021135) **and flips
  sign** — Fold A's M0.2 was underconfident throughout (worst gap -0.0262);
  Fold B's is overconfident from bin 1 upward (worst gap +0.0250). Result:
  **2 of 4 pre-specified criteria pass — H008 is NOT SUPPORTED.**

  One finding did replicate consistently in both folds: `neg_div_sq_z`
  loses significance inside M0.2 either way (Fold A p=0.22, Fold B
  p=0.10), while `divergence_z*rsi_z` stays significant in both (though
  ~2.4x larger in Fold B than Fold A) — the overlap between the convex
  term and the RSI-quadratic/interaction terms looks like a stable
  property, not fold-specific noise, even though the model's overall
  out-of-sample benefit is not.

- **Lesson:** this is exactly the scenario the two-fold design existed to
  catch. Had EXP-014's already-known Fold-A-equivalent numbers alone been
  promoted to "H008 confirmed" (the thing H008's own Motivation explicitly
  warned against doing), that would have been wrong — refit from scratch
  on a reversed fold, the same five-feature model fails half its
  pre-specified criteria and even reverses the *sign* of its own
  miscalibration pattern. That's a materially stronger form of evidence
  against generalization than "the effect got smaller": the effect's
  qualitative shape isn't stable across which half of the data trains the
  model. Going forward, any future M-series candidate should clear this
  same two-fold (or better) bar before being called confirmatory — a
  single a priori split isn't enough to distinguish a real effect from a
  split-specific artifact when the effect is this small relative to
  sampling noise. Full detail: `memory/episodic/EXP-015.yaml`,
  `notebooks/17_m0_2_two_fold.ipynb`.

---

## EXP-016: H009 — ARX fit-quality gate (no classification rule)

- **Date:** 2026-08-21
- **Hypothesis:** H009 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_arx_v001.yaml
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006) — same rows as EXP-001–015.
- **Outcome:** Six direct-horizon `sm.OLS` fits (session-safe
  `trailing_return` at 10/30/60s as AR terms, `divergence_z`/`rsi_z` as
  exogenous terms, standardized on this experiment's own train split).
  Per-horizon evaluation `n` ranges 9,320,192 (h=10) down to 9,302,416
  (h=300), similar shrinkage pattern to prior session-scoped-outcome
  experiments.

  Out-of-sample RMSE: the ARX model beats **both** a zero-return baseline
  and a training-mean-return baseline at 5 of 6 horizons — only h=300
  fails, losing to the train-mean baseline by 5e-9 RMSE (essentially a
  tie). At least one AR-lag coefficient is significant at p<0.05 at **all
  six** horizons — `trailing_return_10_z` and `trailing_return_60_z` both
  significant at p<1e-30 throughout, with `trailing_return_60_z`'s
  coefficient growing monotonically in magnitude with the horizon
  (-3.28e-06 at h=10 to -6.88e-06 at h=300) and becoming the single
  largest-magnitude coefficient from h=60 on. `divergence_z`/`rsi_z` are
  comparatively small and both flip sign across horizons — a materially
  different, less stable pattern than the AR-lag terms.

  **Decent-fit bar (both criteria required, ≥4/6 each): criterion 1
  (beats both baselines) 5/6 — PASS; criterion 2 (significant AR lag) 6/6
  — PASS. Overall: PASS.** But the RMSE/MAE improvements themselves are
  tiny in absolute and relative terms (~0.06% relative at h=10) — "decent
  fit" means real, non-trivial autoregressive structure was found, not
  accurate point forecasts. Ljung-Box on out-of-sample residuals is
  essentially certain to reject at every horizon (p≈0, expected given
  heavily overlapping forward-return windows across adjacent rows) —
  reported as context only, per the experiment's own design, not a gate.
  No classification rule was built in this experiment; that decision was
  explicitly deferred to a separate, contingent follow-on.

  Implementation note: `statsmodels.stats.diagnostic.acorr_ljungbox` is
  O(n²) internally (no lag-truncation fast path in its `acf(fft=False)`
  call) and was intractable at this project's ~1.9M-row out-of-sample
  scale (a direct call was aborted after 20+ minutes). The statistic was
  instead computed via an FFT-accelerated reimplementation of
  `acorr_ljungbox`'s own formula, verified numerically identical to the
  direct call at n=1,000/10,000/100,000 before being trusted at full
  scale — documented in the notebook as a reusable pattern for any future
  work reaching for Ljung-Box at comparable n.

- **Lesson:** the autoregressive lag terms, not divergence/RSI, carry this
  model's real information content — a materially different picture from
  H006-H008's divergence/RSI-centered models, and useful context for
  whatever a follow-on classification-rule experiment specifies as its
  feature set. The bar was cleared, but narrowly on criterion 1 (h=300
  failed by an essentially negligible margin) and with economically tiny
  absolute improvements throughout — consistent with every prior result in
  this hypothesis family: real, statistically detectable structure,
  nowhere near a demonstrated tradable edge on its own. Full detail:
  `memory/episodic/EXP-016.yaml`, `notebooks/18_arx_baseline.ipynb`.

## EXP-017: H010 — ARX classification rule (max-over-horizons vs. single-horizon control)

- **Date:** 2026-08-22
- **Hypothesis:** H010 (docs/hypotheses.md)
- **Config:** configs/experiments/gc_arx_classify_v001.yaml (identical
  sample/AR-lag/exogenous/split parameters to EXP-016's gc_arx_v001.yaml,
  plus a `classification_rule` block: 0.5 bps cost bar, h=120 control
  horizon, both pre-specified support criteria)
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only — test split
  (2025-06-02–2025-08-31), same rows as EXP-016's test set. ADR-0006
  holdout (2025-09-01 onward) not touched.
- **Outcome:** EXP-016's six `sm.OLS` fits reproduced exactly (no
  refitting) — coefficients spot-checked against `memory/episodic/EXP-016.yaml`
  at all six horizons (12/12 comparisons matched to floating-point
  precision). Common evaluation sample (intersection of all six horizons'
  non-null conditions, test split only): n = 1,907,174, equal to EXP-016's
  own h=300 test n.

  R_multi (`max(predicted_h10...predicted_h300) > 0.5 bps`) flagged 2,307
  rows (0.1210%); R_single (`predicted_h120 > 0.5 bps` control) flagged
  1,664 (0.0872%) — R_multi fires 1.386x more often, the expected
  mechanical winner's-curse signature. R_multi's `h*` distribution is
  heavily concentrated: 93.24% h=300, 6.29% h=120, 0.48% h=180, 0% at
  h=10/30/60 — traceable to the fitted intercept term growing ~2 orders of
  magnitude across horizons (7.6e-08 at h=10 to 3.23e-06 at h=300).

  **Support criteria (both required):** (a) R_multi mean realized return
  at `h*` positive and exceeds 0.5 bps — **FAIL** (-0.0595 bps,
  -$2.01/contract); (b) R_multi mean >= R_single mean — **PASS**
  (-0.0595 bps vs. R_single's -1.4636 bps / -$49.50/contract, i.e.
  R_multi's loss is smaller, not larger). **Overall: NOT SUPPORTED** — one
  failed criterion is decisive.

  The winner's-curse mechanical signature (higher flag rate) is confirmed,
  but the realized-quality degradation it predicts is not — R_multi's loss
  is 24x smaller in magnitude than R_single's, a mixed result rather than
  a clean confirmation either way. Both rules lose money on a per-trade
  basis against a plausible >=$10/contract round-trip cost floor.

- **Lesson:** clearing H009's fit-quality bar authorized building H010,
  but the rule itself is not tradable and fails its own pre-specified
  criterion (a) decisively. R_multi's apparent multi-horizon structure
  collapses almost entirely into "predict at h=300" once the `h*`
  distribution is examined — the model's growing intercept term across
  horizons, not genuine incremental cross-horizon information, drives most
  flagging behavior. This closes out the ARX/classification-rule line with
  a clear negative result: real autoregressive structure exists (H009),
  but it does not translate into a tradable rule at this cost bar, sample,
  or specification (H010). Because the flagged samples here (2,307 /
  1,664 rows) are two to three orders of magnitude smaller than every
  prior M-series/ARX evaluation sample, this result is more exposed to a
  reversed-fold check than EXP-013-016's dense samples were — any future
  revisit should run a second fold (per EXP-015/H008's standard) first.
  Full detail: `memory/episodic/EXP-017.yaml`,
  `notebooks/19_arx_classification_rule.ipynb`.

## EXP-018: H011 cross-asset data — cost estimates (pricing only, no purchase)

- **Date:** 2026-08-22
- **Hypothesis:** H011 (docs/hypotheses.md) — Test plan Step 1 (cost
  review before acquisition, CLAUDE.md Section 16 Step 5)
- **Config:** N/A
- **Dataset:** N/A (pricing only — `metadata.get_cost`, no data downloaded
  or streamed)
- **Outcome:** Priced `ZN.v.0` (10-Year T-Note futures, rates proxy) and
  `6E.v.0` (Euro FX futures, inverse USD proxy) on `GLBX.MDP3`,
  `ohlcv-1s`, continuous symbology — same dataset/schema/symbology as
  Acquisition 001. Full-history (2024-06-01–2026-02-01) combined cost is
  $45.91, exceeding the $38.60 remaining credit (118.9%). Rescoped to the
  development period only (2024-06-01–2025-08-31, ADR-0006) — combined
  cost drops to $35.85 (92.9% of remaining budget, $2.76 left over),
  which fits but leaves almost no margin for any further acquisition.
- **Lesson:** H011's cost review (CLAUDE.md Section 16 Step 5 — "do not
  download expensive data merely to discover its price") surfaced a real
  budget constraint before any purchase: the full-history window used for
  GC/YM isn't affordable for the cross-asset candidates on the remaining
  credit, but scoping to only the development period (which is all H011's
  own test plan needs for an initial confirmatory test, per ADR-0006's
  "reserve later periods for out-of-sample" principle) fits with $2.76 to
  spare. No purchase has been made — this is a pricing record only, kept
  separate from the actual acquisition decision. Full detail:
  `docs/data.md` (Pricing context: H011 cross-asset candidates),
  `notebooks/20_cross_asset_cost_estimates.ipynb`.

## EXP-019: H011 cross-asset data — acquisition (Acquisition 002)

- **Date:** 2026-08-22
- **Hypothesis:** H011 (docs/hypotheses.md) — Test plan Step 2 (acquire)
- **Config:** N/A
- **Dataset:** N/A (this experiment produces DataBento Acquisition 002,
  `docs/data.md`)
- **Outcome:** Submitted and completed the batch job priced in EXP-018's
  development-period-only rescope: `ZN.v.0` + `6E.v.0`, `ohlcv-1s`,
  `GLBX.MDP3`, continuous symbology, 2024-06-01–2025-08-31. Job
  `GLBX-20260822-MLKRHNRXN3`, actual cost $35.85 — matched EXP-018's
  estimate exactly. 30 raw files downloaded and normalized to curated
  Parquet, uploaded to R2 alongside GC/YM. Contract mapping resolved and
  recorded (`docs/data.md` Acquisition 002) — ZN.v.0 stays in the
  post-2023 8-digit instrument-id range throughout this window, 6E.v.0
  stays in the older small-integer range throughout, each a function of
  its own roll/listing cadence relative to the 2023-05-15 id-expansion
  date (same explanation as Acquisition 001's `instrument_id` note, not a
  data-quality issue). $2.76 of the original $125 credit remains.
- **Lesson:** the pre-flight duplicate-job check (list existing jobs,
  compare dataset/schema/symbols/start before submitting) is worth keeping
  as the standard pattern for any future non-interactive acquisition
  notebook — `list_jobs()`'s `symbols` field comes back as a comma-joined
  string, not a list, which is a real gotcha applied against unless
  explicitly split first. This acquisition has *not* yet been through the
  gap/timestamp/session-overlap validation Acquisition 001 got in
  `notebooks/01_data_exploration.ipynb` before use — Treasury and FX
  futures trade on materially different session schedules than COMEX/CBOT
  products, so that validation is a prerequisite for H011's Step 3
  (feature construction), not optional. Full detail: `docs/data.md`
  (Acquisition 002), `notebooks/21_cross_asset_download.ipynb`.

## EXP-020: H011 cross-asset data — validation (ZN/6E)

- **Date:** 2026-08-22
- **Hypothesis:** H011 (docs/hypotheses.md) — data-quality prerequisite
  for Test plan Step 3 (feature construction)
- **Config:** N/A
- **Dataset:** Acquisition 002 (`docs/data.md`) — ZN.v.0 + 6E.v.0
  `ohlcv-1s`, 2024-06-01–2025-08-31
- **Outcome:** `notebooks/22_cross_asset_data_exploration.ipynb` ran the
  same structural checks `01_data_exploration.ipynb` ran for GC/YM
  (gaps, timestamp convention, session structure, contract-mapping
  verification), plus a new four-way session-overlap check across
  GC/YM/ZN/6E specific to H011's joint regression. All checks passed —
  data is not corrupted, mislabeled, or duplicated — but two findings are
  materially different from GC/YM, not "same as before":
  1. **ZN and 6E are sparser than GC/YM at the 1-second level.**
     `pct_1s` (fraction of consecutive rows exactly one second apart) is
     ~35.0% (ZN) / ~35.7% (6E) versus GC/YM's ~53.8% / ~54.9%
     (`01_data_exploration.ipynb`). Same sparse-event-series structure,
     lower density.
  2. **ZN is the thinnest-trading of the four symbols at the minute
     level** (411,910 active minutes over the shared window vs.
     432k–438k for GC/YM/6E) and drives most of the four-way overlap
     shortfall: pairs involving ZN sit at 91.8–92.4% Jaccard overlap
     versus 95.9–96.8% for GC/YM/6E pairs — materially more asymmetric
     than GC/YM's own ~1–3% overnight asymmetry (notebook 01), not the
     same order of magnitude. 89.0% of any-symbol-active minutes have
     bars in all four symbols simultaneously.
  Contract-mapping cross-check: the raw `.dbn.zst` files' embedded
  `DBNStore.mappings` exactly match `docs/data.md` Acquisition 002's
  table (independently derived from `symbology.resolve()`), and
  row-density-per-`instrument_id` shows no duplication or roll-adjacent
  data loss for either symbol. Gap fragmentation is elevated around
  every ZN/6E roll boundary relative to each symbol's own daily
  baseline, generalizing the ADR-0003 roll-liquidity-thinning finding
  (notebook 01, GC/YM) to rates and FX futures.

  A follow-up cell (Section 7, added same day) checked whether
  `session.min_gap_seconds = 900` (15 minutes) — the ADR-0007
  session-boundary threshold every experiment config uses, originally
  calibrated on GC/YM alone (`notebooks/04_rsi_event_study_sessions.ipynb`)
  — still holds for ZN/6E, given finding 1's sparsity difference. Fine-
  grained gap breakdown (same 5-8/8-10/10-15/15-30/30-50/50-59/59-61/
  >61-minute buckets as notebook 04): ZN's ordinary-sparsity tail is
  heavier than GC/YM's (`g_5_8m` = 470 vs. 145/122), but it still resolves
  by ~10-15 minutes, leaving only 15 (ZN) / 9 (6E) events in the
  15-59-minute range before the sharply separated ~60-minute halt cluster
  (244/254 events) — the same near-empty margin GC/YM showed. **900s is
  confirmed for ZN/6E, not just carried over.**
- **Lesson:** validating a new data pull by assuming it will look like a
  previously-validated one (same vendor, same schema, same pipeline)
  would have missed a real, load-bearing difference — ZN's session
  coverage relative to GC/YM/6E is not a minor variation, it's the
  dominant driver of the four-way join gap. H011's feature-construction
  step (Test plan Step 3) needs to asof/backward-join YM, ZN, and 6E onto
  GC individually and should sanity-check the ZN leg's join distances
  specifically, rather than assume all three legs behave like the
  already-validated GC/YM case. The session-boundary threshold check
  (Section 7) is a reminder that a calibrated constant is calibrated
  *against a specific dataset* — reusing `min_gap_seconds=900` without
  checking would have been an assumption, not a fact, even though it
  turned out to still hold. Nothing found here blocks Step 3.
  Full detail: `notebooks/22_cross_asset_data_exploration.ipynb`,
  `docs/data.md` Acquisition 002 (Validation).

## EXP-021: H011 Test plan Step 3 — cross-asset residual feature construction

- **Date:** 2026-08-22
- **Hypothesis:** H011 (docs/hypotheses.md) — Test plan Step 3 (feature
  construction, not yet the M-series evaluation itself)
- **Config:** `configs/experiments/gc_h011_cross_asset_v001.yaml` —
  `return_lookback_seconds=1` (H011's own stated horizon, distinct from
  `divergence()`'s 30s), `regression_window_sessions=20` (~1 trailing
  month, a conventional round choice, not tuned), `standardize_window=300`
  (matches `divergence()` exactly, for comparability), `min_gap_seconds=900`
  (independently confirmed for ZN/6E in EXP-020).
- **Dataset:** GC/YM (Acquisition 001) + ZN/6E (Acquisition 002),
  development period only (2024-06-01–2025-08-31)
- **Outcome:** Implemented `features/cross_asset.py`'s
  `cross_asset_residual()` — computes contemporaneous 1-second returns for
  GC and each reference series, asof/backward-aligns each reference leg
  onto GC's grid with ADR-0007 session-boundary nulling (generalizing
  `divergence.py`'s pairwise logic to three independent legs), fits OLS
  once per GC session using only the trailing 20 sessions strictly before
  it (never the current session's own data — see the module docstring for
  why per-session refit rather than per-row rolling OLS), and standardizes
  the raw residual causally, identically to `divergence()`. Unit-tested
  (`tests/test_cross_asset.py`, 10 tests including an out-of-sample
  manual-OLS cross-check independent of the implementation's own numpy
  code path). Run end-to-end on the real data
  (`notebooks/23_h011_cross_asset_residual.ipynb`): 357 GC sessions,
  9,425,052 rows, computed in 10.6s (no performance concern). Result:
  6.8% null rate (641,623 rows — vs. `divergence()`'s 1.1%, expected given
  the extra 20-session warm-up and three simultaneously-required reference
  legs, but far below EXP-020's 89.0% four-way *minute-level* joint-
  coverage figure, which measures a stricter, non-comparable condition);
  mean/std −0.00015/1.014, close to `divergence()`'s own −0.0008/1.073;
  0.20 correlation with `divergence()` on jointly-defined rows (positive
  but far from redundant); a small, non-clustering fat tail (370/8.78M
  rows with `|z| > 10`, spread across the whole development period with
  no date concentration — ordinary OLS-residual tail behavior, not a
  session-boundary bug, but worth winsorizing or otherwise handling before
  an unregularized Step 4 fit).
- **Lesson:** a per-session OLS refit (rather than per-row rolling) kept
  this computationally trivial (10.6s for ~9.4M rows / 357 sessions) while
  still being strictly causal — the earlier concern about a literal
  per-row rolling regression being intractable at this project's scale
  (echoing the Ljung-Box FFT-reimplementation lesson from H009/EXP-016)
  turned out not to apply once the refit granularity was chosen to match
  the account's own session-scoped constraint (ADR-0007) rather than a
  finer arbitrary cadence. `y - y_hat` on a numpy array carries real NaN
  (not polars null) for unfit sessions — this silently breaks
  `realized_volatility`'s null-aware rolling window unless converted back
  via `.fill_nan(None)` before re-entering polars; caught by the
  `test_cross_asset_residual_null_entirely_below_min_sample_floor` test
  failing with stray `nan`s instead of `None`s, not from a wrong-looking
  final value. Full detail: `src/trading_research/features/cross_asset.py`,
  `tests/test_cross_asset.py`,
  `notebooks/23_h011_cross_asset_residual.ipynb`.

## EXP-022: H011 Test plan Step 4 — M-series evaluation of the cross-asset residual

- **Date:** 2026-08-22
- **Hypothesis:** H011 (docs/hypotheses.md) — Test plan Step 4 (nested LR
  test, out-of-sample log loss/Brier/calibration vs. an M0 baseline; NOT
  Step 5's two-fold confirmation or Step 6's economic check)
- **Config:** `configs/experiments/gc_h011_logit_v001.yaml` —
  label/split/model parameters copied unchanged from `gc_m0_logit_v001.yaml`
  (EXP-013); `cross_asset_residual`'s own construction parameters copied
  unchanged from `gc_h011_cross_asset_v001.yaml` (EXP-021)
- **Dataset:** GC/YM (Acquisition 001) + ZN/6E (Acquisition 002),
  development period only
- **Outcome:** Evaluation sample n=8,770,364 (94.18% of EXP-013's original
  M0-only sample of 9,312,564 — the expected cost of also requiring
  `cross_asset_residual` non-null, not a pipeline discrepancy; this
  notebook re-fits its own M0 baseline on this same sample rather than
  asserting exact equality to EXP-013's numbers, since the sample itself
  legitimately differs, same approach EXP-016/H009's ARX notebook took).
  Chronological split identical to every M-series experiment: train
  n=6,863,654, test n=1,906,710. **Primary model** (`divergence_z + rsi_z
  + cross_asset_residual_z`, nested over M0 = `divergence_z + rsi_z`):
  nested LR test `lr_stat=675.99, df_diff=1, p=4.98e-149` — decisive.
  `cross_asset_residual_z` coefficient −0.021282 (p=8.19e-149), same
  mean-reversion-consistent sign as `divergence_z`'s own established
  coefficient (a negative logit coefficient means a more-negative feature
  value raises P(label) — not a contradiction of this project's framing).
  Out-of-sample: log loss 0.686820 (M0+H011) vs. 0.686911 (M0) vs. 0.687517
  (null) — M0+H011's +0.000091 gain over M0 is ~15% of M0's own +0.000606
  gain over null (H007's M0.1 gained only ~4.6% of M0's own gain, for
  comparison). Brier: 0.246845 vs. 0.246890 vs. 0.247190, a comparable
  ~15% ratio. Top-decile calibration gap: −0.024314 (M0+H011) vs. −0.027994
  (M0, same test set) — 13.15% relative shrinkage (vs. H007's ~3.1%).
  **Secondary, exploratory-only** check (`cross_asset_residual_z`
  replacing `divergence_z` rather than joining it, per H011's own "in
  place of, or alongside" framing): log loss 0.686834, Brier 0.246852 —
  nearly identical to the primary model, since `cross_asset_residual_z`
  is itself partly built from YM's return, the same ingredient
  `divergence_z` uses; not folded into the primary verdict, and no LR
  test performed (not nested in M0).
- **Lesson:** by every Step-4 metric, `epsilon_GC,t` contributes more
  incremental information than H007's convexity term did (H011 is the
  first hypothesis testing a genuinely different mechanism — cross-asset
  co-movement rather than a transformation of GC/YM price data alone —
  and it clears this bar more convincingly than an in-family addition
  did). Still, all improvements are small in absolute terms (pseudo-R²
  0.0004269 → 0.0004987) — a real, larger-than-precedent signal, not
  evidence of a strong or tradable effect on its own. **Not yet
  confirmatory**: per H011's falsification-discipline note and H008's
  standard, Step 5 (two-fold confirmation on a reversed chronological
  split) is required before this positive first-pass result is treated
  as more than exploratory. Full detail:
  `configs/experiments/gc_h011_logit_v001.yaml`,
  `notebooks/24_h011_m_series_evaluation.ipynb`.

## EXP-023: H011 Test plan Step 5 — two-fold confirmation

- **Date:** 2026-08-22
- **Hypothesis:** H011 (docs/hypotheses.md) — Test plan Step 5, H008's
  standard adopted unchanged (all four criteria must pass on a reversed
  fold, stated before that fold was fit)
- **Config:** `configs/experiments/gc_h011_logit_v002.yaml` — identical
  to `gc_h011_logit_v001.yaml` (EXP-022) except a `folds` block (Fold A =
  EXP-022's original split, sanity check only; Fold B = roles reversed:
  train 2025-06-02–2025-08-31, test 2024-06-01–2025-06-01) replaces the
  single `split` block
- **Dataset:** GC/YM (Acquisition 001) + ZN/6E (Acquisition 002),
  development period only
- **Outcome:** Fold A reproduced EXP-022's exact numbers (all pipeline
  sanity-check assertions passed: eval sample n=8,770,364, coefficients,
  LR test `lr_stat=675.99`, log loss/Brier/calibration all matched).
  **Fold B (the actual test) clears 3 of 4 pre-specified criteria**: (1)
  nested LR test remains significant (`lr_stat=368.75`, `p=3.51e-82`,
  refit on Fold B's own ~1.9M-row training set — roughly a quarter of
  Fold A's ~6.86M), (2) out-of-sample log loss improves (+0.000046, about
  half of Fold A's +0.000091), (3) out-of-sample Brier improves
  (+0.000023, about half of Fold A's +0.000045). **(4) The top-decile
  calibration gap does NOT improve** — `|0.015439|` (M0+H011) vs.
  `|0.014163|` (Fold-B M0), a narrow miss (~9% relative). Per H008's
  strict all-four-must-pass rule: **NOT CONFIRMED**.
  `cross_asset_residual_z`'s coefficient sign/significance replicate
  robustly (−0.021282, p=8.19e-149 on Fold A vs. −0.029876, p=4.33e-82 on
  Fold B). Fold B's calibration flips direction entirely relative to Fold
  A (Fold A underconfident throughout; Fold B mostly overconfident), but
  the same flip appears in the Fold-B M0 baseline too — a property of
  this label/split's calibration across the two chronological halves in
  general, not specific to `cross_asset_residual_z`.
- **Lesson:** the same qualitative pattern H008's own Fold B found
  (`notebooks/17_m0_2_two_fold.ipynb`) — calibration direction flipping
  across a chronological reversal — recurs here, on a completely
  different feature and hypothesis family. This is worth carrying
  forward as a general property of this project's 120s/0.5bps label on
  this development-period data, not a one-off. Unlike H008 (2 of 4
  criteria passed, a much weaker replication), H011's coefficient, LR
  test, log loss, and Brier all replicated cleanly — only calibration
  failed, and narrowly — so this is a closer call than H008's, but the
  pre-specified rule makes no allowance for "closer": three of four is
  still not confirmed. Full detail:
  `configs/experiments/gc_h011_logit_v002.yaml`,
  `notebooks/25_h011_two_fold_confirmation.ipynb`.

## EXP-024: H003 (EXP-009) pessimistic cost sanity check

- **Date:** 2026-08-22
- **Hypothesis:** H003 (docs/hypotheses.md) — not a Test plan item; a
  follow-up sanity check per CLAUDE.md Section 17 ("does it survive a
  pessimistic slippage assumption?"), prompted by a user question about
  operationalizing EXP-009 as a trading strategy
- **Config:** N/A (no config — a direct calculation using
  `data.contracts` real contract specs and EXP-009's already-recorded
  figures, not a new model fit)
- **Dataset:** GC.v.0 dev-period close prices (Acquisition 001), used
  only to compute a mean-price basis
- **Outcome:** EXP-009's mean return (+0.173 bps, 95% CI [0.144, 0.202]
  bps) converted to dollars at GC's dev-period mean close ($2,900.99/oz):
  $5.02/contract, CI [$4.18, $5.86]/contract. Compared against two
  benchmarks: (1) this project's own established $10/contract minimal
  floor (one GC tick, spread-only, no commission — already used in
  H010/EXP-017 and referenced throughout H001-H011's docs) — **the
  entire CI sits below it**; (2) a more complete pessimistic all-in
  estimate (~$25/contract: 2-tick round-trip spread, justified by H001
  events skewing toward thinner overnight/Asian-session hours per
  EXP-004, plus an illustrative — not project-sourced — $5 round-turn
  commission) — the shortfall is ~4-5x. Only the median trade (+0.392
  bps, $11.37/contract) clears the minimal floor; the project's
  established convention for this comparison uses the mean, not the
  median.
- **Lesson:** the project's own $10/contract floor, used repeatedly
  elsewhere as a rejection threshold, had never actually been applied to
  H003/EXP-009 specifically until asked. Applying it closes the loop:
  EXP-009 fails even the most charitable, already-established cost
  benchmark in this project, independent of and in addition to H003's
  existing literal-claim rejection. Settles that operationalizing
  EXP-009 as a strategy is not warranted, and that no execution-level
  data purchase (`mbp-1`) is justified by this result. Full detail:
  `notebooks/26_exp009_cost_sanity_check.ipynb`.

## EXP-025: H012 — session-and-threshold-restricted YM operationalization check

- **Date:** 2026-08-22
- **Hypothesis:** H012 (docs/hypotheses.md)
- **Config:** `configs/experiments/ym_gc_rsi_v002.yaml`,
  `configs/experiments/ym_gc_rsi_time_of_day_v001.yaml` (EXP-008's exact
  configs, reused unchanged — no new config file)
- **Dataset:** DataBento Acquisition 001 (`docs/data.md`), `ohlcv-1s`,
  GC.v.0 + YM.v.0, development period only (2024-06-01 – 2025-08-31,
  ADR-0006)
- **Outcome:** Restricted EXP-008's sigma=4.0 YM-target combined event set
  (raw n=1,503, reproduced exactly as a pipeline sanity check) to the US
  session bucket (n=730 raw), then converted to dollars using **YM's own**
  tick-based cost floors ($5.00 minimal one-tick spread, $15.00
  pessimistic two-tick+illustrative-commission) rather than the GC-derived
  $10/$25 figures the hypothesis's Statement had originally (incorrectly)
  cited — GC and YM have different tick values, caught and corrected
  before computing any return figure. Pooled (full dev period): mean
  return climbs to +0.99 bps ($20.91/contract) at h=300s, clearing YM's
  $5 floor from h=30s and the $15/$10 floors at h=180s-300s — the
  strongest-looking single economic figure this project has produced.

  A two-fold split (calendar midpoint of the dev period, 2025-01-15, each
  fold's pipeline recomputed from scratch) overturns this: Fold A
  (n=361) is negative at h=10s/h=120s and never clears $5/contract at any
  horizon; Fold B (n=369) clears $5 at every horizon and $15/$10 at every
  horizon but h=10s, reaching **$37.88/contract** at h=300s — the
  largest dollar figure recorded anywhere in this project, and the
  reason the pooled figure looked so strong. Applying the pre-specified
  support bar (both folds independently positive, >$5/contract, win>50%):
  **0 of 6 horizons pass on both folds.** `n` stays well above the
  fragility threshold in both folds (360-369, >3x the ~30-event
  threshold) — not a small-sample artifact.
- **Lesson:** the single closest-to-viable number this project had found
  (EXP-008's flagged US-bucket figure) does not survive a second,
  independent chronological sample — it was concentrated almost entirely
  in the second half of the development period. This is the same
  qualitative failure mode H008 and H011 each found for a fitted model's
  coefficient/calibration, now reproduced for a pooled event-study dollar
  figure: a pooled statistic that looks like a real edge can be an
  artifact of averaging over a stable-looking whole period that is
  actually two very different halves. Closes EXP-008's "reason for
  further targeted investigation" flag with a decisive no. Does not
  explain *why* Fold B is so much stronger — that would require a new,
  separately-motivated hypothesis, not a further extension of H012. Full
  detail: `notebooks/27_h012_ym_session_threshold_check.ipynb`.
