import numpy as np
import pytest
from hypothesis import given, settings
from scipy.stats import laplace_asymmetric

from analysis.strategies import skew_log_laplace_modes
from pypana.analysis.distribution import SkewLogLaplaceMode

D_P = np.geomspace(1e-9, 1e-4, 400)


def _scipy(mode: SkewLogLaplaceMode) -> tuple[float, float, float]:
    """The shape, location and scale of scipy's asymmetric Laplace in log10 diameter."""
    return (
        float(np.sqrt(mode.alpha / mode.beta)),
        float(mode.mu),
        float(np.sqrt(mode.alpha * mode.beta)),
    )


@settings(max_examples=25)
@given(mode=skew_log_laplace_modes())
def test_cdf_and_pdf_match_scipy(mode: SkewLogLaplaceMode) -> None:
    """The functions equal scipy's asymmetric Laplace in the log10 diameter."""
    kappa, loc, scale = _scipy(mode)
    u = np.log10(D_P)
    expected_pdf = laplace_asymmetric.pdf(u, kappa, loc=loc, scale=scale) / (
        D_P * np.log(10)
    )

    np.testing.assert_allclose(
        mode.cdf(D_P),
        laplace_asymmetric.cdf(u, kappa, loc=loc, scale=scale),
        rtol=1e-9,
        atol=1e-14,
    )
    np.testing.assert_allclose(
        mode.pdf(D_P), expected_pdf, rtol=1e-9, atol=1e-12 * expected_pdf.max()
    )


@settings(max_examples=25)
@given(mode=skew_log_laplace_modes())
def test_pdf_integrates_to_one(mode: SkewLogLaplaceMode) -> None:
    """The density integrates to one over the diameter."""
    d_p = np.geomspace(1e-12, 1e-1, 200001)

    assert np.isclose(np.trapezoid(mode.pdf(d_p), d_p), 1.0, rtol=1e-5)


@settings(max_examples=25)
@given(mode=skew_log_laplace_modes())
def test_peak_is_the_maximum_of_dn_dlogdp(mode: SkewLogLaplaceMode) -> None:
    """The peak is at the peak diameter with the height of the scaled dN/dlogdp there."""
    d_p, height = mode.peak
    dn_dlogdp = mode.total * np.log(10) * D_P * mode.pdf(D_P)

    assert np.isclose(d_p, mode.peak_diameter)
    assert np.isclose(height, mode.total / (mode.alpha + mode.beta))
    assert dn_dlogdp.max() <= height * (1 + 1e-9)


@settings(max_examples=25)
@given(mode=skew_log_laplace_modes())
def test_from_log10_roundtrip(mode: SkewLogLaplaceMode) -> None:
    """A mode built from the log10 parameters equals the original."""
    other = SkewLogLaplaceMode.from_log10(
        n=mode.total, mu=mode.mu, alpha=mode.alpha, beta=mode.beta
    )

    assert np.isclose(other.peak_diameter, mode.peak_diameter, rtol=1e-12)
    np.testing.assert_allclose(other.cdf(D_P), mode.cdf(D_P), rtol=1e-12, atol=1e-15)


@pytest.mark.parametrize(
    ("peak_diameter", "left_factor", "right_factor"),
    [(0.0, 1.5, 1.5), (-1e-7, 1.5, 1.5), (1e-7, 1.0, 1.5), (1e-7, 1.5, 0.8)],
)
def test_invalid_parameters_raise(
    peak_diameter: float, left_factor: float, right_factor: float
) -> None:
    """The peak diameter must be positive and both factors larger than 1."""
    with pytest.raises(ValueError):
        SkewLogLaplaceMode(
            n=np.float64(10.0),
            peak_diameter=np.float64(peak_diameter),
            left_factor=np.float64(left_factor),
            right_factor=np.float64(right_factor),
        )


def test_values_outside_of_the_diameter_range() -> None:
    """Non positive diameters hold no probability and infinity holds all of it."""
    mode = SkewLogLaplaceMode(
        n=np.float64(10.0),
        peak_diameter=np.float64(1e-7),
        left_factor=np.float64(1.5),
        right_factor=np.float64(1.8),
    )
    outside = np.array([-1.0, 0.0])

    assert np.all(mode.cdf(outside) == 0.0)
    assert np.all(mode.pdf(outside) == 0.0)
    assert mode.cdf(np.inf) == 1.0
    assert mode.pdf(np.inf) == 0.0
