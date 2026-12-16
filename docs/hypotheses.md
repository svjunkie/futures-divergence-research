# Hypotheses

Document a hypothesis before inspecting results (CLAUDE.md Section 2.7).
Preserve rejected hypotheses — a failed hypothesis is a research result, not a
file to delete. Never edit a hypothesis's stated form after results are known;
if it needs revision, add a new one and note the supersession.

Status values: `proposed` (not yet tested) · `testing` · `supported` ·
`rejected` · `inconclusive`.

---

## H001

**Status:** supported (narrowly — see caveats in Result; not evidence of a
tradable edge on its own)

**Statement:**

GC that diverges negatively from YM while GC RSI(14) is below 50 will have a
higher mean 120-second forward return than GC at unconditional timestamps.

**Motivation:** This is the project's initial working hypothesis (CLAUDE.md
Section 18) — that a sufficiently unusual short-term displacement of gold
relative to a related equity-index market may mean-revert over tens to
hundreds of seconds, particularly when immediate selling pressure is
exhausting and liquidity remains normal.

**Test plan:** Event study per Section 9 — compare mean/median forward return,
win probability, and dispersion at horizons {10, 30, 60, 120, 180, 300}s for
divergence-only, RSI-only, and divergence+RSI conditions, against a random-time
control and against each other. See docs/methodology.md and ADR-0005.

**Result:** EXP-001 (2026-08-21), development period only (2024-06-01 –
2025-08-31), GC/YM `ohlcv-1s`, a priori config
(`configs/experiments/gc_ym_rsi_v001.yaml`: `threshold_sigma=2.0`,
`rsi_period=14`/`threshold=50`, `cooldown=300s`), run once, no threshold
tuning.

At h=120s (H001's stated horizon): combined-condition mean forward return
= +0.173 bps (n=31,997) vs. all-timestamps +0.001 bps (n=20,011) and
random-time control -0.007 bps (n=31,996) — literally higher, as H001
states, and consistently so at **every** horizon tested (10/30/60/120/180/
300s), against **both** the unconditional baseline and the hour-of-day-
matched random-time control. Win probability: 51.0% (combined) vs. 48.6%
(all-timestamps) vs. 47.9% (random control) at h=120s.

However, three things temper this into "supported, not exciting":

1. **Magnitude is economically negligible.** The largest effect across all
   horizons (h=180s) is +0.22 bps. GC's own tick size is roughly 0.4-0.5
   bps; a realistic one-way bid/ask spread is at least comparable. The
   effect is well under half of one round-trip transaction cost, before
   commissions/slippage/latency are even considered — i.e. this does not
   come close to clearing CLAUDE.md's tertiary goal (Section 1.3) or
   Section 17's "does it survive realistic execution" bar. No execution
   simulation was run; none is warranted yet.
2. **RSI adds almost nothing beyond divergence alone.** Divergence-only
   (mean +0.166 bps @ h=120s, n=32,983) and combined (+0.173 bps, n=31,997)
   are nearly identical; RSI-only alone is markedly weaker (+0.080 bps,
   n=80,607). Mechanically, 94.3% of raw bars where the divergence trigger
   fires already have `RSI(14) < 50` (289,642 of 307,171 raw trigger bars)
   — a large negative GC displacement and a recent negative-momentum RSI
   reading are strongly correlated, not independent conditions, so H001's
   RSI filter is close to redundant on top of the divergence filter as
   specified. This is itself a useful finding for future signal design
   (see `memory/semantic/project.md`).
3. **The reported confidence intervals are a first-pass normal
   approximation** (`backtest.metrics.event_study_summary`'s documented
   caveat) that treats each event as an independent draw — a likely-
   too-optimistic assumption given intraday/cross-day correlation
   (CLAUDE.md Section 2.8). All groups' `n` were large (tens of thousands;
   no horizon/group fell below the ~20-30 event fragility threshold), so
   this is not a "driven by a handful of days" concern, but a proper
   whole-trading-day-block bootstrap (`validation/bootstrap.py`, not yet
   built) is needed before treating the apparent statistical separation
   between (d) and the controls as rigorously established.

Full results, plots, and per-horizon tables:
`notebooks/03_rsi_event_study.ipynb`.

