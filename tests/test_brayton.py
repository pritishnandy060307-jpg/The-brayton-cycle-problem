"""Regression tests for the constant-property Brayton reference solver."""
import math
import pytest

from brayton import solve_brayton


BASE = dict(t1=288.15, t3=1373.15, p1=0.1, p2=1.0)


def independent_ideal_efficiency(pr, gamma):
    return 1.0 - pr ** (-(gamma - 1.0) / gamma)


def test_ideal_cycle_matches_independent_textbook_efficiency():
    result = solve_brayton(**BASE)
    expected = independent_ideal_efficiency(10.0, 1.4)
    assert result.thermal_efficiency == pytest.approx(expected, rel=1e-12)
    assert result.t2s == pytest.approx(288.15 * 10.0 ** (2.0 / 7.0))
    assert result.t4s == pytest.approx(1373.15 / 10.0 ** (2.0 / 7.0))


def test_first_law_energy_balance():
    result = solve_brayton(**BASE, compressor_efficiency=0.86,
                           turbine_efficiency=0.90,
                           combustor_pressure_ratio=0.95)
    assert result.net_work == pytest.approx(
        result.heat_added - result.heat_rejected, rel=1e-12, abs=1e-12
    )
    assert result.t2 > result.t1
    assert result.t3 > result.t4
    assert result.p2 > result.p3 > result.p4


@pytest.mark.parametrize("ratio", [1.0, 1.01, 0.0, -0.1, math.inf, math.nan])
def test_invalid_combustor_pressure_ratio_rejected(ratio):
    with pytest.raises(ValueError):
        solve_brayton(**BASE, combustor_pressure_ratio=ratio)


@pytest.mark.parametrize("eta_name", ["compressor_efficiency", "turbine_efficiency"])
@pytest.mark.parametrize("eta", [0.0, -0.1, 1.01, math.inf, math.nan])
def test_invalid_component_efficiency_rejected(eta_name, eta):
    with pytest.raises(ValueError):
        solve_brayton(**BASE, **{eta_name: eta})


@pytest.mark.parametrize("pressure", [0.0, -1.0, math.inf, math.nan])
def test_invalid_absolute_pressures_rejected(pressure):
    with pytest.raises(ValueError):
        solve_brayton(t1=288.15, t3=1373.15, p1=pressure, p2=1.0)


def test_no_turbine_expansion_rejected():
    with pytest.raises(ValueError, match="turbine inlet pressure"):
        solve_brayton(**BASE, combustor_pressure_ratio=0.1)


def test_non_power_producing_cycle_rejected():
    with pytest.raises(ValueError, match="net specific work"):
        solve_brayton(t1=288.15, t3=300.0, p1=0.1, p2=1.0)


def test_pressure_ratio_sweep_is_finite_when_operable():
    for pressure_ratio in (1.0, 1.5, 2.0, 5.0, 10.0, 20.0, 40.0, 60.0):
        result = solve_brayton(
            t1=288.15, t3=1800.0, p1=0.1, p2=0.1 * pressure_ratio,
            compressor_efficiency=0.88, turbine_efficiency=0.91,
            combustor_pressure_ratio=0.99,
        )
        assert math.isfinite(result.thermal_efficiency)
        assert 0.0 < result.thermal_efficiency < 1.0
