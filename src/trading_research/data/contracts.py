"""Contract specifications and tick/dollar conversion utilities.

CLAUDE.md Section 7: `data/` owns contract metadata. This module has no
feature-calculation or trading-decision logic (ADR-0004) -- it only
converts between price-space quantities (raw price, price change, bps
return) and dollar-space quantities (contract notional value, dollar P&L
per contract), using each instrument's exchange-published contract
multiplier and minimum tick.

None of `features/`, `backtest/`, or `signals/` needs this module: every
return statistic already computed in this project (`forward_return`,
`trailing_return`, `divergence`, RSI) is a price *ratio*, which is
dimensionless and identical whether computed on a per-unit price or a full
contract value -- the multiplier cancels out of the ratio. This module
exists for the one place that ratio needs to become an absolute dollar
amount: position sizing, margin, and P&L/cost estimates (CLAUDE.md Section
1.3), not the statistical research itself.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContractSpec:
    """Static, exchange-published contract metadata for one futures product.

    Values are manually entered from CME Group's published contract specs
    (see the registry below for sources) -- not fetched live, and not
    guaranteed to track a mid-contract exchange revision (rare, but CME
    does occasionally change multipliers/tick sizes). Verify against
    cmegroup.com before relying on these for a live trading decision.
    """

    symbol: str
    price_unit: str  # what a curated close/high/low value is denominated in
    contract_multiplier: float  # dollars of contract value per 1.0 unit of price
    tick_size: float  # minimum price increment, in price_unit
    tick_value: float  # dollar value of one tick_size move, per contract

    def __post_init__(self) -> None:
        expected_tick_value = self.tick_size * self.contract_multiplier
        if abs(expected_tick_value - self.tick_value) > 1e-9:
            raise ValueError(
                f"{self.symbol}: tick_size ({self.tick_size}) * contract_multiplier "
                f"({self.contract_multiplier}) = {expected_tick_value}, does not match "
                f"stated tick_value ({self.tick_value})"
            )


# Source: CME Group contract specs (cmegroup.com), confirmed 2026-08-21.
# GC: https://www.cmegroup.com/markets/metals/precious/gold.contractSpecs.html
# YM: https://www.cmegroup.com/markets/equities/dow-jones/e-mini-dow.contractSpecs.html
# Both confirmed against the curated data's own `close` values (GC prints in
# the low-$2000s-$2700s/oz, YM in the high-$30000s-$40000s index points over
# the development period) -- neither series is pre-multiplied by its
# contract_multiplier.
_CONTRACT_SPECS: dict[str, ContractSpec] = {
    "GC.v.0": ContractSpec(
        symbol="GC.v.0",
        price_unit="USD per troy ounce",
        contract_multiplier=100.0,  # 100 troy ounces per contract
        tick_size=0.10,
        tick_value=10.00,
    ),
    "YM.v.0": ContractSpec(
        symbol="YM.v.0",
        price_unit="Dow Jones Industrial Average index points",
        contract_multiplier=5.0,  # $5 x index
        tick_size=1.0,  # 1 index point
        tick_value=5.00,
    ),
}


def get_contract_spec(symbol: str) -> ContractSpec:
    """Look up the static contract spec for a curated symbol (e.g. "GC.v.0").

    Raises:
        ValueError: if `symbol` has no registered contract spec.
    """
    try:
        return _CONTRACT_SPECS[symbol]
    except KeyError:
        raise ValueError(
            f"no contract spec registered for {symbol!r} -- known symbols: "
            f"{sorted(_CONTRACT_SPECS)}"
        ) from None


def contract_value(symbol: str, price: float) -> float:
    """Notional dollar value of one contract at `price` (in the symbol's own price_unit)."""
    return price * get_contract_spec(symbol).contract_multiplier


def price_move_to_dollars(symbol: str, price_move: float) -> float:
    """Dollar P&L per contract for an absolute price change of `price_move`
    (in the symbol's own price_unit) -- e.g. a $1.00 GC move, or a 5.0-point
    YM move."""
    return price_move * get_contract_spec(symbol).contract_multiplier


def ticks_to_dollars(symbol: str, n_ticks: float) -> float:
    """Dollar P&L per contract for a move of `n_ticks` minimum tick increments."""
    return n_ticks * get_contract_spec(symbol).tick_value


def fractional_return_to_dollars(symbol: str, price: float, fractional_return: float) -> float:
    """Dollar P&L per contract for a fractional (not bps) return starting from `price`.

    This is the one place a `features/returns.py`-style dimensionless
    return output needs the contract multiplier to become an absolute
    dollar amount -- see this module's docstring.
    """
    return fractional_return * contract_value(symbol, price)


def bps_return_to_dollars(symbol: str, price: float, bps: float) -> float:
    """Dollar P&L per contract for a bps-denominated return starting from `price`.

    Convenience wrapper: `fractional_return_to_dollars(symbol, price, bps / 1e4)`.
    """
    return fractional_return_to_dollars(symbol, price, bps / 1e4)
