# Trading strategy and research priorities

While this is primarily a research repository, the anticipated trading strategy affects which questions should be prioritized, how execution should be modeled, and how success should be measured.

## Origin of the hypothesis

A retail "learn to trade" webinar inspired this vein of research. The presenter described their main trading approach as tracking divergences between Gold Futures (`GC`) and Dow Futures (`YM`), with RSI as a possible secondary signal. When the two diverge, the approach buys the "dip" — apparently entering after the Dow futures have dropped and the Gold futures have already rebounded, as observed on a 1-second chart.

The course publishes a self-reported customer survey (October 2025, 782 respondents, of whom 482 reported usable trading results). Roughly two-thirds of those traders reported that they typically made money following the rules, with a self-reported average of about $188 in weekly profits. These figures are unaudited, self-selected, and self-reported, so they are treated here only as a loose motivating benchmark, not as evidence that the method works.


## Strategy status

The proposed method is not yet a validated trading strategy. It is a testable signal hypothesis:

> Short-horizon dislocations between gold futures and equity-index futures may contain information about subsequent gold price movement.

The initial instruments are:

* COMEX Gold futures (`GC`) as the predicted and traded instrument
* E-mini Dow futures (`YM`) as the primary comparison instrument
* Micro Gold (`MGC`) and Micro E-mini Dow (`MYM`) for lower-risk forward testing

The initial concept appears to combine:

* approximately one-second market observations
* short-horizon divergence between GC and YM
* GC momentum, potentially measured using RSI relative to its 50 center line
* mean-reversion entries after an unusual relative movement
* holding periods ranging from tens to hundreds of seconds
* approximately two or three selective trades per day

These details are provisional. The research should determine whether divergence, RSI, mean reversion, and the proposed holding periods have predictive value rather than treating them as fixed strategy components.

## Commercial objective

The first monetization path, if the signal survives research, is proprietary futures trading through a funded-trader program.

The purpose of the funded account is to:

1. limit the amount of personal capital exposed during forward testing
2. test whether the strategy survives a real trading interface and operational constraints
3. produce independently documented withdrawals
4. establish a live performance record
5. determine whether the strategy can generate attractive returns on purchased evaluation fees and actual risk capital

A funded-trader program is capital infrastructure, not evidence that the signal works. Passing an evaluation is not the primary research objective. The economically relevant outcome is repeated net withdrawals after all fees, failed evaluations, commissions, slippage, and the firm’s share of profits.

## Preliminary trade structure

A candidate trade would have the following form:

1. Observe synchronized GC and YM market data.
2. Estimate their recent normalized or volatility-adjusted movements.
3. Identify a statistically unusual divergence.
4. Determine whether the direction of the divergence implies a temporary displacement in GC.
5. Apply momentum, volatility, liquidity, time-of-day, and event-risk filters.
6. Enter GC or MGC only when estimated net expected value is positive.
7. Exit using a predefined time horizon, price target, stop, signal decay condition, or combination of these rules.
8. Record the complete intratrade path, not merely the entry and exit prices.

The strategy should remain flat outside its designated holding period. It is not intended to hold positions overnight.

## Initial risk posture

Forward testing should begin with micro contracts:

* Trade `MGC` rather than `GC`.
* Use `MYM` primarily as a reference market rather than as a required second position.
* Do not hedge the GC position by taking an offsetting YM position unless the strategy is deliberately redesigned as a spread trade and the selected firm permits it.
* Size initial per-trade risk as a small fraction of the account's maximum-loss allowance.
* Limit daily losses to substantially less than the firm’s formal maximum.
* Stop trading after an operational anomaly, data discrepancy, or platform problem.
* Avoid major scheduled news windows until those regimes have been studied separately.

A nominal $50,000 funded account usually represents only about $2,000 of actual loss capacity. All risk calculations should therefore use the maximum-loss allowance rather than the advertised account balance.

## Priority research questions

### 1. Does the signal exist?

This is the first and most important gate.

* How should GC/YM divergence be defined?
* Does GC lead YM, lag YM, or respond asymmetrically depending on direction?
* Is the signal mean-reverting, momentum-following, or regime-dependent?
* Does RSI add information after divergence, recent returns, and volatility are already included?
* Which forward-return horizons contain the strongest effect?
* Is the conditional return distribution economically different from unconditional GC returns?
* Does the effect remain after correcting for overlapping signals and multiple hypothesis testing?

The strategy should not advance if the effect is weak, unstable, or dependent on one arbitrary signal definition.

### 2. Is the effect executable?

A statistically significant relationship may still be untradeable.

* What bid or ask would have been available when the signal became observable?
* How much latency can the strategy tolerate?
* How frequently does the apparent edge disappear after one or two ticks of slippage?
* How do commissions and exchange fees affect MGC and GC differently?
* Are simulated limit-order fills relying on unrealistic queue priority?
* Does the effect survive pessimistic fill assumptions?
* Is liquidity sufficient at the intended trading times?
* Does the strategy remain profitable when entry is delayed by 250 milliseconds, one second, two seconds, or five seconds?

