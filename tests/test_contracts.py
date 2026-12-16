import pytest

from trading_research.data.contracts import (
    ContractSpec,
    bps_return_to_dollars,
    contract_value,
    fractional_return_to_dollars,
    get_contract_spec,
    price_move_to_dollars,
    ticks_to_dollars,
)


def test_gc_spec_matches_cme_contract_specs():
    spec = get_contract_spec("GC.v.0")
    assert spec.contract_multiplier == 100.0
    assert spec.tick_size == pytest.approx(0.10)
    assert spec.tick_value == pytest.approx(10.00)


def test_ym_spec_matches_cme_contract_specs():
    spec = get_contract_spec("YM.v.0")
    assert spec.contract_multiplier == 5.0
    assert spec.tick_size == pytest.approx(1.0)
    assert spec.tick_value == pytest.approx(5.00)


def test_get_contract_spec_unknown_symbol_raises():
    with pytest.raises(ValueError, match="no contract spec registered"):
        get_contract_spec("CL.v.0")


def test_contract_spec_rejects_inconsistent_tick_value():
    with pytest.raises(ValueError, match="does not match stated tick_value"):
        ContractSpec(
            symbol="BAD",
            price_unit="USD",
            contract_multiplier=100.0,
            tick_size=0.10,
            tick_value=999.0,
        )


def test_contract_value_gc():
    assert contract_value("GC.v.0", 2600.0) == pytest.approx(260_000.0)


def test_contract_value_ym():
    assert contract_value("YM.v.0", 40_000.0) == pytest.approx(200_000.0)


def test_price_move_to_dollars_gc_one_dollar_move():
    # CME spec: a $1.00/oz GC move is worth $100/contract.
    assert price_move_to_dollars("GC.v.0", 1.0) == pytest.approx(100.0)


def test_price_move_to_dollars_ym_one_point_move():
    assert price_move_to_dollars("YM.v.0", 1.0) == pytest.approx(5.0)


def test_ticks_to_dollars_gc_one_tick():
    assert ticks_to_dollars("GC.v.0", 1) == pytest.approx(10.0)


def test_ticks_to_dollars_gc_multiple_ticks():
    assert ticks_to_dollars("GC.v.0", 3) == pytest.approx(30.0)


def test_ticks_to_dollars_ym_one_tick():
    assert ticks_to_dollars("YM.v.0", 1) == pytest.approx(5.0)


def test_fractional_return_to_dollars_matches_manual_calc():
    # 0.3 bps = 0.00003 fractional return, at GC price $2,600, 100oz/contract
    # -> 2,600 * 100 * 0.00003 = $7.80/contract.
    result = fractional_return_to_dollars("GC.v.0", price=2600.0, fractional_return=0.00003)
    assert result == pytest.approx(7.80)


def test_bps_return_to_dollars_matches_fractional_equivalent():
    bps_result = bps_return_to_dollars("GC.v.0", price=2600.0, bps=0.3)
    fractional_result = fractional_return_to_dollars(
        "GC.v.0", price=2600.0, fractional_return=0.3 / 1e4
    )
    assert bps_result == pytest.approx(fractional_result)
    assert bps_result == pytest.approx(7.80)


def test_bps_return_to_dollars_ym():
    result = bps_return_to_dollars("YM.v.0", price=40_000.0, bps=0.3)
    # 0.00003 * 40,000 * 5 = $6.00/contract
    assert result == pytest.approx(6.00)


def test_zero_return_is_zero_dollars():
    assert fractional_return_to_dollars("GC.v.0", price=2600.0, fractional_return=0.0) == 0.0


def test_negative_return_gives_negative_dollars():
    result = fractional_return_to_dollars("GC.v.0", price=2600.0, fractional_return=-0.00003)
    assert result == pytest.approx(-7.80)
