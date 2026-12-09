import numpy as np
import pytest
from hypothesis import given, settings
from scipy.stats import genhyperbolic

from analysis.strategies import log_hyperbolic_modes
from pypana.analysis.distribution import LogHyperbolicMode


def _scipy(mode: LogHyperbolicMode) -> tuple[float, float, float, float]:
    """The a, b, loc and scale of scipy's generalized hyperbolic with p = 1 in log10 diameter."""
    rate_left = float(mode.left_exponent) * np.log(10)
    rate_right = float(mode.right_exponent) * np.log(10)
    alpha, beta = (rate_left + rate_right) / 2, (rate_left - rate_right) / 2
    gamma = np.sqrt(rate_left * rate_right)
    delta = float(mode.delta)

    return (
        alpha * delta,
        beta * delta,
        float(mode.mu) - delta * beta / gamma,
        delta,
    )


def _diameters(mode: LogHyperbolicMode) -> np.ndarray:
    """Diameters from a tenth to ten times the peak diameter."""
    return mode.peak_diameter * np.geomspace(0.1, 10.0, 80)


@settings(max_examples=10, deadline=None)
@given(mode=log_hyperbolic_modes())
def test_cdf_and_pdf_match_scipy(mode: LogHyperbolicMode) -> None:
    """The functions equal scipy's hyperbolic distribution in the log10 diameter."""
    d_p = _diameters(mode)
    a, b, loc, scale = _scipy(mode)
    u = np.log10(d_p)
    expected_pdf = genhyperbolic.pdf(u, 1, a, b, loc=loc, scale=scale) / (
        d_p * np.log(10)
    )

    np.testing.assert_allclose(
        mode.cdf(d_p),
        genhyperbolic.cdf(u, 1, a, b, loc=loc, scale=scale),
        atol=1e-5,
    )
    np.testing.assert_allclose(
        mode.pdf(d_p), expected_pdf, rtol=1e-7, atol=1e-12 * expected_pdf.max()
    )


@settings(max_examples=25, deadline=None)
@given(mode=log_hyperbolic_modes())
def test_pdf_integrates_to_one(mode: LogHyperbolicMode) -> None:
    """The density integrates to one over the diameter."""
    d_p = np.geomspace(1e-16, 1e-1, 400001)

    assert np.isclose(np.trapezoid(mode.pdf(d_p), d_p), 1.0, rtol=1e-4)


@settings(max_examples=25, deadline=None)
@given(mode=log_hyperbolic_modes())
def test_peak_is_the_maximum_of_dn_dlogdp(mode: LogHyperbolicMode) -> None:
    """The peak is at the peak diameter with the height of the scaled dN/dlogdp there."""
    d_p, height = mode.peak
    grid = np.geomspace(1e-9, 1e-4, 4000)
    dn_dlogdp = mode.total * np.log(10) * grid * mode.pdf(grid)

    assert np.isclose(d_p, mode.peak_diameter)
    assert dn_dlogdp.max() <= height * (1 + 1e-9)


@settings(max_examples=25, deadline=None)
@given(mode=log_hyperbolic_modes())
def test_tails_follow_the_power_laws(mode: LogHyperbolicMode) -> None:
    """Far from the peak dN/dlogdp falls with the exponents."""
    d_p = mode.peak_diameter * np.array([1e-12, 1e-11, 1e11, 1e12])
    dn_dlogdp = d_p * mode.pdf(d_p)
    left, right = np.diff(np.log10(dn_dlogdp[:2])), np.diff(np.log10(dn_dlogdp[2:]))

    assert np.isclose(left[0], mode.left_exponent, rtol=1e-3)
    assert np.isclose(right[0], -mode.right_exponent, rtol=1e-3)


@settings(max_examples=25, deadline=None)
@given(mode=log_hyperbolic_modes())
def test_from_log10_roundtrip(mode: LogHyperbolicMode) -> None:
    """A mode built from the log10 parameters equals the original."""
    other = LogHyperbolicMode.from_log10(
        n=mode.total,
        mu=mode.mu,
        left_exponent=mode.left_exponent,
        right_exponent=mode.right_exponent,
        delta=mode.delta,
    )
    d_p = _diameters(mode)

    assert np.isclose(other.peak_diameter, mode.peak_diameter, rtol=1e-12)
    np.testing.assert_allclose(other.pdf(d_p), mode.pdf(d_p), rtol=1e-12)


@pytest.mark.parametrize(
    ("peak_diameter", "left", "right", "width_factor"),
    [
        (0.0, 3.0, 3.0, 1.2),
        (-1e-7, 3.0, 3.0, 1.2),
        (1e-7, 0.0, 3.0, 1.2),
        (1e-7, 3.0, -1.0, 1.2),
        (1e-7, 3.0, 3.0, 1.0),
    ],
)
def test_invalid_parameters_raise(
    peak_diameter: float, left: float, right: float, width_factor: float
) -> None:
    """The peak diameter and exponents must be positive and the width factor larger than 1."""
    with pytest.raises(ValueError):
        LogHyperbolicMode(
            n=np.float64(10.0),
            peak_diameter=np.float64(peak_diameter),
            left_exponent=np.float64(left),
            right_exponent=np.float64(right),
            width_factor=np.float64(width_factor),
        )


def test_values_outside_of_the_diameter_range() -> None:
    """Non positive diameters hold no probability and infinity holds all of it."""
    mode = LogHyperbolicMode(
        n=np.float64(10.0),
        peak_diameter=np.float64(1e-7),
        left_exponent=np.float64(3.0),
        right_exponent=np.float64(4.0),
        width_factor=np.float64(1.3),
    )
    outside = np.array([-1.0, 0.0])

    assert np.all(mode.cdf(outside) == 0.0)
    assert np.all(mode.pdf(outside) == 0.0)
    assert mode.cdf(np.inf) == 1.0
    assert mode.pdf(np.inf) == 0.0