The preferred contract should be selected using expected net profit and survivability, not nominal contract size alone.

### 3. What produces the edge?

The research should distinguish a stable economic mechanism from an accidental correlation.

Candidate explanations include:

* asynchronous price discovery
* equity-market order-flow shocks
* temporary liquidity imbalances in gold
* dollar or Treasury movements affecting both markets differently
* scheduled macroeconomic announcements
* time-of-day liquidity effects
* market-open and market-close behavior
* changes in volatility or risk sentiment

The GC/YM relationship should be compared with alternatives such as:

* GC and ES
* GC and NQ
* GC and Treasury futures
* GC and dollar futures or another USD proxy
* GC and silver
* a multivariate macro reference basket

If another reference market dominates YM, the strategy should change rather than preserve the webinar formulation.

### 4. In which regimes does it work?

Aggregate profitability can conceal long periods of negative expected value.

Measure performance by:

* time of day
* day of week
* volatility regime
* liquidity regime
* scheduled announcement windows
* trend versus range-bound markets
* risk-on versus risk-off conditions
* rising versus falling interest-rate environments
* direction of the GC move
* direction of the YM move
* contract-roll proximity
* calendar year and quarter

A viable strategy may trade only in a narrow subset of these states.

### 5. What is the full trade-path distribution?

Because funded accounts impose path-dependent drawdowns, close-to-close returns are insufficient.

For every candidate trade, measure:

* net profit or loss
* maximum adverse excursion
* maximum favorable excursion
* time to maximum adverse excursion
* time to maximum favorable excursion
* realized holding period
* unrealized equity high
* drawdown from the unrealized equity high
* slippage
* spread at entry and exit
* order type and fill mechanism

This is especially important for firms using intraday trailing drawdown. A profitable trade can still damage or terminate an account if unrealized gains cause the loss threshold to rise before the trade reverses.

### 6. Does the strategy fit funded-account constraints?

Once an executable signal exists, replay the complete trade sequence under each firm’s exact rules.

Required outputs include:

* probability of passing the evaluation
* expected number of trading days to pass
* probability of failure before passing
* expected evaluation and reset fees
* probability of reaching the first payout
* expected time to first payout
* expected first-payout amount
* probability of breaching an intraday trailing drawdown
* probability of breaching an EOD drawdown
* effect of consistency requirements
* effect of payout buffers
* capital trapped by payout rules
* expected lifetime withdrawals per account
* net withdrawals after fees and the firm’s profit share
* probability of losing the account after a withdrawal

The central commercial metric should be:

$$
\frac{\text{Expected net withdrawals}}{\text{evaluation, activation, reset, data, platform, and trading costs}}
$$
This should be calculated per purchased evaluation and per month of operation.

### 7. Is the result robust?

Before purchasing an evaluation, require:

* chronological out-of-sample validation
* multiple market regimes
* day-level bootstrap inference
* sensitivity testing around every major parameter
* pessimistic execution assumptions
* stable results across nearby signal thresholds
* comparison with simple baselines
* falsification tests using unrelated or mechanically similar instruments
* replication on an independently acquired sample where practical

A profitable result that depends on one year, one threshold, one RSI window, or one execution assumption should be treated as overfit.

### 8. Can the strategy be operated reliably?

Operational questions include:

* Can GC and YM data be synchronized reliably?
* How should stale or missing observations be handled?
* Can signals be generated before their economic value decays?
* Is manual execution fast and consistent enough?
* Does the firm permit the intended level of automation?
* Can every signal, decision, order, fill, and rule state be logged?
* Can the system detect proximity to daily and account-level loss limits?
* Can the strategy stop automatically during data or platform failures?

Manual execution may be acceptable for initial testing, but it should not introduce an unmeasured discretionary layer that prevents the research from being reproduced.

## Research metrics

The research should report more than win rate.

At minimum, track:

* gross and net expected profit per trade
* median profit per trade
* win rate
* average winner and loser
* payoff ratio
* profit factor
* Sharpe and Sortino ratios where appropriate
* maximum drawdown
* expected shortfall
* maximum consecutive losses
* daily P&L concentration
* trade frequency
* capacity
* turnover
* commissions and slippage
* return per unit of effective loss allowance
* account-survival probability
* probability and expected value of a funded-account payout

The strategy should be evaluated at the trade, day, account, and portfolio-of-accounts levels.

## Proposed success criteria
These are designed to be updated based on empirical findings, not maintained as static benchmarks. When this project reaches the point of tracking performance criteria for proposed strategy, the evolution of the benchmarks must be tracked alongside the other artifacts in this repository.

### Survival
$$
\text{P(survive the next 22 trading days)} \ge 0.95
$$
This translates to a roughly 54% probability of each account surviving the following year of trades, if successive months are iid. We know they're not. This is a semi-arbitrary hurdle to clear; the more fundamental idea is to develop a trading strategy which can be sustained in the long term, at least while prop firms are required for capital/liquidity. Said differently, the real goal is "get paid consistently to learn."

