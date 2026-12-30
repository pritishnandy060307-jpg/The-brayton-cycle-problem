"""Validated constant-specific-heat Brayton-cycle reference solver.

Scope
-----
This module implements a single-spool, open, air-standard Brayton cycle with
constant gamma and constant cp. It includes compressor and turbine
isentropic-efficiency effects and a combustor total-pressure ratio.

It does NOT implement regeneration, intercooling, reheating, combined cycles,
real-fluid properties, variable specific heats, or mass-flow-rate modelling.

All temperatures are absolute kelvin and pressures are positive absolute
pressures in a consistent unit. Specific works and heats use the same units
as cp (for example kJ/kg-K gives kJ/kg).
"""
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class BraytonResult:
    """State points and specific energy terms for an open Brayton cycle."""

    t1: float
    t2s: float
    t2: float
    t3: float
    t4s: float
    t4: float
    p1: float
    p2: float
    p3: float
    p4: float
    compressor_work: float
    turbine_work: float
    net_work: float
    heat_added: float
    heat_rejected: float
    thermal_efficiency: float
    back_work_ratio: float


def _finite_positive(name: str, value: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite positive number") from exc
    if not math.isfinite(number) or number <= 0.0:
        raise ValueError(f"{name} must be a finite positive number")
    return number


def solve_brayton(
    *,
    t1: float,
    t3: float,
    p1: float,
    p2: float,
    combustor_pressure_ratio: float = 1.0,
    compressor_efficiency: float = 1.0,
    turbine_efficiency: float = 1.0,
    gamma: float = 1.4,
    cp: float = 1.004,
) -> BraytonResult:
    """Solve an open Brayton cycle using constant-cp, constant-gamma air.

    Combustor pressure ratio is p3/p2, hence 0 < ratio <= 1. The turbine
    expands from p3 to p4=p1. Non-positive heat addition or non-positive net
    specific work is rejected as a non-power-producing operating point.
    """
    t1 = _finite_positive("t1", t1)
    t3 = _finite_positive("t3", t3)
    p1 = _finite_positive("p1", p1)
    p2 = _finite_positive("p2", p2)
    gamma = _finite_positive("gamma", gamma)
    cp = _finite_positive("cp", cp)
    if gamma <= 1.0:
        raise ValueError("gamma must be greater than 1")
    if p2 <= p1:
        raise ValueError("compressor outlet pressure p2 must exceed p1")

    pressure_ratio_cc = float(combustor_pressure_ratio)
    eta_c = float(compressor_efficiency)
    eta_t = float(turbine_efficiency)
    for name, value in (
        ("combustor_pressure_ratio", pressure_ratio_cc),
        ("compressor_efficiency", eta_c),
        ("turbine_efficiency", eta_t),
    ):
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
    if not 0.0 < pressure_ratio_cc <= 1.0:
        raise ValueError("combustor_pressure_ratio must be in (0, 1]")
    if not 0.0 < eta_c <= 1.0:
        raise ValueError("compressor_efficiency must be in (0, 1]")
    if not 0.0 < eta_t <= 1.0:
        raise ValueError("turbine_efficiency must be in (0, 1]")

    p3 = pressure_ratio_cc * p2
    p4 = p1
    if p3 <= p4:
        raise ValueError(
            "turbine inlet pressure p3 must exceed turbine outlet pressure p4"
        )
    pressure_exponent = (gamma - 1.0) / gamma
    t2s = t1 * (p2 / p1) ** pressure_exponent
    t4s = t3 * (p4 / p3) ** pressure_exponent
    t2 = t1 + (t2s - t1) / eta_c
    t4 = t3 - eta_t * (t3 - t4s)

    wc = cp * (t2 - t1)
    wt = cp * (t3 - t4)
    qin = cp * (t3 - t2)
    qout = cp * (t4 - t1)
    wnet = wt - wc
    if not all(math.isfinite(x) for x in (t2, t4, wc, wt, qin, qout, wnet)):
        raise ValueError("cycle calculation produced a non-finite thermodynamic state")
    if qin <= 0.0:
        raise ValueError("heat added must be positive; require t3 > t2")
    if wnet <= 0.0:
        raise ValueError("net specific work must be positive for a power-producing cycle")
    eta = wnet / qin
    bwr = wc / wt if wt > 0.0 else math.inf
    if not math.isfinite(eta) or not 0.0 < eta < 1.0:
        raise ValueError("calculated thermal efficiency is outside the physical range (0, 1)")
    if not math.isfinite(bwr):
        raise ValueError("back-work ratio is not finite")
    return BraytonResult(
        t1, t2s, t2, t3, t4s, t4, p1, p2, p3, p4,
        wc, wt, wnet, qin, qout, eta, bwr,
    )