**Related:** EXP-001 (`docs/experiments.md`). Natural next steps (not done
here, per ADR-0005's ordering): whole-day-block bootstrap CI, roll-date
exclusion check (GC/YM both roll several times within this development
window), time-of-day / regime falsification tests (Section 11), and, only
if a version of this signal survives those, a first execution-cost
estimate — before any threshold optimization.

**Result (current, supersedes EXP-001 methodologically — see note below):**
EXP-002 (2026-08-21) re-runs the identical event study under
[ADR-0007](adr/0007-session-scoped-return-windows.md)'s session-scoped
return windows (`configs/experiments/gc_ym_rsi_v002.yaml`,
`min_gap_seconds=900`, calibrated from the validated gap distribution, not
tuned against the outcome) — the account this research targets is forced
flat at every session close, so a divergence or forward-return window that
silently spans the daily CME halt or the weekly close doesn't correspond to
an achievable trade. Both `divergence()` (GC and YM session ids passed
separately) and the event-study outcome (GC's own forward return, made
session-scoped by construction — see the notebook's Section 7) are
affected; RSI(14) is deliberately unchanged (ADR-0007's documented
exemption).

At h=120s: combined +0.179 bps (n=31,467, win 51.04%) vs. all-timestamps
+0.003 bps (n=19,994, win 48.59%) vs. random control +0.028 bps (n=31,476,
win 48.85%) — H001's literal comparison holds, consistently across all 6
horizons, same as EXP-001. The largest effect across all horizons is again
+0.22 bps at h=180s, matching EXP-001 to 2 decimal places. RSI(14)<50 still
adds almost nothing beyond divergence: raw-trigger overlap is 94.4% (vs.
94.3% in EXP-001), and `(d)-(c)` at h=120s is +0.005 bps (vs. +0.007 bps in
EXP-001) — both indistinguishable from zero relative to the effect size.
The magnitude-too-small-to-matter conclusion is unchanged: still well under
half a plausible GC round-trip transaction cost.

**This does *not* contradict EXP-001 as a finding — the numbers do not
diverge meaningfully.** Session-scoping did shrink event counts as
ADR-0007 predicted, concentrated at longer horizons (combined-group `n`:
31,509 at h=10s down to 31,401 at h=300s, a 1.53%→1.86% reduction relative
to EXP-001's horizon-flat ~31,997, driven mostly by `gc_divergence` itself
gaining nulls near session boundaries — 322 nulls in EXP-001 vs. 103,502 in
EXP-002 — plus a smaller, horizon-growing exclusion of events whose outcome
window would itself cross a boundary), but no horizon/group in either
experiment fell anywhere near the ~20-30 event fragility threshold, and
every headline statistic moved by an amount that is noise relative to
EXP-001's own first-pass confidence intervals. EXP-002 supersedes EXP-001
as the *current required methodology* (ADR-0007 makes session-scoping the
standard going forward for any claimed time-bounded window) — EXP-001
remains a valid, preserved record of the pre-session-scoping methodology,
not a retracted or contradicted result. Full results:
`notebooks/04_rsi_event_study_sessions.ipynb`.

**Related (EXP-002):** EXP-002 (`docs/experiments.md`), ADR-0007. The
whole-day-block bootstrap CI, roll-date exclusion check, and time-of-day /
regime falsification tests noted above remain open next steps regardless of
session-scoping.

**Falsification backlog (CLAUDE.md Section 11 / docs/methodology.md Section
3):** per ADR-0005, none of these are threshold/parameter tuning — each
reuses the a priori EXP-001/EXP-002 config (`threshold_sigma=2.0`,
`rsi_period=14`/`threshold=50`, `cooldown=300s`) unchanged; they test
whether the already-observed effect survives additional scrutiny, not a
search for a better-looking effect. No further tuning is planned alongside
any of these.

- [x] **Random-time control** — done (EXP-001, EXP-002, group (e)).
- [x] **RSI-only control** — done (EXP-001, EXP-002, group (b)).
- [x] **Divergence-only control** — done (EXP-001, EXP-002, group (c)).
- [ ] **YM vs. cash DJI** — not started. Re-run divergence against the
  published cash Dow (DJI) instead of `YM.v.0` to check whether the effect
  depends on characteristics of the non-tradable cash index rather than a
  tradable futures market (CLAUDE.md Section 4.3). Needs a DJI data source
  not yet acquired.
- [x] **Time-of-day** — done (EXP-004, 2026-08-21). Split into three
  UTC-hour session buckets (US/London/Asian-overnight, chosen from the
  data-validation notebook's diurnal characterization, not fit to this
  outcome). All 18 (bucket × horizon) cells positive; every bucket beats
  its own local baseline. Effect is not concentrated in one session —
  weakest in the highest-liquidity US session, ~2x stronger in the thin
  Asian/overnight session, London near the overall reference. See
  `notebooks/06_time_of_day_falsification.ipynb`.
- [ ] **News/event windows** — not started. Separate events falling near
  scheduled macro releases (FOMC, NFP, CPI, etc.) from ordinary trading;
  needs an economic-calendar reference dataset (`data/reference/`, not yet
  acquired — see the `reference/economic_calendar/` slot in CLAUDE.md
  Section 6's layout). **Blocked on data acquisition**, not merely
  unscheduled.
- [x] **Signal permutation** — done (EXP-006, 2026-08-21). Built a 200-draw
  empirical null from repeated hour-of-day-matched `random_time_control`
  samples (`validation/permutation.py`, new module). EXP-002's observed
  combined-group mean return exceeds the null distribution's 99th
  percentile at **every** horizon (empirical p < 1/200 = 0.005) — a
  materially stronger statement than "beats one control draw," directly
  addressing the CI-optimism caveat above. Scope limitation: this stresses
  the control methodology's own noise floor, not whether divergence/RSI
  adds information beyond time-of-day (already answered by the existing
  (b)/(c)/(e) groups). See `notebooks/08_signal_permutation.ipynb`.
- [x] **Regime tests** — done (EXP-005, 2026-08-21), covering axes (1),
  (2), and (4) below; axis (3) (session) was covered by the Time-of-day
  item above instead of being cross-tabulated separately. GC
  realized-volatility terciles, a new volume/trade-intensity proxy
  (`features/activity.py`, new module), and VIX regime (calm/elevated/
  stressed) all split independently. All 54 (bucket × horizon) cells
  positive, no reversal, nothing near the fragility threshold — H001's
  literal claim survives every split. But two independent volatility
  proxies (GC's own realized vol and VIX) both show the effect is
  **larger**, not smaller, in higher-volatility/stress conditions — the
  opposite of what H001's own Motivation ("liquidity remains normal")
  predicts as the mechanism. See `notebooks/07_regime_falsification.ipynb`.
  Original proposed axes, for reference: (1) GC's own realized-volatility
  regime (terciles via `features.volatility.realized_volatility`) —
  highest priority, since H001's own Motivation explicitly conditions on
  "liquidity remains normal"; (2) a volume/trade-intensity proxy for
  liquidity, complementing (1) since no order-book data has been acquired
  yet; (3) session (overlaps with the Time-of-day item above); (4) a
  market-wide VIX regime (calm/elevated/stressed), reusing
  `data/reference/vix_daily.csv`.
- [ ] **Out-of-sample replication** — deliberately deferred, not merely
  unscheduled: [ADR-0006](adr/0006-chronological-out-of-sample-holdout.md)
  reserves 2025-09-01 onward until a result is finalized and every
  development-period falsification test above has been run. Five of six
  backlog items are now done (random-time control, RSI-only,
  divergence-only, time-of-day, signal permutation, regime tests — six,
  not counting this one); the two remaining (YM vs. cash DJI, news/event
  windows) are both blocked on data acquisition rather than unscheduled.
  Running the holdout early would burn the one untouched confirmation
  sample this project has, before every *runnable* test has been run.

**Falsification backlog synthesis (2026-08-21):** across time-of-day,
regime, and permutation splits, H001's literal claim (combined
divergence+RSI mean forward GC return > unconditional) never reverses or
falls near a fragility threshold — it is a robust, broadly-distributed
statistical pattern, not an artifact of one session, one volatility
regime, or the control methodology's own sampling noise (EXP-006: p <
0.005 at every horizon, a materially tighter statement than the original
single-draw random-time-control comparison). At the same time, EXP-005's
regime split complicates H001's stated *causal story*: the Motivation
explicitly invokes calm, normal liquidity as part of the mean-reversion
mechanism, but the effect is if anything stronger under elevated
volatility/VIX stress, not weaker — a genuine tension between the
statistical result and the proposed mechanism that a future hypothesis
revision should address. None of this changes the economic conclusion
from EXP-001/EXP-002/EXP-003: every split's largest cell remains well
under a plausible GC round-trip transaction cost, so no execution
simulation is warranted by any of this work.

**Result (threshold_sigma=4.0 variant):** EXP-007 (2026-08-21) re-runs
EXP-002's combined event study and EXP-004's time-of-day split at
`divergence_threshold_sigma=4.0` instead of 2.0 — a single, documented, a
priori parameter change (ADR-0005 discipline, same class of change as
EXP-002's session-scoping or EXP-003's target/reference swap), motivated
by wanting rarer, higher-conviction events for a planned alerting
workflow, not a tuning search. Raw combined events drop from 31,518 to
1,740 — only an ~18x reduction (not the ~700x a stationary-Gaussian tail
would predict, consistent with EXP-001's fat-tail finding). The pooled
effect is larger and higher-win-probability than sigma=2.0 at every
horizon (h=120s: +0.449 bps, n=1,740, win 54.43% vs. sigma=2.0's +0.179
bps, win 51.04%). But the time-of-day split that was uniformly robust at
sigma=2.0 (all 18 cells positive) is **not** uniform at sigma=4.0: the US
bucket (n=639) goes negative at 3 of 6 horizons, while London and
Asian/overnight stay clean at every horizon. Full detail in
`docs/experiments.md` EXP-007 and `notebooks/09_gc_ym_sigma4_time_of_day.ipynb`.
This qualifies, rather than overturns, H001's "supported, narrowly"
status — the pooled statistical case strengthens at this threshold, but
session-conditional heterogeneity means a naive all-sessions alerting
rule at sigma=4.0 would inherit the US-bucket instability.

**Related (EXP-007):** EXP-007 (`docs/experiments.md`), EXP-004, ADR-0005.

---

## H002

**Status:** supported (narrowly, and materially weaker than H001/EXP-002 —
see caveats in Result; not evidence of a tradable edge on its own, and
weaker evidence than H001's already-narrow "supported" verdict)

**Statement:**

YM that diverges negatively from GC while YM RSI(14) is below 50 will have a
higher mean 120-second forward return than YM at unconditional timestamps.

**Motivation:** H002 is the target/reference swap of H001 — GC and YM trade
places, so YM becomes the instrument being measured for displacement,
momentum, and forward return, and GC becomes the reference market. It is
**not** expected to behave as a mirror image of H001, for three reasons
worth stating explicitly before any result exists (CLAUDE.md Section 2.7):

1. `features.divergence.divergence()` is not symmetric under a
   target/reference swap. `D_t` for GC-as-target is `trailing_return(GC)`
   minus an asof-aligned `trailing_return(YM)`, evaluated on GC's own tick
   grid and standardized by that diff series' own volatility. Swapping to
   YM-as-target changes the tick grid, the asof-alignment direction, and
   the standardization input — H002's `D_t` is a genuinely different
   statistical object from `-1 × H001's D_t`, not an algebraic mirror image
   of it.
2. RSI(14) on GC and RSI(14) on YM are different indicators, not the same
   indicator applied twice — gold and an equity-index future have different
   volatility clustering and momentum/autocorrelation characteristics, so
   "RSI<50" filters a differently-shaped subset of each series' own
   history.
3. H001's motivation (CLAUDE.md Section 18) is a **gold-specific** economic
   story — gold overshooting on selling pressure and reverting once that
   pressure exhausts (a flight-to-quality/de-risking mechanism). There is
   no a priori reason to expect an equity-index future to exhibit the
   mirror-image behavior when *it* is the instrument that has diverged from
   gold; YM's short-horizon moves are plausibly driven by a different mix
   of mechanisms (trend-following order flow, macro news, sector rotation)
   that doesn't imply the same reversion dynamic. There may be genuine
   lead-lag asymmetry between the two markets rather than a symmetric
   relationship.

H002 therefore functions as a **specificity check on H001's causal claim**,
distinct from the falsification-backlog items above (which test whether
H001's *own* result is robust, not whether the underlying mechanism is
gold-specific). Two informative outcomes: if H002 comes back comparably
strong to H001 (EXP-002: +0.179 bps combined @ h=120s), that's mild evidence
H001's result is a generic short-horizon statistical pattern shared by any
two correlated diverging futures, not the gold-specific mechanism the
motivation describes. If H002 is materially weaker or null, that
corroborates H001's mechanism as asset-specific rather than generic.

**Test plan:** Identical event-study methodology to H001/EXP-002 — same a
priori parameters, unchanged (`threshold_sigma=2.0`, `rsi_period=14`/
`threshold=50`, `cooldown_seconds=300`, horizons
{10,30,60,120,180,300}s), same five comparison groups (all-timestamps,
RSI-only, divergence-only, combined, random-time control), same development-
period restriction (2024-06-01–2025-08-31, ADR-0006). Concretely:

- `features.divergence.divergence(target_prices=YM, ..., reference_prices=GC, ...)`
  — target/reference arguments swapped from H001's call, no code change to
  `divergence.py` itself.
- `features.momentum.rsi(YM_close, period=14)` — same function, called on
  YM's own price series instead of GC's.
- Run **directly under session-scoped windows** ([ADR-0007](adr/0007-session-scoped-return-windows.md),
  `min_gap_seconds=900`) from the start — no need to replicate H001's
  EXP-001→EXP-002 evolution, since session-scoping is already the required
  methodology going forward. Session ids computed independently for YM and
  GC, same as EXP-002.
- The event-detection/metrics infrastructure (`backtest.events`,
  `backtest.metrics`, `validation.controls`) is generic and reusable
  unchanged. `signals.gc_mean_reversion.mean_reversion_conditions()` is
  also logic-generic (takes divergence/RSI series, not GC-specific
  internally) and reusable as-is — though its filename is a minor
  naming mismatch once it's driving a YM-target signal, worth a one-line
  note (not a rename) when implemented.
- New config `configs/experiments/ym_gc_rsi_v001.yaml`, mirroring
  `gc_ym_rsi_v002.yaml`'s structure with `universe.target: YM.v.0` /
  `universe.reference: [GC.v.0]`. Same thresholds — no tuning.
- Compare directly against EXP-002 (not EXP-001, since EXP-002 is the
  current required methodology) at every horizon: effect sign, magnitude,
  win probability, and the RSI-vs-divergence raw-trigger overlap.

**Result:** EXP-003 (2026-08-21), development period only (2024-06-01 –
2025-08-31), GC/YM `ohlcv-1s`, a priori config
(`configs/experiments/ym_gc_rsi_v001.yaml`: identical to EXP-002's
parameters except `universe.target`/`universe.reference` swapped —
`threshold_sigma=2.0`, `rsi_period=14`/`threshold=50`, `cooldown=300s`,
`min_gap_seconds=900` reused from EXP-002's calibration, run once, no
threshold tuning), session-scoped windows (ADR-0007) from the start.

At h=120s (H002's stated horizon): combined divergence+RSI condition mean
forward YM return = +0.076 bps (n=26,455) vs. all-timestamps +0.018 bps
(n=19,977) and random-time control +0.010 bps (n=26,501) — literally
higher, as H002 states. Win probability: 50.10% (combined) vs. 49.01%
(all-timestamps) vs. 48.30% (random control) at h=120s.

However, direct comparison against EXP-002 (H001's current-methodology
result, same instruments, same event-study machinery, target/reference
swapped) shows the effect is **materially weaker, not comparably strong**:

1. **Magnitude is roughly 2.4x smaller at h=120s, and 8-53% of EXP-002's
   magnitude at every horizon tested.** Per-horizon combined-group mean
   return (EXP-003 vs. EXP-002, bps): h10 +0.051/+0.10, h30 +0.040/+0.12,
   h60 +0.074/+0.14, h120 +0.076/+0.18, h180 +0.053/+0.22, h300
   +0.016/+0.20. EXP-003's effect peaks around h=60-120s then decays
   toward zero by h=300s (+0.016 bps, an 8% remnant of EXP-002's h=300s
   effect); EXP-002's grows through h=180s and stays elevated at h=300s.
   Whatever dynamic produces H001's persistent, growing displacement-
   correction in GC does not reproduce as a persistent effect in YM.
2. **The literal (combined > all-timestamps) comparison fails outright at
   h=300s** — combined +0.0156 bps is actually below all-timestamps
   +0.0291 bps (delta -0.0135 bps) — the one horizon among six where
   H002's directional claim does not hold, even loosely. Against the
   random-time control specifically, combined stays at or above the
   control at every horizon, though the h=300s margin is essentially zero
   (+0.0002 bps). EXP-002's combined beat both controls at *every* horizon
   with no exceptions.
3. **Win-probability separation from 50% is smaller and less durable.**
   EXP-003's combined group crosses 50% only at h=120s (50.10%) and h=180s
   (50.28%), dipping back below 50% at h=300s (49.85%) and staying below
   50% at h=10/30/60s. EXP-002's combined group crosses 50% at h=60s and
   stays above 50% through h=300s (50.80%-51.35%).
4. **Divergence and RSI are somewhat less redundant for YM than for GC.**
   Raw-trigger overlap is 89.9% (vs. 94.4% in EXP-002) — RSI(14)<50
   contributes a bit more incremental separation beyond divergence alone
   here (`(d)-(c)` at h=120s: +0.017 bps vs. EXP-002's ~+0.005-0.007 bps),
   though both magnitudes are tiny relative to each group's own return
   dispersion (std ~5 bps at h=120s in both experiments) and neither
   should be read as a robust incremental-information finding without
   further testing.
5. **No group/horizon fell near the ~20-30 event fragility threshold** —
   all groups retained tens of thousands of independent events at every
   horizon, same as EXP-001/EXP-002. The same first-pass normal-
   approximation CI caveat (CLAUDE.md Section 2.8, intraday/cross-day
   correlation) applies here as it did there.

**Assessment against H002's own Motivation:** of the two informative
outcomes it named (comparably strong -> mild evidence of a generic
cross-asset pattern; materially weaker/null -> corroborates H001's
mechanism as gold-specific), the data lands closer to **materially
weaker**. The effect is real — same sign as H001 at 5 of 6 horizons,
positive at every horizon, and the literal h=120s comparison (H002's own
stated horizon) holds clearly — so this is not a null result. But at every
horizon the magnitude is a fraction of EXP-002's, the win-probability
separation is smaller, the effect decays at long horizons where H001's
grows, and the literal directional comparison fails at h=300s where H001's
did not. This corroborates H001's mechanism as at least partially
gold-specific rather than a generic short-horizon statistical pattern
shared by any two correlated diverging futures — consistent with H002's
own Motivation (gold overshooting-and-reverting on exhausted selling
pressure is not obviously mirrored by an equity index that has itself
diverged from gold). It does not rule out *some* shared generic component
(the same-signed, mostly-consistent-direction result at 5/6 horizons is
more than pure noise would produce), so "gold-specific" here means
"meaningfully asset-specific in degree," not "GC's effect is entirely
unrelated to YM's."

**Status rationale:** H002's own literal statement (combined mean forward
YM return at h=120s > unconditional) is supported by the data, using the
same "supported, not exciting" standard applied to H001 — but the evidence
is narrower than H001's: 5 of 6 horizons hold the directional comparison
against all-timestamps (h=300s does not), and the economic magnitude
(largest effect +0.076 bps) is well under half of EXP-002's own
already-too-small-to-trade largest effect (+0.22 bps), so no execution
simulation is warranted here either.

Full results, plots, and per-horizon tables:
`notebooks/05_ym_gc_event_study.ipynb`.

**Related:** H001 (`docs/hypotheses.md`), EXP-002, EXP-003
(`docs/experiments.md`), ADR-0007. H002 is a companion hypothesis, not a
revision of H001 — both are preserved independently regardless of outcome
(CLAUDE.md Section 2.7). H002's result does not retroactively change H001's
own Status or Result — it is evidence *about* H001's causal mechanism
(gold-specificity), not evidence about H001's own literal claim.

**Result (threshold_sigma=4.0 variant):** EXP-008 (2026-08-21) is EXP-007's
H002 analogue — same single a priori parameter change
(`divergence_threshold_sigma=4.0`, was 2.0 in EXP-003), same motivation
(rarer, higher-conviction events for a planned alerting workflow). Raw
combined events drop from 26,528 to 1,503 (~18x, matching EXP-007's
reduction). Unlike EXP-003 (effect decayed and failed the literal
comparison at h=300s), EXP-008's sigma=4.0 effect is larger than EXP-003
at *every* horizon and grows monotonically through h=300s with no
comparison failures anywhere (h=120s: +0.249 bps, n=1,503, win 53.10% vs.
EXP-003's +0.076 bps, win 50.10%). Splitting by the same three time-of-day
buckets as EXP-004/EXP-007: the pooled improvement is driven overwhelmingly
by the US bucket (n=730, +0.99 bps at h=300s), Asian/overnight (n=410) is
modestly positive, and the **London bucket (n=363) reverses sign at all 6
horizons** (-0.06 to -0.63 bps) — only ~1.2 standard errors from zero at
this sample size, directionally suggestive rather than conclusively
established. Notably, EXP-007's fragile bucket was **US**, not London —
the unstable session differs by target instrument, suggesting this
reflects each instrument's own session-liquidity structure rather than a
fixed property of the sigma=4.0 threshold itself. Full detail in
`docs/experiments.md` EXP-008 and
`notebooks/10_ym_gc_sigma4_time_of_day.ipynb`. As with EXP-007, this
qualifies rather than overturns H002's "supported, narrowly, materially
weaker than H001" status — the sigma=4.0 base result is genuinely
stronger and closer to H001's magnitude than EXP-003 was, but a naive
all-sessions alerting rule would inherit London's sign instability, and
the US-bucket-only h=300s figure (+0.99 bps) approaching a plausible
round-trip cost is a reason for further targeted investigation, not yet
evidence of a tradable edge.

**Related (EXP-008):** EXP-008 (`docs/experiments.md`), EXP-007, ADR-0005.

---

## H003

**Status:** rejected (literal claim) — see Result for the more informative
mixed finding underneath the rejection

**Statement:**

For H001's mean-reversion event (GC diverges negatively from YM while GC
RSI(14) is below 50), an exit rule that closes the position at the first
sign of convergence (`divergence >= -exit_threshold_sigma`, a priori
`exit_threshold_sigma = 0.0`) or after `max_horizon_seconds` elapses —
whichever comes first — produces a higher mean per-trade return than
closing at any single one of H001's fixed horizons {10, 30, 60, 120, 180,
300}s, at `max_horizon_seconds = 300` (H001's longest tested horizon).

**Motivation:** Every H001/H002 result to date measures forward returns at
a fixed set of horizons. That was the right way to *compare conditions* for
a falsification study (CLAUDE.md Section 9), but it was never meant as a
claimed exit rule, and H001's own Motivation (CLAUDE.md Section 18)
describes an event with a natural "done" point — a displacement correcting
back toward normal — not a fixed dwell time. Exiting at a fixed horizon
necessarily either cuts a still-converging trade short or holds a
fully-converged one for no reason, in either case adding noise unrelated to
the underlying mean-reversion dynamic H001 is actually testing. H003 asks
whether measuring the trade against its own natural stopping condition,
instead of an arbitrary clock, better isolates that dynamic.

This is deliberately a narrow, mechanical question — a different way to
*measure* the same H001/H002 entry condition, not a new displacement,
momentum, or cross-asset claim. It does not touch `features/` or the entry
side of `signals/` at all.

**Why a separate `exit_threshold_sigma`, not H001's `divergence_threshold_sigma`
reused:** an earlier version of this idea proposed initializing the exit
threshold to the same value as the entry threshold. That was rejected before
being tried: H001's entry fires at `divergence <= -divergence_threshold_sigma`,
so triggering "converged" at that identical magnitude would fire almost
immediately for most events (they start right at the boundary that defines
the trigger), and more fundamentally "how divergent must GC be to enter" and
"how much reversion counts as recovered" are different economic questions
that happen to share units — conflating them would smuggle in an unmotivated
symmetry assumption. `exit_threshold_sigma` is therefore its own explicit,
independently-set parameter (`signals.gc_mean_reversion.convergence_trigger`),
with `0.0` (crossing back through zero) as the simplest, least-arbitrary a
priori default — not tuned, not initialized from the entry side.

**Test plan:** Reuse H001/EXP-002's entry definition unchanged — same a
priori config (`divergence_threshold_sigma=2.0`, `rsi_period=14`/
`threshold=50`, `cooldown_seconds=300`, session-scoped windows per
ADR-0007), no re-tuning of the entry side. New machinery, both direction-
agnostic and generic per ADR-0004 (mirrors `backtest.events.detect_events`'s
existing design — a boolean trigger series in, no threshold logic itself):

- `signals.gc_mean_reversion.convergence_trigger(divergence, exit_threshold_sigma)`
  — boolean "has converged" series; a priori `exit_threshold_sigma = 0.0`.
- `backtest.exits.first_passage_exit(event_timestamps, convergence_triggers,
  prices, timestamps, max_horizon_seconds)` — per event, the first bar where
  `convergence_triggers` is True within `(t, t+max_horizon_seconds]`, or a
  timeout exit at `t+max_horizon_seconds` (identical, by construction, to
  `forward_return` at that horizon) if none is found, or `"undefined"` if
  neither exists (event too close to the end of the data).

Compare, per ADR-0005 discipline (single a priori parameter set, run once,
no threshold search):

1. `first_passage_exit`'s mean/median return, win probability, and mean
   holding time on EXP-002's combined-trigger event set, against
   `event_study_summary`'s fixed-horizon results at each of the six existing
   horizons.
2. The distribution of `exit_reason` (`converged` vs. `timeout` vs.
   `undefined`) — itself informative regardless of the headline return
   comparison. If the large majority of events time out, a convergence-based
   exit is nearly indistinguishable from the h=300s fixed-horizon baseline
   and this hypothesis is close to moot in practice; if most events converge
   well before 300s, that's evidence the fixed horizons were including a lot
   of "already done, still holding" dead time.
3. Whether return-per-unit-holding-time (not just raw return) favors the
   convergence-based exit — a convergence exit that wins on mean return only
   by holding much longer on average is a weaker result than one that wins
   on both.

Explicit falsification-discipline notes to prevent this from becoming an
implicit threshold search (ADR-0005): `exit_threshold_sigma=0.0` and
`max_horizon_seconds=300` are both fixed a priori before any result is
inspected, not swept or chosen after the fact. If `exit_threshold_sigma=0.0`
turns out to look clearly wrong once results are in (e.g. because it barely
differs from a fixed horizon, or converges pathologically fast/slow), the
correct move is a new hypothesis (H00x) with a new stated value — not
silently re-running H003 at a different threshold and keeping the same
write-up.

**Result:** EXP-009 (2026-08-21), development period only (2024-06-01 –
2025-08-31), GC/YM `ohlcv-1s`, a priori config
(`configs/experiments/gc_ym_exit_v001.yaml`: H001/EXP-002's entry
parameters unchanged, plus `exit_threshold_sigma=0.0`,
`max_horizon_seconds=300`, run once, no tuning). H001/EXP-002's entry
pipeline reused unchanged, reproducing its exact raw independent
combined-event count (n=31,518). A single session-safe filter at h=300s —
the longest window either comparison touches — drops 117 events (0.37%) to
n=31,401, held identically across every fixed horizon and the convergence
exit alike (no further per-horizon shrinkage, unlike EXP-001/EXP-002's own
six-horizon table).

**H003's literal claim does not hold**: the convergence exit beats the
three *shortest* fixed horizons on mean return (h10/h30/h60: +0.068/+0.052/
+0.035 bps) but trails the three *longest* (h120/h180/h300: -0.006/-0.051/
-0.026 bps) — 3 of 6, not all 6. On return-per-holding-time instead of raw
mean return, it does better — beating 5 of 6 (all but h10, a short-window
rate artifact): 0.263 bps/60s vs. 0.040-0.242 bps/60s for h30-h300.

The `exit_reason` breakdown is arguably the more informative result: 99.91%
of events converge well before the 300s cap (mean holding 39.4s, median
32.0s) — far faster than even h60, the shortest horizon it loses ground
against on return-per-time. So this exit rule is mechanically almost
nothing like a fixed h=300s exit despite sharing that cap; it behaves as a
fast, largely self-terminating rule. Its win probability (57.08%) is well
above any fixed horizon's (47.5%-51.4%), and its own median return (+0.392
bps) exceeds every fixed horizon's *mean* — but neither should be read in
isolation: a higher win probability is close to mechanically guaranteed for
any rule that only exits once price has already moved favorably, not
independent evidence of a better rule, and the small mean-return shortfall
against h120-h300 is within this project's usual first-pass CI noise
(`ci_95` on the overall convergence-exit mean: [0.144, 0.202] bps). The
27-event (0.09%) timeout tail is itself net negative (mean -0.440 bps) and
plausibly explains part of that shortfall.

**Assessment:** a genuine mixed result — not a clean confirmation of H003
as literally stated, and not a reason to prefer fixed horizons outright
either. It does not change H001/H002's own already-established "supported,
narrowly, economically negligible" status: every mean-return figure here
(largest +0.224 bps at h180) remains well under a plausible GC round-trip
transaction cost, so no execution simulation is warranted by this result
alone. If a convergence-based exit is pursued further, the natural next
step is not re-tuning `exit_threshold_sigma`/`max_horizon_seconds` against
this outcome (that would violate ADR-0005) but a new, separately-motivated
hypothesis stating a different a priori value up front.

Full results, tables, and the corrected sanity-check discrepancy note (see
below): `notebooks/11_convergence_exit.ipynb`.

**Related:** H001, H002 (`docs/hypotheses.md`), EXP-002, EXP-009
(`docs/experiments.md`), ADR-0004, ADR-0005, CLAUDE.md Sections 1.1 and 9.

**Result (threshold_sigma=4.0 variant):** EXP-011 (2026-08-21) re-runs
EXP-009's exact convergence-exit methodology at
`divergence_threshold_sigma=4.0` instead of 2.0 — the same single a priori
change EXP-007 applied to H001's plain event study
(`configs/experiments/gc_ym_exit_sigma4_v001.yaml`, run once, no tuning).
Raw independent combined events reproduce exactly (1,740, matching EXP-007);
session-safe filter drops only 2 events (0.115%) to n=1,738.

**H003 still does not hold in its literal form at this threshold either.**
The convergence exit's mean return (+0.280 bps, 95% CI [0.020, 0.541] bps)
beats the three shortest fixed horizons (h10/h30/h60) and loses to the
three longest (h120/h180/h300, deltas -0.167/-0.029/-0.048 bps) — the
**same 3-of-6 split as EXP-009** — while `exit_reason` remains dominated by
fast convergence (99.83% before the 300s cap, mean holding 39.2s, nearly
identical to EXP-009's 39.4s) and win probability stays well above any
individual fixed horizon's (57.59% vs. 51.6%-54.4%).

This qualitative shape surviving an ~18x change in sample size (31,401 →
1,738) is a genuine robustness check on EXP-009's finding, not an artifact
of that experiment's particular sample. Two things temper how much weight
to put on it: the confidence interval here is ~9x wider than EXP-009's, so
the specific magnitudes of the h120/h180/h300 shortfalls are statistical
noise at this n even though the sign pattern matches; and one real (not
noise) difference did emerge — return-per-holding-time versus fixed
horizons is measurably weaker at sigma=4.0 (beats 4 of 6, losing h10 *and*
h30, vs. EXP-009's 5 of 6 losing only h10), because both short-horizon
fixed rates are themselves elevated at this rarer, higher-conviction
threshold (consistent with EXP-007's finding that the entry-anchored
effect is larger at sigma=4.0 across every horizon, including short ones)
— a fixed short exit becomes relatively *more* attractive, not less, once
entries are this selective. Full results:
`notebooks/13_convergence_exit_sigma4.ipynb`.

**Cost sanity check (EXP-024, 2026-08-22):** does EXP-009's mean return
survive a pessimistic transaction-cost assumption (CLAUDE.md Section 17)?
No. Converted to dollars via `data.contracts.bps_return_to_dollars` at
GC's own dev-period mean close ($2,900.99/oz): EXP-009's mean is
$5.02/contract, 95% CI [$4.18, $5.86]/contract. **The entire CI sits
below this project's own established $10/contract minimal round-trip
floor** (one GC tick, spread-only, no commission — the same floor used in
H010/EXP-017) — not just the point estimate. Against a more complete
pessimistic all-in estimate (~$25/contract: 2-tick spread + an
illustrative, not project-sourced, $5 commission), the shortfall is
roughly 4-5x. Only the median trade (+0.392 bps, $11.37/contract) clears
even the minimal floor, and the project's established convention for
this comparison uses the mean, not the median, precisely because a
skewed distribution makes the median unreliable for per-trade cost
coverage. This independently reinforces H003's rejection — EXP-009's
convergence-exit rule does not survive even a minimal cost floor, let
alone a realistic one — and settles that operationalizing it as a live
strategy is not warranted; no execution-level investment (`mbp-1` data,
an execution simulator) is justified by this result. Full detail:
`notebooks/26_exp009_cost_sanity_check.ipynb`.

**Related (EXP-011):** EXP-011 (`docs/experiments.md`), EXP-007, EXP-009,
EXP-024, ADR-0005.

---

## H004

**Status:** rejected

**Statement:**

GC exhibits a positive mean forward return, measured from the *convergence
timestamp itself* (the point where an H001 event's divergence first crosses
back through zero, per H003/EXP-009's `first_passage_exit`), at horizons
{10, 30, 60, 120, 180, 300}s — i.e. GC continues to drift in the same
(reversion) direction for some time *after* the original displacement has
already resolved, rather than the displacement's correction being
essentially complete once convergence occurs.

**Motivation:** EXP-009 (H003) found a tension worth its own hypothesis:
median time-to-convergence was 32s, yet the fixed-horizon mean return kept
*growing* through h180 (+0.224 bps) before rolling off at h300 (+0.198
bps) — i.e. roughly 150 seconds of favorable drift appears to continue
past the point where the original divergence condition has already been
satisfied. EXP-009 could not distinguish two explanations for this:

1. **Real post-convergence continuation** — once GC's short-term
   displacement relative to YM has corrected, some separate momentum-like
   or order-flow-driven tendency causes price to keep moving in the same
   direction for a further, economically distinct period.
2. **An artifact of anchoring returns at the original entry.** EXP-009's
   fixed horizons are measured from the *original* divergence-trigger
   timestamp, not from convergence — a longer fixed horizon from the same
   fixed starting point will mechanically capture more of the same
   original displacement's own resolution for events that converge slowly,
   even with no separate continuation effect at all. EXP-009's own data
   cannot rule this out, because every fixed-horizon return share the same
   entry anchor as the (fast, ~32s-median) convergence measurement.

H004 isolates explanation (1) from (2) by re-anchoring the outcome variable
at the convergence timestamp itself, for every event that actually
converged (per EXP-009, 99.91% of them) — a genuinely different starting
point per event, not a longer window from a shared fixed one. If H004 is
supported, that's real evidence of a second, distinct signal component
(continuation after reversion) worth its own exit-design and eventually
its own falsification backlog. If it's null/matches its control, EXP-009's
h180 peak is better explained by (2) — a same-anchor artifact — and a
first-convergence exit is close to as good as this signal construct gets.

**Test plan:** Reuse H001/EXP-002/EXP-009's entry pipeline and parameters
unchanged (`divergence_threshold_sigma=2.0`, `rsi_period=14`/`threshold=50`,
`entry cooldown_seconds=300`, `exit_threshold_sigma=0.0`,
`max_horizon_seconds=300`, session-scoped windows per ADR-0007) — no new
library code is needed; every step below reuses existing, already-tested
functions.

1. Take EXP-009's `first_passage_exit` output, restricted to
   `exit_reason == "converged"` rows (n=31,374 in EXP-009). Their
   `exit_timestamp` values are the candidate convergence timestamps.
2. **Re-deduplicate these convergence timestamps with the same
   `cooldown_seconds=300` used for the original entries** (build a boolean
   trigger series True at those timestamps on GC's own bar grid, then
   `backtest.events.detect_events` — identical mechanism, same a priori
   cooldown value, not re-derived). This matters because two original
   entries only 300s+ apart at their own trigger times can converge closer
   together than 300s apart (e.g. a slow ~299s convergence followed
   shortly by a fast ~30s convergence on the next entry) — without this
   step the convergence-timestamp sample could itself suffer the
   overlapping-event inflation CLAUDE.md Section 2.8 warns against. Report
   how much this dedup step shrinks n from 31,374.
3. Compute GC's session-scoped forward return
   (`features.returns.forward_return(..., session_ids=gc_sessions)`) at
   each of the same six horizons {10,30,60,120,180,300}s, anchored at the
   deduplicated convergence timestamps — reusing H001's own horizon set
   for direct comparability across the hypothesis family, not a
   newly-chosen value.
4. Build a matched control: `validation.controls.random_time_control`,
   hour-of-day-matched to the deduplicated convergence-timestamp
   distribution (same role as H001/EXP-002's group (e) — without it, a
   positive result could just mean "GC drifts up at whatever time of day
   convergence tends to happen," not a convergence-specific effect).
5. Compare via `backtest.metrics.event_study_summary` (or the
   `session_scoped_event_study` helper pattern from `notebooks/
   04_rsi_event_study_sessions.ipynb`/`11_convergence_exit.ipynb`): mean/
   median return, win probability, and confidence interval, convergence-
   anchored vs. control, at every horizon.

Falsification-discipline note (ADR-0005): every parameter above is reused
unchanged from H001/H003's own a priori values (entry condition, entry
cooldown, exit threshold, horizon set) — nothing here is newly tuned. The
only new methodological element is the re-anchoring itself and its
required re-dedup step (2), both fully specified before any result is
inspected.

**Result:** EXP-010 (2026-08-21), development period only (2024-06-01 –
2025-08-31), GC/YM `ohlcv-1s`, a priori config
(`configs/experiments/gc_ym_convergence_drift_v001.yaml`: identical to
EXP-009's parameters, no new tunable value, run once). EXP-009's entry
pipeline and `"converged"` event subset reproduced exactly (31,518 raw
independent → 31,401 session-safe → 31,374 converged, all three
assertions passed byte-for-byte — this pipeline is now confirmed stably
reproducible, not a one-off). Step 2's re-dedup of the candidate
convergence timestamps (same a priori 300s cooldown as the entry side)
dropped 1,077 of them (3.43%) as insufficiently independent — confirming
the Motivation's stated concern was real, not hypothetical.

**H004 is not supported.** Re-anchoring the outcome at each event's own
convergence timestamp collapses EXP-009's apparent post-convergence drift
almost entirely: mean returns run -0.033 to +0.043 bps across the six
horizons (vs. EXP-009's original-entry-anchored +0.104 to +0.224 bps) —
negative at h10/h30, only marginally and inconsistently positive from h60
on, 3-13x smaller wherever both are positive, with no growing-then-rolling-
off hump analogous to EXP-009's h180 peak. Against a matched hour-of-day
random-time control, the convergence-anchored series beats the control on
mean return at only 3 of 6 horizons (h60/h120/h180) and on win probability
at a *different* 3 of 6 (h120/h180/h300) — the two "winning" horizon sets
don't even agree with each other — and is clearly below its control at
h10 (delta -0.029 bps), the opposite direction from H004's prediction. The
single largest, directionally-consistent delta (h120, +0.034 bps beating
its control) is comparable to or smaller than that horizon's own
first-pass CI half-width.

**Assessment:** this result favors explanation (2) from H004's own
Motivation — EXP-009's apparent post-convergence drift is better explained
as an artifact of every fixed horizon sharing the same original,
slow-to-resolve entry anchor, not as a separate real continuation effect.
Two independent pieces of evidence triangulate on this: the shape/magnitude
comparison against EXP-009's own curve, and the convergence-anchored
series' own failure to separate from its matched control. This does not
fully rule out a small residual real-continuation component (h120's delta
is the largest and directionally consistent with H004), but any such
residual is an order of magnitude smaller than EXP-009's fixed-horizon
figures and not statistically separated from the control at this sample
size — not enough to justify a two-stage "hold past convergence" exit
design. Combined with H003's own result, the practical implication for
exit design is that a first-convergence exit is close to as good as this
signal construct gets; further gains are more likely to come from a
different signal component entirely than from a more elaborate exit rule
layered on the same divergence/RSI entry.

Full results, tables, and the control comparison:
`notebooks/12_convergence_drift.ipynb`.

**Related:** H001, H003 (`docs/hypotheses.md`), EXP-009, EXP-010
(`docs/experiments.md`), ADR-0005, ADR-0007, CLAUDE.md Section 2.8.

---

## H005

**Status:** rejected (literal claim) — see Result for the more informative
shape/speed comparison against H003 underneath the rejection

**Statement:**

For H002's mean-reversion event (YM diverges negatively from GC while YM
RSI(14) is below 50), an exit rule that closes the position at the first
sign of convergence (YM's own divergence `>= -exit_threshold_sigma`, a
priori `exit_threshold_sigma = 0.0`) or after `max_horizon_seconds = 300`
elapses — whichever comes first — produces a higher mean per-trade return
than closing at any single one of H002's fixed horizons {10, 30, 60, 120,
180, 300}s.

**Motivation:** H005 is H003's target/reference-swapped counterpart, in
exactly the sense that H002 is H001's — YM becomes the instrument whose own
divergence/convergence and forward return are measured, GC becomes the
reference. It exists for the same reason H002 did: to check whether a
finding established on GC generalizes to YM, or is gold-specific. H002 and
EXP-003/EXP-008 already established that the entry-side effect itself does
*not* mirror H001 symmetrically — H002's effect is materially weaker (8-53%
of H001's magnitude at every horizon in EXP-003) and its session-conditional
fragility sits in a *different* session than H001's (London for YM vs. US
for GC, at threshold_sigma=4.0 in EXP-008). There is no a priori reason to
expect H003's own exit-rule finding (fast, ~30-40s median convergence;
convergence exit beats short fixed horizons but not the three longest) to
transfer to YM either — YM's own convergence speed and exit-rule shape are
open questions, not assumed to match GC's.

**Test plan:** Identical mechanics to H003 — reuse H002/EXP-003's entry
pipeline and parameters unchanged (`divergence_threshold_sigma=2.0`,
`rsi_period=14`/`threshold=50`, `cooldown_seconds=300`, session-scoped
windows per ADR-0007), with the exit-side machinery applied to **YM's own**
price/timestamp series (not GC's) — `signals.gc_mean_reversion.
convergence_trigger` on YM's own divergence series, `backtest.exits.
first_passage_exit` on YM's own close/timestamps, same a priori
`exit_threshold_sigma=0.0`/`max_horizon_seconds=300` as H003, not re-derived
for YM. Compare, per ADR-0005 discipline (single a priori parameter set,
run once, no threshold search):

1. Convergence-exit mean/median return, win probability, and mean holding
   time on H002/EXP-003's combined-trigger event set, against the
   fixed-horizon baseline at each of the six existing horizons, on an
   identically-filtered (session-safe through h=300s) event set — same
   structure as EXP-009.
2. The `exit_reason` distribution (`converged`/`timeout`/`undefined`).
3. **Direct comparison of YM's own convergence speed against H003's GC
   result** (median/mean holding time) — informative regardless of the
   headline return comparison, and a new data point for the
   session-liquidity-structure story already flagged in EXP-007/EXP-008
   (each instrument's own fragile session differed there; whether each
   instrument's own convergence speed differs here is a related, previously
   untested question).
4. Dollar-denominated per-trade mean return (`data.contracts.
   bps_return_to_dollars`, YM.v.0's $5-per-point multiplier), alongside the
   bps figures — a cheap, already-available addition (the module didn't
   exist when H003/EXP-009 was first run) that connects directly to this
   project's own EV-sizing questions.

Falsification-discipline note (ADR-0005): every parameter is reused
unchanged from H002/H003's own a priori values; nothing here is newly
tuned. A full time-of-day/regime falsification pass on this result is
explicitly out of scope for this experiment (consistent with this
project's own ordering — falsification effort is spent once a result looks
economically interesting, not automatically on every new event-study
variant); it remains a natural follow-up if H005's result warrants it.

**Result:** EXP-012 (2026-08-21), development period only (2024-06-01 –
2025-08-31), GC/YM `ohlcv-1s`, a priori config
(`configs/experiments/ym_gc_exit_v001.yaml`: H002/EXP-003's entry
parameters unchanged, plus H003's own exit-side values
`exit_threshold_sigma=0.0`/`max_horizon_seconds=300`, run once, no
tuning). H002/EXP-003's entry pipeline reproduced exactly (n=26,528 raw
independent combined events). Session-safe filter at h=300s (applied to
YM's own forward return) drops 122 events (0.46%, higher than EXP-009's
GC-side 0.37%) to n=26,406.

**H005's literal claim does not hold**, and — more informatively — it
fails in a *different shape* than H003 did. The convergence exit beats 4
of 6 fixed horizons on mean return (h10/h30/h180/h300: +0.009/+0.020/
+0.006/+0.044 bps) but loses to the two *middle* horizons (h60/h120:
-0.015/-0.017 bps), because YM's own fixed-horizon mean-return curve is
non-monotonic (dips at h30, peaks at h120, declines to h300) — unlike
GC/H003's, which grew through h180 before rolling off only at h300. So
this isn't simply "H003's pattern, weaker" — H002's entry-side effect was
already known to be weaker and structurally different from H001's
(EXP-003), and that structural difference propagates into the exit-rule
comparison too, not just the magnitude. On return-per-holding-time the
convergence exit still does well, beating 5 of 6 (all but h10, the same
short-window rate artifact seen in EXP-009/EXP-011).

**Convergence speed (Test plan item 3):** YM converges consistently
slower than GC across every metric checked — mean holding 43.22s vs. GC's
39.42s (+9.6%), median 34.0s vs. 32.0s (+6.3%), timeout share 0.16% vs.
0.09% — small but real and same-direction on all three axes, though both
instruments remain on the same tens-of-seconds convergence timescale (not
a qualitative regime difference). This adds a new, complementary data
point to EXP-007/EXP-008's finding that each instrument's fragile
*session* also differs (US for GC, London for YM at sigma=4.0): GC and YM
increasingly look like they have genuinely distinct, not merely
scaled-down-mirror, short-horizon liquidity/convergence dynamics.

**Dollar terms (Test plan item 4):** using `data.contracts.
bps_return_to_dollars` with YM.v.0's $5/point multiplier and the sample
mean close (42,270.92 points) as price basis, the convergence exit is
+$1.25/contract/trade; fixed horizons range $0.33 (h300) to $1.61 (h120)
— every figure economically trivial, consistent with H002's own
already-established negligible magnitude.

**Assessment:** does not change H002's own "supported, narrowly, weaker
than H001" status. Combined with H003's own result, the practical
implication is unchanged — a first-convergence exit doesn't beat every
fixed alternative on either target instrument, and the specific way it
falls short differs by instrument (long horizons only for GC; middle
horizons for YM), which is itself evidence against treating this exit-rule
family as generalizing cleanly across instruments. No execution
simulation is warranted by any figure here.

Full results, tables, and the GC-vs-YM speed comparison:
`notebooks/14_convergence_exit_ym_target.ipynb`.

**Related:** H002, H003 (`docs/hypotheses.md`), EXP-003, EXP-007, EXP-008,
EXP-009, EXP-012 (`docs/experiments.md`), ADR-0004, ADR-0005, ADR-0007.

---

## H006

**Status:** supported (narrowly — statistically real, economically
negligible, same standard applied to H001; see Result for the calibration
finding that qualifies it further)

**Statement:**

A logistic regression using GC's own continuous divergence (`D_t`) and
RSI(14) at time `t` as predictors (**M0**, CLAUDE.md Section 10) produces
better-calibrated, lower-log-loss, lower-Brier-score out-of-sample
predictions of

$$Y_t = \mathbb{1}\{R_{GC,t+120s} > 0.5\text{ bps}\}$$

than an intercept-only (unconditional-prevalence) baseline, evaluated at
every GC timestamp with non-null `D_t`, RSI(14), and session-scoped
120-second forward return.

**Motivation:** Every result so far (H001-H005) has used divergence/RSI
only as *boolean trigger conditions* feeding an event study — asking
"is the mean return higher conditional on this discrete event" but never
"how much information do the continuous values of these two features
carry about a real trading outcome, probabilistically." M0 is explicitly
the baseline entry point of CLAUDE.md's own next methodological stage
(Section 10's `M0 = divergence + RSI` → `M1 = M0 + order-flow` → ... →
`M5`) — event study, conditional-return analysis, and controls/
falsification (Sections 9/11) are now reasonably well covered for H001; a
simple statistical model is the next step per ADR-0005's ordering, not
another event-study variant.

`TransactionCosts = 0.5 bps` and "evaluate over all timestamps where the
needed features are non-null" are both explicit, user-settled a priori
choices (this conversation, 2026-08-21) — not tuned after seeing a result,
and not the same figure as any specific horizon's observed mean effect
(which has ranged roughly 0.02-0.45 bps across H001-H005's own results;
0.5 bps is a deliberately round, standalone cost assumption, with the
Statement itself noting other bars may be set later). The horizon (120s)
reuses H001's own originally-stated primary horizon rather than
introducing a new a priori choice.

**Test plan:**

1. **Label.** `Y_t = 1{forward_return(GC, session_ids=gc_sessions,
   horizon_seconds=120, kind="simple") > 0.0005}` (0.5 bps as a fractional
   return). Session-scoped per ADR-0007, consistent with every outcome
   measurement since EXP-002 — an outcome whose window would cross a
   session boundary is null, not labeled, since it doesn't correspond to
   an achievable trade.
2. **Features.** `D_t` (`features.divergence.divergence`, session-scoped,
   same `lookback_seconds=30`/`standardize_window=300` as every prior GC
   experiment) and RSI(14) (`features.momentum.rsi`, unchanged — RSI
   remains exempted from session-scoping per ADR-0007), both left
   **continuous** (not thresholded into `mean_reversion_conditions`'s
   boolean triggers) — the whole point of M0 is to let the model find its
   own relationship to the outcome rather than being handed H001's
   pre-chosen threshold.
3. **Evaluation sample.** Every GC timestamp in the development period
   (2024-06-01 – 2025-08-31, ADR-0006) where `D_t`, RSI(14), and the
   session-scoped 120s forward return are all non-null — this is a dense,
   all-bars sample, not restricted to H001's sparse
   divergence-triggered event set (per this conversation's own
   clarification: M0 should be able to discover the informative region of
   `(D_t, RSI_t)` space from data, not only be tested on bars H001 already
   flagged as interesting).
4. **Train/test split.** Chronological, not random (CLAUDE.md Section 5)
   — the true out-of-sample holdout (2025-09-01 onward, ADR-0006) stays
   untouched; this split is entirely *within* the development period.
   Proposed a priori boundary: **train on 2024-06-01 through 2025-06-01
   (~80% of the development period by calendar days), test on 2025-06-02
   through 2025-08-31 (~20%)** — a single simple split, not k-fold
   walk-forward CV (CLAUDE.md Section 2.9: don't build CV infrastructure
   before a first, simpler pass shows it's needed). Feature standardization
   (z-scoring `D_t`/RSI for the logistic regression) uses train-set mean/std
   only, applied to both splits, to avoid leakage.
5. **Model.** `statsmodels` `Logit`/GLM-Binomial (already in this
   project's declared stack, CLAUDE.md Section 3.2) fit on the training
   split; report coefficients, standard errors, and p-values.
6. **Evaluation, out-of-sample only** (CLAUDE.md Section 10): log loss,
   Brier score, a calibration comparison (predicted probability vs.
   realized frequency, binned), and a likelihood-ratio test against the
   intercept-only null model fit the same way. Report training-set label
   prevalence (base rate of `Y_t=1`) alongside these, since log
   loss/Brier are only informative relative to that base rate. A higher
   raw classification accuracy alone is explicitly **not** sufficient
   evidence of a useful signal (CLAUDE.md Section 10) — do not lead with
   it.
7. **Economic sanity check.** For the out-of-sample split only, using
   `data.contracts.bps_return_to_dollars`: does thresholding M0's
   predicted probability (e.g. at the training-set base rate, as a simple
   a priori cutoff — not tuned against the test set) produce a positive
   mean dollar return per contract on the flagged subset, and how does
   that compare to the same test period's unconditional mean return? This
   is a sanity check, not a full backtest — position sizing, execution
   simulation, and cost-net P&L remain future work (CLAUDE.md Section 1.3).

Falsification-discipline note (ADR-0005): the label threshold (0.5 bps),
horizon (120s), evaluation sample (non-null-feature bars), train/test
boundary (2025-06-01), and probability cutoff (train-set base rate) are
all fixed a priori, before any result is inspected. If any of them look
wrong in hindsight, the correct move is a new hypothesis (H00x) stating a
new a priori value, not silently re-fitting M0 against the test-set result
(which would be exactly the "data snooping" CLAUDE.md Section 2.8 warns
against, now with extra force since a model, not just a threshold, is
being fit).

**Result:** EXP-013 (2026-08-21), development period only (2024-06-01 –
2025-08-31), GC `ohlcv-1s`, a priori config
(`configs/experiments/gc_m0_logit_v001.yaml`: label horizon=120s/
cost=0.5bps, chronological 80/20 split, train-base-rate cutoff, all fixed
before any result was inspected, run once). Two new library modules
(`backtest.labels.exceeds_cost_label`, `validation.calibration` —
`log_loss`/`brier_score`/`calibration_table`/`likelihood_ratio_test`, pure
numpy/scipy/polars) were required and are fully tested (26 new tests, 192
total). Evaluation sample: n=9,312,564 (98.81% of raw GC bars) with
non-null divergence/RSI/label — dense, not H001's sparse triggered event
set. Label prevalence 44.00%. Chronological split: train n=7,402,980
(2024-06-01–2025-06-01, prevalence 43.83%), test n=1,909,584
(2025-06-02–2025-08-31, prevalence 44.66%).

**M0's coefficients are signed exactly as H001 predicts and highly
significant** (divergence_z -0.0068, p=1.8e-12; rsi_z -0.0444, p≈0;
pseudo-R²=0.00043), and the LR test against an intercept-only null is
essentially certain (llr=4380.62, p≈0 — statsmodels' built-in result and
an independent hand-rolled cross-check via the new `likelihood_ratio_test`
function agree to 5 decimal places). **Out-of-sample, M0 beats the null
baseline on both proper scoring rules**: log loss 0.686970 vs. 0.687579,
Brier 0.246919 vs. 0.247220 — small, real improvements. This is a
meaningfully stronger form of evidence than H001's own event-study result:
it doesn't depend on H001's original `divergence<=-2, RSI<50` threshold at
all — a dense, continuous-feature model finds the same signed relationship
over every valid GC timestamp.

**The calibration table is the most informative single result, and it
qualifies the headline finding.** Every one of 10 quantile bins is
underconfident (predicted probability below realized frequency), but the
gap is not uniform — it grows monotonically from -0.0010 (bottom decile of
predicted probability) to -0.0301 (top decile). M0 understates the label
probability most severely exactly where its own signal is strongest,
suggesting its linear-in-standardized-features functional form is leaving
real structure on the table — a natural candidate for a non-linear term or
for what M1 should add, not just "layer on more features unchanged."

**Economic sanity check** (flag test-set rows where P(label) exceeds the
train base rate, `data.contracts.bps_return_to_dollars`): flagged mean
forward return +0.136 bps ($4.59/contract) vs. unconditional +0.047 bps
($1.58/contract) — real, roughly 3x larger, still far below a plausible
GC round-trip transaction cost. Not a backtest; no position sizing or
extrapolation performed.

**Assessment:** H006 is supported by the same "statistically real,
economically negligible" standard already applied to H001 — now
independently confirmed in a genuinely different framework (dense sample,
continuous features, probabilistic evaluation) rather than a restatement
of the event-study result. With n in the millions, coefficient p-values
alone are close to meaningless as an economic-significance signal (a
textbook statistical- vs. practical-significance gap) — log loss, Brier,
calibration, and the dollar figures are the metrics that actually carry
information here, consistent with CLAUDE.md Section 10's own instruction
not to lead with accuracy or significance alone. The calibration finding
is the clearest lead for M1: rather than only adding a new feature family
unchanged, first understand what M0's linear form misses in the region
where its own signal is strongest.

Full results and tables: `notebooks/15_m0_baseline.ipynb`.

**Related:** H001 (`docs/hypotheses.md`), EXP-013 (`docs/experiments.md`),
ADR-0005, ADR-0006, ADR-0007, CLAUDE.md Sections 2.8, 5, and 10,
`docs/methodology.md` Section 4.

---

## H007

**Status:** supported (narrowly — real, disciplined improvement over M0,
still economically negligible; see Result for an important sign-direction
correction to this hypothesis's own framing)

**Statement:**

Extending M0 (H006) with a single additional term — the squared *negative
part* of standardized divergence, `neg_div_sq_z = min(divergence_z, 0)^2`
(itself standardized using its own train-set mean/std) — produces
better-calibrated (specifically: a smaller top-predicted-probability-decile
gap than M0's -0.0301) and lower out-of-sample log-loss/Brier predictions
of H006's identical label (`Y_t = 1{R_{GC,t+120s} > 0.5 bps}`) than M0
alone.

**Motivation:** EXP-013 (H006) found M0's calibration gap is not uniform —
it grows monotonically from -0.0010 (bottom decile of predicted
probability) to -0.0301 (top decile), meaning M0 understates the label
probability worst exactly where divergence/RSI are most extreme (both
coefficients are negative, so the top-probability decile corresponds to
the most negative divergence and lowest RSI). A purely linear-in-features
logistic model cannot represent an *accelerating* (convex) relationship
between displacement magnitude and outcome probability — only a
constant-rate one.

Critically, this specific nonlinearity is not proposed by mining M0's own
calibration curve for whatever shape fits best (that would be exactly the
"data snooping"/functional-form search CLAUDE.md Section 2.8 warns
against). It is motivated by a result that already existed *before*
H006/EXP-013 ran: EXP-007 found that raising the divergence-trigger
threshold from sigma=2.0 to sigma=4.0 more than doubled the pooled mean
forward-return effect (+0.179 → +0.449 bps @ h120s) — a convex, not
linear, relationship between negative-divergence magnitude and the
economic effect, discovered independently and well before M0 existed.
H007 asks whether that same already-established convexity, expressed as a
model term, accounts for M0's calibration gap.

**Why `min(divergence_z, 0)^2`, not plain `divergence_z^2`:** H001's
entire hypothesis family is asymmetric and directional — only *negative*
divergence (GC too cheap relative to YM) is claimed to predict favorable
GC returns; no hypothesis in this project has ever tested or claimed
anything about extreme *positive* divergence. A plain squared term treats
+3σ and -3σ divergence identically, silently importing an untested
symmetric assumption. `min(divergence_z, 0)^2` is zero for any
non-negative divergence and grows only on the negative side — it
operationalizes exactly the convexity EXP-007 found (in the negative
displacement this project's whole mean-reversion story is about), without
inventing a new, unmotivated claim about positive displacement.

**Test plan:**

1. **Reuse H006/EXP-013 exactly** — identical evaluation sample (every GC
   bar with non-null divergence/RSI(14)/label), identical label
   (120s/0.5bps), identical chronological train/test split
   (2024-06-01–2025-06-01 / 2025-06-02–2025-08-31), identical
   `divergence_z`/`rsi_z` standardization (same train-set mean/std as
   EXP-013 — do not recompute). This is a strict extension of M0, not a
   fresh model — every existing M0 number must remain reproducible
   unchanged as a baseline for comparison.
2. **New feature.** `neg_div_sq_raw = min(divergence, 0)^2` (computed from
   *raw*, not yet standardized, `divergence`), then standardized using
   *its own* train-set mean/std (computed and reported explicitly, same
   as `divergence_z`/`rsi_z` were) — not derived by squaring the
   already-standardized `divergence_z`, to keep each feature's
   standardization independently well-defined.
3. **Fit M0.1** = `Logit(divergence_z, rsi_z, neg_div_sq_z)` on the same
   training set as M0. Report coefficients/std errors/p-values/signs.
4. **Nested LR test, M0.1 vs. M0** (not vs. the intercept-only null this
   time) via `validation.calibration.likelihood_ratio_test(llf_full=M0.1's
   llf, llf_null=M0's llf, df_diff=1)` — a second real use of the function
   built for EXP-013, now testing whether the new term earns its place
   over M0 specifically, the actual question H007 asks.
5. **Out-of-sample**: `log_loss`/`brier_score` for M0.1 vs. M0 vs. the
   null (three-way), and `calibration_table` for M0.1 — report its
   top-decile gap side by side with M0's recorded -0.0301, and state
   plainly whether it shrank, and by how much.
6. **Economic sanity check**, same structure as EXP-013 (flag test-set
   rows where M0.1's predicted probability exceeds the *same* train base
   rate cutoff used before — the null model doesn't change, so the cutoff
   value doesn't either), `data.contracts.bps_return_to_dollars`.
7. **Secondary, explicitly exploratory, not confirmatory**: also fit a
   fuller quadratic extension (`+ rsi_z^2 + divergence_z*rsi_z`) and report
   its LR test vs. M0.1 and its own calibration/scoring numbers, for
   completeness. Unlike `neg_div_sq_z`, these two terms are **not**
   motivated by a pre-existing independent finding the way `neg_div_sq_z`
   is — RSI's own relationship has never been tested for asymmetry or
   convexity, and EXP-001 already found RSI mostly redundant with
   divergence, which argues against an interaction term adding much. If
   this exploratory model looks promising, that motivates a new,
   separately-stated hypothesis (H008) with its own a priori
   justification — it must not be retroactively treated as if it had been
   H007's primary claim.

Falsification-discipline note (ADR-0005): `neg_div_sq_z`'s specific
functional form was fixed before fitting M0.1, from a finding (EXP-007)
that predates and is independent of M0's calibration table — not chosen by
searching over transforms until one improved the test-set calibration
metric. If M0.1 doesn't improve on M0, the correct move is to report that
plainly (a null/negative result is a research result, CLAUDE.md Section
2.7), not to keep trying transforms against the same test set until one
works.

**Result:** EXP-014 (2026-08-21), a priori config
(`configs/experiments/gc_m0_1_logit_v001.yaml`, EXP-013's sample/label/
split/standardization reproduced exactly and asserted to match, run once).
`neg_div_sq_z`: ~50.6%/50.5% exactly zero (train/test), as expected for a
feature that only activates on negative divergence.

**M0.1 beats M0 on a proper nested test.** LR test vs. M0: lr_stat=94.52,
p=2.4e-22. Out-of-sample: log loss 0.686942 (M0: 0.686970, null: 0.687579),
Brier 0.246905 (M0: 0.246919, null: 0.247220) — real improvements, but
roughly 10x smaller than M0's own improvement over the null. Calibration
top-decile gap: -0.029175 vs. M0's -0.030104 — shrank ~3% relative, not a
resolution of the underlying growing-underconfidence shape (bins 6-8 still
widen from -0.0086 to -0.0146). Economic check: flagged-set mean return
$4.74/contract vs. M0's $4.59 vs. unconditional $1.58 — a few cents'
difference, within sanity-check noise.

**`neg_div_sq_z`'s coefficient is +0.037141 (p=2.0e-20) — positive, and
this Statement's own framing (via the experiment's task briefing) had
predicted the opposite sign.** Because `neg_div_sq_z` is non-negative by
construction and grows with more extreme negative divergence, a *positive*
coefficient is what actually produces the convexity-amplifying
relationship this Motivation describes — verified directly by comparing
M0.1's predicted probability against M0's linear-only prediction at
matched feature values: essentially identical near `divergence_z=0`
(delta -0.0008), but increasingly exceeding it as divergence grows more
negative (+0.0025 at -2, +0.0091 at -3, +0.0190 at -4) — exactly the
accelerating departure H007 predicts. This was caught and corrected during
the experiment itself (a raw "negative predicted, positive found" reading
would have wrongly concluded the result contradicts H007) rather than
propagated into this doc uncorrected — a genuine reminder that a
coefficient's sign only means what it's checked to mean, not what a
convenient prior description assumed. Separately notable: `divergence_z`'s
own linear coefficient collapses from M0's -0.0068 to -0.0004 (p=0.74, no
longer significant) once the convex term is included — most of
divergence's predictive content in this label appears to be convex, not
linear, once the model is given the chance to express it that way.

**Assessment:** supported, in the same narrow sense as every result in
this hypothesis family — a single, pre-specified, independently-motivated
term earns its statistical place over M0, but the improvement's magnitude
stays firmly in "economically negligible" territory. This is nonetheless
methodologically valuable: it demonstrates the disciplined alternative to
calibration-curve mining actually works (a real, if small, gain), and it
identifies that divergence's true relationship to this label is
predominantly convex rather than linear — useful structural knowledge for
any future M-series member, independent of whether M0.1 itself is ever
used operationally.

A secondary, explicitly non-confirmatory model (`+ rsi_z² +
divergence_z×rsi_z`) posted better numbers still (log loss 0.686910,
top-decile gap -0.026195) but `neg_div_sq_z` loses significance inside it
(p=0.22, suggesting overlapping rather than additive information) — per
this hypothesis's own Test plan, this does not count as part of H007's
result and would need its own separately-stated hypothesis (H008) to be
treated as confirmatory.

Full results and tables: `notebooks/16_m0_1_convexity_term.ipynb`.

**Related:** H001, H006 (`docs/hypotheses.md`), EXP-007, EXP-013, EXP-014
(`docs/experiments.md`), ADR-0005, CLAUDE.md Section 10.

---

## H008

**Status:** rejected — fails its own pre-specified confirmation criterion
on the reversed fold (2 of 4 required criteria pass); see Result

**Statement:**

Extending M0.1 (H007) with two additional terms — `rsi_z^2` and
`divergence_z * rsi_z` (both derived from already-standardized features;
call the resulting five-feature model **M0.2**) — produces further
improved out-of-sample log-loss/Brier/calibration over M0.1, and this
improvement holds under **both directions of a two-fold chronological
split** within the development period, not merely on the single train/test
split already reported (exploratorily, non-confirmatorily) in EXP-014.

**Motivation:** EXP-014 (H007's Test plan item 7) already fit and reported
this exact model, explicitly labeled non-confirmatory: LR test vs. M0.1
lr_stat=211.55, p=1.16e-46; out-of-sample log loss 0.686910 (vs. M0.1's
0.686942); top-decile calibration gap -0.026195 (vs. M0.1's -0.029175);
and, notably, `neg_div_sq_z` lost significance inside it (p=0.22),
suggesting overlap rather than additive information between the
negative-divergence convexity term and the new RSI²/interaction terms.

Those numbers cannot, by themselves, become H008's confirmatory evidence:
they were already observed on the exact train/test split this project has
reused since EXP-013, so re-running the identical model on the identical
split and reporting the identical result would not be a new test — it
would be relabeling an already-known outcome as if it were a blind one,
exactly the kind of implicit data snooping CLAUDE.md Section 2.8 warns
against, just one level removed from a literal threshold search.

H008 fixes this without building new infrastructure (no walk-forward CV
module yet, per CLAUDE.md Section 2.9): it evaluates the identical
five-feature model on a **second, reversed fold** — train on what was
previously the test period, test on what was previously the train period
— refitting standardization and coefficients entirely fresh on that fold's
own training data (no reuse of EXP-013/014's stats). Fold A's own numbers
(which will simply reproduce EXP-014's already-known result, used only as
a pipeline sanity check) do not count as evidence for or against H008;
**Fold B is the actual test.**

**Test plan:**

1. **Fold A** (`train_start/end` = EXP-013's original train dates,
   `test_start/end` = EXP-013's original test dates): reproduce H006/H007's
   pipeline and standardization exactly, refit M0.2 (`divergence_z + rsi_z
   + neg_div_sq_z + rsi_z^2 + divergence_z*rsi_z`), and assert its
   coefficients/LR-test/OOS numbers match EXP-014's recorded secondary-model
   values. This step exists only to confirm the pipeline is correctly
   reproduced — its result is **not** used as evidence for H008's Statement.
2. **Fold B** (roles reversed: train on 2025-06-02–2025-08-31, test on
   2024-06-01–2025-06-01): recompute every standardization statistic
   (`divergence_z`, `rsi_z`, `neg_div_sq_z`, each from their own raw
   definitions) using **Fold B's own training data only** — not Fold A's
   stats. Refit M0.1 on Fold B's training data (Fold B's own nested null,
   for its own LR test — do not reuse Fold A's M0.1 fit). Refit M0.2 on
   Fold B's training data. Report Fold B's own LR test (M0.2 vs. Fold-B's
   own M0.1), out-of-sample log loss/Brier/calibration table (test set:
   the ~7.4M-row former training period — a large, precise out-of-sample
   estimate), and whether `neg_div_sq_z` again loses significance inside
   M0.2 the way it did in EXP-014's Fold-A run.
3. **Pre-specified confirmation criterion** (state before running Fold B,
   per ADR-0005): H008 is supported only if Fold B's result shows the same
   *qualitative* pattern as Fold A/EXP-014 — M0.2 statistically beats its
   own fold-matched M0.1 (LR test), and out-of-sample log loss, Brier, and
   the top-decile calibration gap all improve over that fold's M0.1. If
   Fold B fails any of these (not significant, or a metric moves the wrong
   way), H008 is **not** supported, regardless of Fold A's already-known
   favorable numbers — Fold A does not get to break a tie.
4. **Economic sanity check**, both folds, each using its own test period's
   mean close price (`data.contracts.bps_return_to_dollars`), same
   train-base-rate-style cutoff convention as EXP-013/014 (each fold's own
   training-set base rate).
5. Report both folds' full coefficient tables side by side — is
   `neg_div_sq_z`'s significance loss (found once in EXP-014) a robust
   pattern across both folds, or specific to one?

Falsification-discipline note (ADR-0005): the model's feature set (`rsi_z^2`,
`divergence_z*rsi_z`) was fixed before this experiment — inherited unchanged
from EXP-014's Test plan item 7, not re-derived or expanded now that it is
being treated as confirmatory. The two-fold structure and its confirmation
criterion are both decided before Fold B is fit. If Fold B doesn't
replicate, that is H008's real result, reported plainly — not a reason to
try a third fold or a different feature combination against the same data.

**Result:** EXP-015 (2026-08-21), a priori config
(`configs/experiments/gc_m0_2_logit_v001.yaml`). **Fold A** (EXP-013/014's
original split, reproduced only as a pipeline sanity check, per Test plan
item 1 — not evidence): every value matched EXP-014's recorded
secondary-model numbers exactly, confirming the pipeline itself is
correctly reproduced.

**Fold B — the actual test — fails H008's own pre-specified criterion.**
Of the four criteria stated in advance (Test plan item 3): the LR test
stays significant (lr_stat=147.49, p=9.4e-33, **pass**); the log-loss
improvement passes but only marginally (0.685478 vs. 0.685480, a delta two
orders of magnitude smaller than Fold A's, **pass**); Brier moves the
**wrong direction** (M0.2 0.246175 vs. M0.1's 0.246171 — M0.2 is worse,
**fail**); and the top-decile calibration gap gets **worse in magnitude**
(0.025042 vs. M0.1's 0.021135) **and flips sign entirely** — Fold A's M0.2
was underconfident throughout (worst gap -0.026), Fold B's is overconfident
from bin 1 upward (worst gap +0.025) — **fail**. 2 of 4 required criteria
pass. **H008 is not supported**, per its own stated all-four-must-pass
rule — Fold A's already-known favorable numbers do not get to break the
tie.

One thing did replicate in both folds: `neg_div_sq_z` loses significance
inside M0.2 either way (Fold A p=0.22, Fold B p=0.10), while
`divergence_z*rsi_z` stays significant in both (~2.4x larger in Fold B).
The overlap between H007's convex term and these new RSI-quadratic/
interaction terms looks like a stable property — even though the model's
overall out-of-sample benefit does not survive refitting on a reversed
fold.

**Assessment:** this is precisely the failure mode the two-fold design was
built to catch, and it demonstrates why H008's Motivation was right to
treat EXP-014's exploratory numbers as insufficient evidence on their own.
Refit from scratch on reversed data, the same five-feature model not only
loses much of its edge but reverses the *sign* of its own calibration
miscalibration — a materially stronger form of falsification than "the
effect got smaller on a second look," since it shows the effect's
qualitative shape isn't stable across which half of the data trains the
model. Standing conclusion for future M-series work: a single a priori
train/test split is not sufficient to call an added term confirmatory when
the effect size is this small relative to sampling noise — a two-fold (or
better, walk-forward) check should be the standard going forward, not
reserved only for cases that already look suspicious.

Full results and tables: `notebooks/17_m0_2_two_fold.ipynb`.

**Related:** H006, H007 (`docs/hypotheses.md`), EXP-013, EXP-014, EXP-015
(`docs/experiments.md`), ADR-0005, CLAUDE.md Sections 2.8, 5, and 10.

---

## H009

**Status:** supported (decent-fit bar cleared on both pre-specified
criteria; real but economically tiny autoregressive structure — see
Result, and H010 for the contingent classification-rule follow-on)

**Statement:**

A direct-forecast ARX (autoregressive + exogenous) model — GC's own
short-lookback session-scoped trailing returns as autoregressive terms,
plus `divergence_z`/`rsi_z` as exogenous regressors — produces
out-of-sample forecasts of GC's forward return at each of {10, 30, 60,
120, 180, 300}s that beat both a zero-return baseline and a
training-mean-return baseline on RMSE, at a majority of horizons, with at
least one autoregressive lag term statistically significant in its own
right.

**Motivation:** the project is moving from the M0-family classification
framing (H006-H008: P(return clears a cost bar)) to a genuinely
autoregressive forecasting framing, per an explicit decision this
conversation (2026-08-21) to pursue an AR/ARIMAX-family model
(`statsmodels`, already a project dependency — not Prophet, ruled out for
this use case: Prophet is a trend/seasonality decomposition model, not an
autoregressive one, its `add_regressor` mechanism requires future
regressor values that don't exist for a genuine live multi-step forecast,
and it isn't built for 1-second/9M-row data).

**Why OLS with explicit session-safe lag features, not
`statsmodels.tsa.ar_model.AutoReg` directly:** `AutoReg`'s built-in lag
construction has no notion of a session boundary — it would treat the
final bar of one session and the first bar of the next as consecutive
observations one lag apart, exactly the kind of leakage ADR-0007 exists to
prevent (the account this research targets is forced flat at every session
close; a lag relationship spanning that close doesn't correspond to
anything achievable). This model is built instead as an ARX model
estimated via OLS, using `features.returns.trailing_return(...,
session_ids=gc_sessions)` — already session-safe, nulling any lookback
that would cross a boundary — as the autoregressive lag terms. Same
statistical substance as AR + exogenous regressors; a different, more
correct implementation route for this project's data.

**Why direct multi-horizon forecasting (six models, one per horizon), not
an iterative rollout:** an iterative AR rollout (predict t+1, feed it back
to predict t+2, ...) that also includes exogenous regressors runs into the
exact same circularity Prophet had — `divergence_t+1`, `divergence_t+2`,
etc. aren't known at forecast time. A direct forecast of `forward_return(h)`
from information available at time `t` only (this project's existing
`features.returns.forward_return` machinery, reused unchanged) sidesteps
this entirely and matches how every prior hypothesis in this project
already measures forward-looking outcomes. Six horizons (this project's
existing, already-used set) are used instead of a literal per-second path
to {1,...,300} to avoid an unnecessary multiple-comparison problem in the
eventual classification rule (see H010, contingent below) — taking a
`max` over many highly-correlated, individually-noisy point forecasts is
more likely to exceed a fixed bar by chance than any single honest
estimate would be (a "winner's curse" effect); using six established
horizons instead of ~300 near-redundant ones is a partial, principled
mitigation, not a full fix — proper out-of-sample evaluation is what
actually exposes this bias if it's present, not the model construction
alone.

**Test plan:**

1. **Autoregressive terms**: session-scoped `trailing_return` at
   lookbacks {10, 30, 60}s (this project's own established horizon
   values, not newly chosen), standardized using train-set mean/std
   (same convention as every M-series member).
2. **Exogenous terms**: `divergence_z`, `rsi_z` — same definitions as
   H006, but standardization stats recomputed on this experiment's own
   training split (self-contained, not reusing EXP-013's stored values).
3. **Sample and split**: every GC bar with non-null autoregressive terms,
   exogenous terms, and the relevant horizon's forward return; same
   chronological train/test boundary as every M-series experiment
   (2024-06-01–2025-06-01 / 2025-06-02–2025-08-31), for comparability.
4. **Model, per horizon** `h`: `sm.OLS(forward_return(h), sm.add_constant([
   trailing_return_10_z, trailing_return_30_z, trailing_return_60_z,
   divergence_z, rsi_z]))`, fit on the training split. Report coefficients,
   std errors, p-values, signs, and in-sample R² for all six horizons.
5. **Out-of-sample evaluation, per horizon**: RMSE and MAE of the fitted
   model's forecast on the test split, compared against (a) a
   zero-return baseline (predict 0 for every row — the natural baseline
   for a near-random-walk return series) and (b) a training-mean-return
   baseline (predict the training set's own mean forward return at that
   horizon for every row). Report residual diagnostics (Ljung-Box test on
   out-of-sample residuals) as informative context, not a pass/fail gate.
6. **Pre-specified "decent fit" bar** (decided now, before running): the
   ARX model's out-of-sample RMSE must beat *both* baselines at a majority
   (>= 4 of 6) of the horizons, **and** at least one autoregressive lag
   coefficient must be statistically significant (p < 0.05) at a majority
   of horizons — evidence the model is using genuine short-horizon return
   structure, not merely restating H006's divergence/RSI relationship
   under a new name. **H010 (the classification-rule layer) will only be
   drafted and run if this bar is cleared** — this is a gate, not a
   formality; a model that fails it is a reportable negative result on its
   own (CLAUDE.md Section 2.7), not something to loosen the bar for after
   the fact.

Falsification-discipline note (ADR-0005): the lag lookbacks (10/30/60s),
horizon set, train/test split, and the decent-fit bar itself are all fixed
before fitting. If the bar isn't cleared, the correct move is to report
that plainly and either stop here or propose a new, differently-motivated
hypothesis — not to relax the bar or add regressors until it passes.

**Result:** EXP-016 (2026-08-21), a priori config
(`configs/experiments/gc_arx_v001.yaml`, run once). Six direct-horizon
`sm.OLS` fits (session-safe `trailing_return` at 10/30/60s as AR terms,
`divergence_z`/`rsi_z` as exogenous terms, own train-split
standardization). Per-horizon `n`: 9,320,192 (h=10) down to 9,302,416
(h=300).

**Decent-fit bar cleared on both criteria.** Criterion 1 (RMSE beats both
baselines, need ≥4/6): **5/6 pass** — only h=300 fails, and only by 5e-9
RMSE, essentially a tie. Criterion 2 (≥1 significant AR-lag coefficient,
need ≥4/6): **6/6 pass** — `trailing_return_10_z` and
`trailing_return_60_z` are both significant at p<1e-30 across every
horizon. **Overall: PASS.**

The autoregressive structure is real and not a restatement of H006:
`trailing_return_60_z`'s coefficient grows monotonically in magnitude with
the horizon (-3.28e-06 at h=10 to -6.88e-06 at h=300) and is the
single largest-magnitude coefficient from h=60 onward, while
`divergence_z`/`rsi_z` are smaller and flip sign across horizons (unlike
the AR-lag terms' stable, monotonic behavior). But the absolute
out-of-sample RMSE/MAE improvements are tiny (~0.06% relative at h=10) —
this is real, detectable structure, not accurate point forecasts.
Ljung-Box on the out-of-sample residuals rejects overwhelmingly at every
horizon (p≈0) — expected given heavily overlapping `forward_return`
windows across adjacent rows, reported as context per the Test plan, not
a gate.

**Assessment:** H009 is supported by its own pre-specified bar, in the
same "statistically real, economically negligible" sense as every prior
result in this hypothesis family. The clearest new finding is structural,
not statistical: the autoregressive lag terms — not divergence/RSI — carry
this model's real information content, a materially different picture
from H006-H008's models. Per H009's own gating (Test plan item 6), this
result authorizes drafting the classification-rule follow-on (see H010) —
but the marginal absolute magnitude here, and the "winner's curse" concern
already noted in this hypothesis's Motivation (a `max` over several
correlated forecasts is biased toward triggering even with no true edge),
means H010's own out-of-sample economic evaluation, not this fit-quality
result, is what will actually determine whether anything tradable exists.

Full results and tables: `notebooks/18_arx_baseline.ipynb`.

**Related:** H006, H010 (`docs/hypotheses.md`), EXP-016
(`docs/experiments.md`), ADR-0005, ADR-0007, CLAUDE.md Sections 2.8, 5,
and 10.

---

## H010

**Status:** rejected

**Statement:**

A classification rule built on H009/EXP-016's six already-fitted ARX
models — trade when `max(predicted_h10, predicted_h30, predicted_h60,
predicted_h120, predicted_h180, predicted_h300) > 0.5 bps`, exiting at the
horizon that produced the maximum predicted value (`h* = argmax`) — has a
positive out-of-sample mean realized return at `h*` on flagged trades that
(a) clears the 0.5 bps cost bar itself, and (b) is not merely an artifact
of taking a max over six correlated forecasts (i.e. is comparable to or
better than a single-horizon control rule's own realized edge, not
meaningfully worse).

**Motivation:** this is the contingent follow-on H009 explicitly gated —
EXP-016 cleared its pre-specified decent-fit bar, authorizing this
experiment. But clearing a fit-quality bar says nothing about whether the
derived trading rule itself is real: H009's own Motivation already flagged
that `max` over several correlated, individually-noisy point forecasts is
mechanically biased toward exceeding a fixed threshold more often than any
single honest forecast would, purely from taking a maximum over multiple
draws (a "winner's curse" effect) — independent of whether any horizon's
*true* expected return actually clears costs. Condition (b) exists
specifically to detect this: if the six-horizon max rule's realized edge
is no better than a single pre-chosen horizon's own rule, that is direct
evidence the max-selection is capitalizing on noise, not finding real
incremental opportunities across horizons.

**Test plan:**

1. **Reuse EXP-016's six fitted models exactly** — no refitting. Same
   train split, same standardization, same coefficients.
2. **Common evaluation sample**: the intersection of all six horizons'
   evaluation samples (rows where the AR-lag terms, exogenous terms, and
   *all six* forward returns are simultaneously non-null) — needed because
   the classification rule requires all six predictions defined for the
   same row. Restricted to the test split only (2025-06-02–2025-08-31);
   this is an out-of-sample evaluation, not an in-sample one.
3. **Rule R_multi**: for each row, compute all six predicted forward
   returns from the already-fitted models on the (already-computed,
   train-standardized) features. `max_predicted = max` of the six. Flag
   the row if `max_predicted > 0.5 bps` (fractional 0.00005 — same a
   priori cost bar as H006, reused for consistency, not re-derived).
   Record `h* = argmax` per flagged row.
4. **Control rule R_single**: identical mechanism restricted to a single,
   pre-chosen horizon — `h=120` (this project's original H001 stated
   horizon, not chosen post hoc). Flag if `predicted_h120 > 0.5 bps`.
5. **Out-of-sample economic evaluation, both rules**: for R_multi, the
   realized outcome per flagged row is that row's *actual* forward return
   at its own selected `h*` (not a fixed horizon) — this is the
   operationally meaningful reading of "trade with the horizon that looked
   best as your target." Report `n_flagged`, `%` of the common sample
   flagged, mean/median realized return (bps and dollars via
   `data.contracts.bps_return_to_dollars`, GC.v.0), and win probability,
   for both rules — plus, for context only, R_multi's realized return at
   all six horizons (not just `h*`) for its flagged rows, and the
   distribution of which horizon was selected as `h*` (a rule that always
   selects the same horizon isn't really using the multi-horizon
   structure).
6. **Apply the pre-specified support criteria** (Statement, conditions a
   and b) exactly: (a) R_multi's mean realized return at `h*` is positive
   and exceeds 0.5 bps; (b) R_multi's mean realized return is >= R_single's
   own mean realized return (a simple, defensible operationalization of
   "not meaningfully worse"). Both must hold for H010 to be supported.

Falsification-discipline note (ADR-0005): the cost bar (0.5 bps), the
control horizon (h=120), and the support criteria are all fixed before
running this experiment. If R_multi fails either criterion, that is H010's
real result — not a reason to try a different control horizon or a
different cost bar until one makes the comparison look better.

**Result:** EXP-017. R_multi flagged 2,307 of 1,907,174 common-sample rows
(0.1210%); R_single flagged 1,664 (0.0872%) — the mechanical winner's-curse
signature is present (R_multi fires 1.386x more often). But:

- **Criterion (a) FAILS decisively.** R_multi's mean realized return at
  `h*` is **-0.0595 bps** — negative, nowhere near the 0.5 bps cost bar
  (mean -$2.01/contract).
- **Criterion (b) passes.** R_multi's mean (-0.0595 bps) is *less negative*
  than R_single's (-1.4636 bps, -$49.50/contract) — i.e. R_multi's loss is
  smaller, not larger. This is the opposite of the clean winner's-curse
  degradation prediction: the mechanical signature (fires more often) is
  confirmed, but the realized-quality half is not — a mixed result, not a
  confirmation either way of the winner's-curse story specifically.

One failed required criterion is decisive regardless of the other passing.
The `h*` distribution is heavily concentrated (93.24% h=300, 6.29% h=120,
0.48% h=180, 0% at h=10/30/60), traceable to the fitted intercept term
growing ~2 orders of magnitude across horizons (7.6e-08 at h=10 to
3.23e-06 at h=300) — this is closer to "a single-horizon (h=300) rule with
extra steps" than a rule genuinely exploiting distinct row-varying
opportunities across horizons. Both rules lose money on a per-trade basis
against a plausible >=$10/contract round-trip cost floor, and both flag a
tiny fraction (<0.15%) of the common sample — neither is operationally
interesting independent of the pass/fail verdict. Coefficients were
spot-checked against EXP-016's recorded values before use (12/12 matched
to floating-point precision, no refitting performed). Full detail:
`memory/episodic/EXP-017.yaml`, `notebooks/19_arx_classification_rule.ipynb`.

This closes out the ARX/classification-rule line started in H009 with a
clear negative result: real, statistically detectable autoregressive
structure exists in this data (H009), but it does not translate into a
tradable rule at this cost bar, sample, or model specification (H010).
Given the flagged samples here are two to three orders of magnitude
smaller than every prior M-series/ARX evaluation sample, and 93% of
R_multi's flags concentrate on one horizon, this specific verdict is more
exposed to a reversed-fold check (per H008's own two-fold standard) than
prior dense-sample results were — any future revisit of this rule family
should run a second fold before treating this as more than a first-pass
read.

**Related:** H006, H008, H009 (`docs/hypotheses.md`), EXP-013, EXP-016,
EXP-017 (`docs/experiments.md`), ADR-0005, CLAUDE.md Sections 1.3, 2.8,
and 10.

## H011

**Status:** rejected — fails its own pre-specified confirmation criterion
on the reversed fold (3 of 4 required criteria pass; the top-decile
calibration gap does not improve). See Result below.

**Statement:**

A cross-asset residual model — regressing GC's contemporaneous return on
YM's, a Treasury-futures return, and a USD-proxy-futures return, then
treating the residual `ε_GC,t = r_GC,t - r̂_GC,t` as the displacement
signal in place of the current GC/YM-only `divergence` — has higher
out-of-sample incremental predictive information for GC's forward return
than `divergence` alone, evaluated the same way H006-H008 evaluated M0's
feature additions (nested likelihood-ratio test, out-of-sample log loss,
Brier score, calibration), against the same 0.5 bps cost-bar label used
throughout the M-series.

**Motivation:** every hypothesis tested so far (H001-H010) has derived its
signal from GC and YM prices alone — divergence, RSI, convexity/interaction
terms, and session-safe AR lags are all transformations of the same
two-instrument price series. CLAUDE.md Section 2.3 explicitly warns against
this: "prefer additional signals that represent different mechanisms... not
indicator count." Section 1.2 names the cross-asset residual model as a
candidate more-general formulation of the entry signal, specifically citing
rates and USD co-movement as information GC/YM divergence alone cannot see.
Nothing in this project has yet tested a genuinely different mechanism
(macro/cross-asset co-movement, as opposed to bilateral GC/YM technical
displacement) — H011 is the first hypothesis to do so. This is also
comparatively cheap to test: unlike a microstructure (`mbp-1`) data
purchase, it only requires two additional `ohlcv-1s` symbol histories over
a window already acquired for GC/YM, well within the ~$38.60 of historical-
data credit remaining after Acquisition 001 (`docs/data.md`).

**Test plan:**

1. **Cost review before any purchase** (CLAUDE.md Section 16 Step 5 — "do
   not download expensive data merely to discover its price"): query
   `metadata.get_cost` for candidate rates and USD-proxy instruments before
   acquiring anything. Candidates, both on `GLBX.MDP3` (same dataset as
   GC/YM, avoiding a second-dataset timestamp/session-convention
   reconciliation problem): `ZN.v.0` (10-Year T-Note futures) as the rates
   proxy, `6E.v.0` (Euro FX futures, an inverse USD proxy) as the dollar
   proxy in place of ICE's DX (which would require a second, separately-
   priced dataset). Same `ohlcv-1s` schema, same continuous-contract
   symbology (ADR-0003), same date range as Acquisition 001
   (2024-06-01–2026-02-01), so the new series aligns on identical session/
   timestamp conventions with no new normalization work.
2. **Acquire only if the combined cost fits comfortably within the
   remaining credit** — do not partially fund this by exceeding budget
   intended for a future `mbp-1` purchase without a deliberate, documented
   re-prioritization decision.
3. **Feature construction**: contemporaneous 1-second returns for GC, YM,
   ZN, 6E (reusing `features/returns.py`); regress GC's return on the other
   three (OLS, rolling or fixed-window — window choice to be pre-specified,
   not tuned post hoc) to obtain `ε_GC,t`; standardize the same way
   `divergence()` is standardized today for comparability.
4. **M-series-style evaluation**: fit a logistic model with `ε_GC,t` in
   place of (or alongside) `divergence_z`, using the identical 0.5 bps/120s
   label (`backtest.labels.exceeds_cost_label`) and chronological
   development-period train/test split used throughout H006-H009. Compare
   against an M0 baseline via nested LR test, out-of-sample log loss,
   Brier score, and calibration table — the same falsification-first
   standard, not classification accuracy alone (CLAUDE.md Section 10).
5. **Two-fold confirmation required before treating any positive result as
   more than exploratory** (H008's standard) — a single a priori split is
   not sufficient at the effect sizes this project has consistently found.
6. **Economic sanity check**: dollar-per-contract conversion
   (`data.contracts.bps_return_to_dollars`) against the usual round-trip
   cost floor, same as every prior hypothesis in this project.

Falsification-discipline note (ADR-0005): the instrument choices (ZN, 6E),
regression window, and label parameters must be fixed before seeing any
result. If the residual shows no incremental information beyond
`divergence`, or fails the two-fold check, that is H011's real result —
not a reason to substitute a different rates/USD proxy until one improves
the numbers.

**Result:** not yet run — Test plan Steps 1-2 (cost review, acquire) and
the data-quality prerequisite (validation) are complete; Step 3 (feature
construction) not yet started. EXP-018 priced full-history ZN+6E at
$45.91 (exceeds the $38.60 remaining credit at the time) and the
development-period-only rescope at $35.85 (fits). Acquired 2026-08-22
(`docs/data.md` Acquisition 002) — actual cost matched the estimate
exactly ($35.85). $2.76 of the original $125 credit remains.
ZN.v.0/6E.v.0 `ohlcv-1s`, 2024-06-01–2025-08-31, passed the same
gap/timestamp/session-overlap validation Acquisition 001 got
(`notebooks/22_cross_asset_data_exploration.ipynb`, EXP-020) — no
data-quality blocker for Step 3, but two findings must inform how Step 3
is built rather than being assumed away: ZN and 6E are markedly sparser
than GC/YM at the 1-second level (`pct_1s` ~35% vs. ~54–55%), and ZN
specifically is the thinnest-trading of the four symbols, driving most
of a four-way session-overlap shortfall (ZN-involving pairs at
91.8–92.4% Jaccard overlap vs. 95.9–96.8% for GC/YM/6E pairs — larger
than GC/YM's own ~1–3% overnight asymmetry, not the same order of
magnitude). The ADR-0007 session-boundary threshold (`min_gap_seconds = 900`) that
Step 3 needed for `data.sessions.session_id()` was independently
re-checked against ZN/6E's own gap distribution (not just carried over
from GC/YM) and confirmed to still hold — see `docs/data.md` Acquisition
002 (Validation).

**Test plan Step 3 (feature construction) is complete** (EXP-021,
`notebooks/23_h011_cross_asset_residual.ipynb`). `epsilon_GC,t` is
implemented in `src/trading_research/features/cross_asset.py`
(`cross_asset_residual()`), unit-tested, and run on the real
development-period data: 357 GC sessions, 9,425,052 rows, 10.6s runtime.
6.8% null rate (vs. `divergence()`'s 1.1%, expected given the 20-session
warm-up and three simultaneously-required reference legs — the ZN
join-distance caveat above turned out not to inflate this much beyond
that baseline expectation). Mean/std (−0.00015/1.014) close to
`divergence()`'s own (−0.0008/1.073). A 0.20 correlation with
`divergence()` on jointly-defined rows suggests genuinely incremental,
not redundant, information — a first-look diagnostic only, not
incremental-information evidence (that's Step 4). A small, non-clustering
fat tail (370/8.78M rows with `|z| > 10`) is present and should be
winsorized or otherwise handled before Step 4's unregularized logistic
fit, but does not block Step 3 or indicate a construction bug.

**Test plan Step 4 (M-series-style evaluation) is complete and positive,
but not yet confirmatory** (EXP-022,
`notebooks/24_h011_m_series_evaluation.ipynb`). On this experiment's own
evaluation sample (8,770,364 rows — 94.18% of EXP-013's original M0-only
sample, the expected cost of also requiring `cross_asset_residual`
non-null), `divergence_z + rsi_z + cross_asset_residual_z` beats a
freshly-refit M0 (`divergence_z + rsi_z`) on a nested likelihood-ratio
test decisively: `lr_stat=675.99`, `df_diff=1`, `p=4.98e-149`.
`cross_asset_residual_z`'s coefficient is −0.021282 (p=8.19e-149) — the
same mean-reversion-consistent sign as `divergence_z`'s own established
coefficient, not a contradiction of this project's framing. Out-of-sample
log loss and Brier both improve over M0 (log loss +0.000091, Brier
+0.000045 — roughly 15% of M0's own gain over the intercept-only null,
versus H007's M0.1 gaining only ~4.6% of M0's own gain), and the
top-decile calibration gap shrinks by 13.15% relative to M0 on the same
test set (versus H007's ~3.1%) — by every metric in this step,
`epsilon_GC,t` contributes more incremental information than H007's
convexity term did, though all improvements remain small in absolute
terms (pseudo-R² moves from 0.0004269 to 0.0004987). A secondary,
explicitly exploratory check (`cross_asset_residual_z` replacing
`divergence_z` rather than joining it) performs almost identically to the
primary "alongside" model — unsurprising, since `cross_asset_residual_z`
is itself partly built from YM's return, the same ingredient
`divergence_z` uses.

**Test plan Step 5 (two-fold confirmation) is complete: NOT CONFIRMED**
(EXP-023, `notebooks/25_h011_two_fold_confirmation.ipynb`). Per H008's
strict pre-specified rule (adopted unchanged, all four criteria must
pass, stated before Fold B was fit), Fold B — trained fresh on the
former test period, tested on the former train period, every
standardization statistic and coefficient refit from scratch — clears
3 of 4: the nested LR test remains significant (`lr_stat=368.75`,
`p=3.51e-82`), out-of-sample log loss improves (+0.000046), and Brier
improves (+0.000023), all in the same direction as Step 4's result
though roughly half the magnitude. **The top-decile calibration gap does
not improve** (`|0.015439|` vs. Fold-B M0's `|0.014163|`) — a narrow
miss (~9% relative), and per H008's own rule this single failure is
decisive: all four criteria must pass, and three of four does not
override that.

`cross_asset_residual_z`'s coefficient sign and significance replicate
robustly across the reversal (−0.021282, p=8.19e-149 on Fold A vs.
−0.029876, p=4.33e-82 on Fold B) — the strongest part of the result.
Fold B's calibration also flips direction entirely relative to Fold A
(Fold A underconfident throughout, worst at the top decile; Fold B
mostly overconfident) — but this flip is present for the Fold-B M0
baseline too, not specific to `cross_asset_residual_z`, so it reads as a
property of how this label/split's calibration behaves across the two
chronological halves of the development period in general (the same
qualitative pattern H008's own Fold B found), not a defect introduced by
this feature.

**H011's Step-4 result should continue to be treated as exploratory, not
established.** Step 6 (economic sanity check) has not run and would only
add another exploratory data point on top of an already-non-confirmed
result, not settle anything — not run as part of this Step.

**Related:** H006-H010 (`docs/hypotheses.md`), ADR-0003, ADR-0005,
ADR-0006, CLAUDE.md Sections 1.2, 2.3, 4.5, and 10.

---

## H012

**Status:** rejected — fails its own pre-specified two-fold confirmation decisively (0 of 6 horizons pass on both folds); see Result

**Statement:**

A joint session-and-threshold-restricted variant of H002/EXP-008's already-flagged near-viable result — YM as target, `divergence_threshold_sigma=4.0`, restricted to the US trading session (EXP-004's UTC-hour bucket, unchanged), exit at h=300s — produces an out-of-sample mean dollar return per contract that clears this project's own established $10/contract minimal round-trip cost floor (the same floor EXP-024 applied to H003), confirmed under a two-fold chronological check (H008's standard).

**Motivation:** EXP-008 (H002's sigma=4.0 variant) found the pooled effect at h=300s clearly stronger than sigma=2.0's, and flagged one specific bucket as the reason: "the US-bucket-only h=300s figure (+0.99 bps) approaching a plausible round-trip cost is a reason for further targeted investigation, not yet evidence of a tradable edge" — the single closest-to-viable number this entire research program has produced. That flag has sat unaddressed since EXP-008 (2026-08-21); H009-H011 each pursued a different, more general modeling direction instead of following up on this specific, already-observed lead. Before spending further token budget on new feature engineering, it is more efficient to find out whether this one already-identified candidate — session AND threshold jointly restricted, which has never actually been tested together (EXP-004's session split used sigma=2.0 only; EXP-007/008's sigma=4.0 split was pooled across all three session buckets, not filtered to just US) — clears a real cost floor. This is the cheapest possible next experiment: no new data, no new features, a single a priori restriction of an already-computed event set.

**Test plan:**

1. Reuse EXP-008's exact YM-target, sigma=4.0 event pipeline (entry `divergence_threshold_sigma=4.0`, `rsi_period=14`/`threshold=50`, `cooldown_seconds=300`, session-scoped windows) unchanged — restrict to the US session bucket exactly as defined in EXP-004/EXP-008 (same UTC-hour boundaries, not redefined).
2. Report h=300s (already flagged) and, for completeness, all six horizons — not chosen post hoc to make h=300 look best in isolation.
3. Convert to dollars via `data.contracts.bps_return_to_dollars` (YM.v.0's $5/point multiplier), compare directly against the $10/contract minimal floor and the $25/contract pessimistic floor established by EXP-024.
4. Two-fold confirmation (H008's standard, restated for a plain economic-magnitude context): each fold's own mean return must (a) be positive, (b) exceed $10/contract, (c) win probability exceed 50%; the $25 pessimistic floor is reported but not required to pass. Refit/recompute everything from scratch on each fold — no reused statistics.
5. Report `n` at every stage — this filter (single session, single threshold, single instrument) will produce a much smaller sample than any prior experiment; treat proximity to the ~20-30 event fragility threshold as a first-class caveat, not an afterthought.

Falsification-discipline note (ADR-0005): the session boundary, threshold, target instrument, and horizon are all inherited unchanged from EXP-004/EXP-008 — nothing here is newly tuned to make this look good. If it fails to clear $10/contract, or the sample is too fragile to trust, that is a real, reportable result and closes this specific lead — the correct next move is not to try a different session or threshold until one works.

**Result:** EXP-025 (2026-08-22), development period only (2024-06-01 – 2025-08-31, ADR-0006), YM/GC `ohlcv-1s`, EXP-008's exact config (`ym_gc_rsi_v002.yaml`/`ym_gc_rsi_time_of_day_v001.yaml`, `divergence_threshold_sigma=4.0`, US session bucket only). Raw combined events reproduced EXP-008's recorded figure exactly (n=1,503), restricting to 730 in the US bucket.

**Cost-floor correction made before computing any result:** the Statement's original wording ("the same $10/contract floor EXP-024 applied to H003") conflated GC's tick value ($10.00) with YM's ($5.00, `data.contracts.get_contract_spec("YM.v.0")`). The notebook computes YM's own tick-based floors ($5.00 minimal, $15.00 pessimistic, mirroring EXP-024's methodology) as the primary bar, reporting the GC-derived $10/$25 figures alongside only for cross-experiment comparability.

Pooled (Stage 1, full development period): mean return climbs from +0.12 bps (h=10s, $2.58/contract) to +0.99 bps (h=300s, $20.91/contract), clearing YM's own $5 floor from h=30s onward and the $15/$10 floors at h=180s-300s — the strongest-looking single figure this project has produced (win probability 57.4% at h=300s).

**The two-fold split overturns this entirely.** Splitting the development period at its calendar midpoint (2025-01-15) into two roughly-equal chronological folds (Fold A: n=361 US-bucket events; Fold B: n=369), each pipeline recomputed from scratch: Fold A is negative at h=10s (-$0.76) and h=120s (-$1.27) and never clears the $5 floor at any horizon (best $4.66 at h=60s). Fold B clears the $5 floor at every horizon and the $15/$10 floors at every horizon but h=10s, reaching **$37.88/contract at h=300s** — the single largest dollar figure recorded anywhere in this project, nearly double the pooled figure. Applying the pre-specified support bar (both folds independently positive, > $5/contract, win>50%): **0 of 6 horizons pass on both folds.** `n` stays well above the fragility threshold in both folds (360-369, >3x the ~30-event threshold), so this is not a small-sample artifact — the pooled result was genuinely concentrated in roughly half the calendar period, not a stable phenomenon.

**Assessment:** H012 is rejected, in exactly the failure mode its own two-fold design exists to catch — the same qualitative lesson H008 and H011 each found for a fitted model's coefficient/calibration, reproduced here for a pooled event-study dollar figure. This closes EXP-008's "reason for further targeted investigation" flag with a real answer: no, not once tested against a second independent chronological sample. It does not explain *why* Fold B is so much stronger than Fold A — that would be a new, separately-motivated hypothesis (a genuine regime shift vs. an unrelated episode concentrated in Fold B), not a further extension of H012 per ADR-0005.

Full results and tables: `notebooks/27_h012_ym_session_threshold_check.ipynb`.

**Related:** H002, H002's EXP-008 variant (`docs/hypotheses.md`), EXP-004, EXP-007, EXP-008, EXP-024, EXP-025 (`docs/experiments.md`), ADR-0005.

---

## H013

**Status:** proposed

**Statement:**

Extending the current best-established dev-period classification model (M0.1: `divergence_z + rsi_z + neg_div_sq_z`, H007) with two features never yet jointly tested in the M-series logistic framework — session-safe autoregressive lag terms (`trailing_return_10_z`, `trailing_return_30_z`, `trailing_return_60_z`, the terms H009/EXP-016 found to be the dominant source of predictive information in a direct-forecast ARX model) and a trade-intensity/activity feature (`features/activity.py`, built for EXP-005's regime split but never used as a first-class predictor) — produces further out-of-sample log-loss/Brier/calibration improvement over M0.1 alone, confirmed under a two-fold chronological check (H008's standard, all four criteria).

**Motivation:** H009 established, in a completely separate direct-forecast OLS/ARX framework, that short-lookback autoregressive terms carry more predictive weight than divergence/RSI for GC's forward return — but that finding has never been carried into the M-series classification framework H006-H008/H011 actually used to test economic viability. This is a real gap: the project's single strongest-known predictive ingredient (AR lags) has only ever been evaluated in a point-forecast RMSE sense, never in the log-loss/Brier/calibration/dollar framework that determines whether anything here is tradable. Separately, CLAUDE.md Section 1.2 names activity/trade-intensity as its own orthogonal signal family (a distinct mechanism from displacement, momentum, and cross-asset co-movement, all three of which are already represented in the M-series or H011); EXP-005 built and validated `features/activity.py` as a regime-conditioning variable but never tested it as a direct predictor. Combining both features in one experiment, rather than two serial hypotheses, tests two open threads for roughly the token cost of one — in keeping with this conversation's pacing instruction.

**Test plan:**

1. Reuse M0.1's exact sample, label (120s/0.5bps), and chronological train/test split unchanged (2024-06-01–2025-06-01 / 2025-06-02–2025-08-31) — comparability with every M-series result to date depends on this.
2. New features, each standardized on its own train-set mean/std (not reused from any prior experiment): `trailing_return_10_z`/`_30_z`/`_60_z` (session-safe, same lookbacks H009 used) and one trade-intensity feature from `features/activity.py` (whichever single measure EXP-005 already validated as its primary construct — not a newly invented variant).
3. Fit **M1** = `Logit(divergence_z, rsi_z, neg_div_sq_z, trailing_return_10_z, trailing_return_30_z, trailing_return_60_z, activity_z)` on Fold A's training split.
4. Nested LR test, M1 vs. M0.1 (not vs. the null) — the actual question this hypothesis asks.
5. Out-of-sample log loss/Brier/calibration table, M1 vs. M0.1, Fold A.
6. **Two-fold confirmation immediately, not as a separate follow-on hypothesis** (this project's standing lesson from H008/H011: a single split is not sufficient at these effect sizes). Fold B reverses train/test roles, every statistic refit from scratch. Pre-specified pass bar, stated now: all four of (LR test significant, log loss improves, Brier improves, top-decile calibration gap improves) must hold on Fold B for M1 to be called confirmed — identical rule to H008/H011, applied from the start this time rather than added retroactively.
7. Report each new feature's own coefficient/significance in both folds — is either feature's contribution more stable than the other, mirroring EXP-014/015's finding that `neg_div_sq_z` and the RSI-quadratic/interaction terms overlapped rather than added independently?

Falsification-discipline note (ADR-0005): both feature choices (AR lags at the same three lookbacks H009 already used; the single activity measure EXP-005 already validated) are fixed from prior, independent results — not chosen by searching for whichever feature happens to help M0.1's test-set numbers. If Fold B fails any of the four criteria, M1 is not confirmed, full stop — this would be the third M-series stacking hypothesis (after H008, H011) to fail an identical two-fold bar, and should be read as strong evidence this specific linear-logistic-stacking approach is exhausted for this label, not grounds for a fourth attempt with yet another feature.

**Related:** H006, H007, H008, H009, H011 (`docs/hypotheses.md`), EXP-005, EXP-013, EXP-014, EXP-015, EXP-016, EXP-022, EXP-023 (`docs/experiments.md`), ADR-0005.

---

## H014

**Status:** proposed — contingent on H013: run only if H013's M1 passes two-fold confirmation, or with an explicit exploratory-only fallback to M0.1 if it does not (see Test plan item 1)

**Statement:**

Restricting evaluation to the most extreme, pre-specified tail of the current best-confirmed dev-period model's out-of-sample predicted probability — the top 0.1% and, separately and less strictly, the top 1% of predicted `P(Y_t=1)` on the test split — produces a mean dollar-per-contract return that clears this project's own $10/contract minimal cost floor (reported, though not required, against the $25/contract pessimistic floor), where evaluating the *average* flagged subset (every experiment through H011) has not.

**Motivation:** every economic sanity check run so far (H006/EXP-013 onward) has thresholded at the training-set base rate — a relatively loose cutoff that flags a large fraction of the sample and reports its *average* return. That average has never once cleared even the minimal cost floor. But a genuinely useful classifier does not need its average flagged trade to be profitable — it needs its most extreme-conviction trades to be. This project has never directly asked that question. It is a natural, cheap, final step once a two-fold-confirmed model exists: no new features, no new data, just a stricter, pre-specified selection rule applied to an already-fitted model's already-computed predictions.

**Test plan:**

1. Use whichever model most recently passed a two-fold confirmation in this project (H013's M1 if confirmed; otherwise fall back explicitly to M0.1 (H007), with this limitation stated up front — M0.1 was supported on a single split, not two-fold confirmed, so this run's own economic result should be read as exploratory, not confirmatory, if that fallback is used).
2. On Fold A's out-of-sample test split, rank rows by predicted `P(Y_t=1)`. Take the top 0.1% (n ≈ 1,900 rows, comparable in order of magnitude to H010's already-tested flagged samples) and, separately, the top 1% — both cutoffs fixed now, before looking at either subset's realized return, not chosen after seeing which percentile looks best.
3. Report, for each cutoff: n, mean/median realized 120s forward return (bps and dollars via `data.contracts.bps_return_to_dollars`), win probability, and the same figures for the *complementary* 99.9%/99% of the sample (contrast, not just the flagged subset in isolation).
4. Repeat identically on Fold B's own test split (the two-fold structure already required to confirm the underlying model gives this a second, independent read for free — do not skip it here even though it is a downstream economic check, not the primary confirmatory step, since H010 already demonstrated that an extreme-selection rule can look better than it is under a single sample).
5. Apply the pre-specified support bar (stated now): H014 is supported only if the top-0.1% mean dollar return clears $10/contract on **both** folds independently — a single-fold pass does not count, following this project's own established two-fold discipline even for a downstream economic check.

Falsification-discipline note (ADR-0005): the percentile cutoffs (0.1%, 1%) are fixed before inspecting either fold's results — chosen for being round numbers and for 0.1% landing in the same order-of-magnitude sample size H010 already evaluated, not searched over. If neither cutoff clears the floor on both folds, that is a real, decisive result: this project's entire linear-model-based signal family, at its most extreme observed conviction, still does not contain a tradable edge — the appropriate conclusion at that point is to stop extending this particular model family (see H016) rather than try a third percentile.

**Related:** H006, H007, H010, H013 (`docs/hypotheses.md`), EXP-013, EXP-017, EXP-024 (`docs/experiments.md`), ADR-0005.

---

## H015

**Status:** proposed — independent of H013/H014's outcome; a deliberately different mechanism, not a further extension of the same linear-model line, and worth running even if H013/H014 fail

**Statement:**

A conjunctive, boolean event-study rule — GC divergence beyond `threshold_sigma=4.0` (EXP-007's already-established higher-conviction threshold) AND the 60-second autoregressive momentum term favorable (`trailing_return_60_z`, H009's single dominant AR predictor, below its own training-period median — confirming rather than contradicting the mean-reversion direction) AND the cross-asset residual (`epsilon_GC,t`, H011) also negative — produces a mean forward GC return, at whichever of the six standard horizons is largest, that exceeds this project's $10/contract cost floor, where no single one of these three conditions has come close to doing so alone.

**Motivation:** every hypothesis in this project's M-series (H006-H008, H011, the proposed H013) tests incremental information by adding a feature to a *linear* logistic model and reading its average marginal coefficient. That approach has a structural blind spot: a rare conjunction of several independently-real-but-individually-small effects can produce a genuinely large, tradable edge in the small subset of observations where all of them align, even while each feature's own average linear coefficient stays economically tiny across the full sample — exactly the same reason H001 itself was only found by *boolean event conditioning*, not by an average-price-move regression. Three ingredients have each independently cleared their own statistical bar in this project (H001's divergence, H009's AR momentum, H011's cross-asset residual), but never conditioned jointly with each other or with a higher divergence threshold. This is the first hypothesis to ask whether their *conjunction*, not their *linear sum*, is where any tradable edge would actually live — deliberately positioned as a structurally different test from H012-H014, the one remaining mechanism this project has not yet tried.

**Test plan:**

1. Compute all three conditions from already-existing, already-tested feature code — no new library modules: `divergence()` (session-scoped, `threshold_sigma=4.0`), `trailing_return(60s, session-scoped)` compared to its own training-period median (a fixed a priori split point, not tuned), `cross_asset_residual()` (H011/EXP-021) sign.
2. Detect and deduplicate conjunctive events with `backtest.events.detect_events` (the same 300s cooldown used everywhere else in this project) on GC's own bar grid, development period only.
3. Report raw and deduplicated `n` up front, before any return calculation — given how selective a three-way AND condition on top of an already-rare sigma=4.0 threshold will be, explicitly check this against the ~20-30 event fragility floor before treating any headline number as meaningful, and report plainly if it is too small to be informative rather than reporting a number anyway.
4. `backtest.metrics.event_study_summary` at all six standard horizons, against both an unconditional baseline and an hour-of-day-matched random-time control (the same two-control standard as H001).
5. Convert to dollars via `data.contracts.bps_return_to_dollars`, compare against the $10/$25 floors.
6. If `n` is large enough to be meaningful (a transparent judgment call, not a hard pre-registered cutoff, given how unpredictable the joint-event rate is a priori) and the result looks positive, this still requires a second, independent confirmation (an out-of-sample split within the dev period, or a threshold-robustness check analogous to EXP-011) before being called anything more than exploratory — do not treat a single run of a three-way conjunctive filter as confirmatory on its own, given how easily a rare-event filter can be noise-dominated.

Falsification-discipline note (ADR-0005): all three thresholds (sigma=4.0, AR-median split, cross-asset-residual sign) are inherited unchanged from already-published prior results, not searched over. If the joint sample turns out too small to be informative, or the effect doesn't clear the cost floor, that is this hypothesis's real result — the correct response is to report it and stop, not to loosen a threshold until the sample is large enough to look significant.

**Related:** H001, H007, H009, H011, H013 (`docs/hypotheses.md`), EXP-007, EXP-021 (`docs/experiments.md`), ADR-0004, ADR-0005, CLAUDE.md Sections 2.3, 2.8, 9.

---

## H016

**Status:** proposed — a synthesis hypothesis, answered by cross-referencing H012-H015's results once run, not by a new experiment of its own

**Statement:**

None of GC/YM divergence, RSI, the convexity term, session-safe autoregressive lag terms, trade-intensity, or the cross-asset residual — individually, linearly combined, session-and-threshold-restricted, or conjunctively conditioned — produces an out-of-sample, two-fold-confirmed (or, for event-study forms, control-confirmed) mean dollar return per GC or YM contract that exceeds this project's own established $10/contract minimal round-trip cost floor, at any tested conviction level up to the most extreme pre-specified tail evaluated (H014's top 0.1%).

**Motivation:** this is the claim every hypothesis since H001 has implicitly been testing piece by piece, without ever being stated as a single, falsifiable, project-level statement with an explicit bar and an explicit stopping rule attached. Eleven hypotheses (H001-H011) and, pending, four more (H012-H015) will each have tested one candidate source of edge; each so far has landed on "statistically real, economically negligible." Stating the synthesis explicitly serves a concrete purpose given this conversation's stated token-budget concern: if H012-H015 also come back negative, this hypothesis gives the project a clean, pre-committed way to conclude that — within this data (GC/YM/ZN/6E `ohlcv-1s`, 1-second bars, the feature families tested to date) — no operationalizable edge exists, and to redirect future effort toward either (a) richer microstructure data (`mbp-1`, currently blocked by the $2.76 remaining Databento credit) or (b) a genuinely different instrument/data source, rather than continuing to generate further linear-model variants against the same inputs. This is explicitly **not** a license to stop testing early or to declare victory on a partial result — it is a pre-committed bar for when a negative conclusion is warranted, written down now, before H012-H015's results are known, specifically so that motivated reasoning after the fact ("just one more feature") doesn't quietly extend this line indefinitely.

**Test plan:**

1. No new data collection, no new modeling. Once H012, H013, H014, and H015 have each reported their own result (independently, on their own merits — see their own Test plans and support criteria), tabulate every distinct economic-magnitude figure produced across this project to date that was evaluated against the $10 floor, in one summary table: hypothesis, mechanism, largest dollar-per-contract figure found, whether it cleared $10, whether it cleared $25.
2. H016 is **rejected** (an edge does exist somewhere in this table) if **any single row** clears $10/contract on a properly out-of-sample, appropriately-confirmed (two-fold for model-based results, matched-control for event-study results) basis — one clean positive result is sufficient to falsify H016 as stated, regardless of how many other rows are negative.
3. H016 is **supported** only if every row fails to clear $10/contract. In that case, write the resulting recommendation (richer data vs. different instrument vs. stop) as this hypothesis's own Result, not as a separate, undocumented decision — keeping CLAUDE.md Section 2.7's discipline (a failed hypothesis, including this synthesis-level one, is a preserved research result) applied at the project level, not just the individual-feature level.
4. This hypothesis's own Status should be updated last, after H012-H015 are each independently finalized — it is explicitly a rollup, not a hypothesis to be tested via its own new experiment.

Falsification-discipline note (ADR-0005): the $10 floor and the "any single clean positive row falsifies this" rule are both fixed now, before H012-H015 are run — not loosened after seeing how those turn out, and not requiring unanimous failure across every conceivable future hypothesis (only across the ones actually run in this program to date) to be provisionally supported.

**Related:** H001-H015 (`docs/hypotheses.md`), all prior EXP entries (`docs/experiments.md`), ADR-0005, CLAUDE.md Sections 1.1, 1.3, 17.