### Periodic earnings

$$
\ge \text{\$188/week}
$$
Based on the self-reported survey results published by the originating course. Again, this is somewhat arbitrary given the high probability of sampling error. The actual number matters less than the underlying goal: meaningful, consistent net earnings from a strategy that meets predefined risk criteria.

## Decision gates

### Gate 1: Statistical evidence

Proceed only if divergence predicts future GC returns out of sample.

### Gate 2: Economic significance

Proceed only if the effect remains meaningful after conservative costs and execution delays.

### Gate 3: Robustness

Proceed only if results remain positive across nearby definitions, multiple periods, and relevant regimes.

### Gate 4: Account compatibility

Proceed only if replay under funded-account rules produces an acceptable probability of passing and reaching a withdrawal.

### Gate 5: Paper execution

Proceed only after the strategy can be executed consistently in a live-data paper environment.

### Gate 6: Small live test

Purchase one evaluation and trade the smallest practical contract size.

### Gate 7: First withdrawal

Treat the first completed withdrawal, rather than passing the evaluation, as the initial commercial proof point.

### Gate 8: Replication

Add another firm or account only after the first account produces a withdrawal and the realized execution record remains consistent with the research.

## Preliminary firm ranking

This ranking is a time-sensitive purchasing snapshot, not a permanent architectural decision. Prices, promotions, payout rules, and firm credibility should be rechecked immediately before purchasing an evaluation.

| Rank | Firm/program                 |  Trader share | Main advantage                                            | Main weakness                                      |                                 Score |
| ---: | ---------------------------- | ------------: | --------------------------------------------------------- | -------------------------------------------------- | ------------------------------------: |
|    1 | MyFundedFutures Rapid 50K    |           90% | Low promotional price; daily payouts; no activation fee   | $2,100 buffer; intraday funded drawdown            |                               **7.9** |
|    2 | LucidFlex 50K                |           90% | EOD funded drawdown; no buffer or funded consistency rule | Founded only in 2025; payout caps                  |                               **7.8** |
|    3 | TradeDay Intraday 50K        |        50–90% | No buffer; early withdrawals; six-year history            | Punitive initial 50% rake                          |                               **7.8** |
|    4 | Take Profit Trader 50K       |        80–90% | Simple daily payouts; no funded consistency               | Expensive without promotion                        |                               **7.2** |
|    5 | Topstep 50K                  |           90% | Strongest operating history and live-account credibility  | Payout restrictions; weak recent customer feedback |                               **7.0** |
|    6 | Earn2Trade Gauntlet Mini 50K |        50–80% | Established and unusually transparent                     | Strict rules and inferior economics                |                               **6.4** |
|    7 | Apex EOD 50K                 |    Up to 100% | Aggressive pricing and account scaling                    | Rule complexity and payout/compliance risk         |                               **6.4** |
|    8 | Trader2B Free Toro100        | 50% initially | Free evaluation and live equity-trading path              | Stocks only; not compatible with GC/YM futures     | **4.8 overall; 2.9 for this project** |

The ranking should eventually be replaced by strategy-specific simulation results. A firm with worse headline economics may be superior if its drawdown and payout rules produce a materially higher probability of withdrawal.

## Funded-account sequence

Do not purchase several accounts immediately.

1. Estimate the signal’s net expected value and complete trade-path distribution.
2. Replay the strategy against each finalist’s exact account rules.
3. Paper trade the strategy with live data.
4. Recheck current prices, rules, reviews, platform support, and prohibited strategies.
5. Purchase one account from the firm with the highest strategy-specific expected value.
6. Begin with MGC and conservative per-trade risk.
7. Optimize for a first withdrawal rather than rapid evaluation completion.
8. Reconcile paper assumptions with actual fills and account behavior.
9. Add a second firm only after one successful withdrawal.
10. Add Topstep or another mature firm as counterparty diversification if the strategy continues to perform.
11. Consider account replication or permitted trade copying only after repeated withdrawals.

Multiplying accounts before validating the strategy multiplies fees, operational complexity, and correlated failure. It does not create diversification when every account trades the same unproven signal.

## Stop conditions

Pause or terminate the strategy if:

* out-of-sample expected value becomes non-positive
* live slippage consumes the modeled edge
* performance depends on prohibited or unrealistic simulated fills
* realized drawdown materially exceeds the research distribution
* the strategy repeatedly fails funded-account simulations
* the firm changes its rules in a way that invalidates the account economics
* manual execution introduces inconsistent discretionary overrides
* the signal decays or disappears in recent data
* commercial results rely primarily on promotional pricing rather than trading profits

The objective is not to prove the webinar correct or to pass a funded-account challenge. The objective is to determine whether a reproducible, executable, risk-controlled trading edge exists and whether that edge can produce durable net withdrawals.
