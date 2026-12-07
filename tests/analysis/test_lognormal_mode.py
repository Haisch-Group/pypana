import numpy as np
import pytest
from hypothesis import given, settings
from scipy.stats import lognorm

from analysis.strategies import lognormal_modes
from pypana.analysis.distribution import LogNormalMode

D_P = np.geomspace(1e-9, 1e-4, 400)


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_cdf_and_pdf_match_scipy(mode: LogNormalMode) -> None:
    """The functions equal scipy's lognormal with the shape ln(GSD) and the scale of the geometric mean."""
    s, scale = float(np.log(mode.geo_std_dev)), float(mode.geo_mean)
    expected_pdf = lognorm.pdf(D_P, s=s, scale=scale)

    np.testing.assert_allclose(
        mode.cdf(D_P), lognorm.cdf(D_P, s=s, scale=scale), rtol=1e-9, atol=1e-14
    )
    np.testing.assert_allclose(
        mode.pdf(D_P), expected_pdf, rtol=1e-9, atol=1e-12 * expected_pdf.max()
    )


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_pdf_is_the_derivative_of_the_cdf(mode: LogNormalMode) -> None:
    """The pdf equals the numerical derivative of the cdf where the density is not negligible."""
    h = 1e-6
    derivative = (mode.cdf(D_P * (1 + h)) - mode.cdf(D_P * (1 - h))) / (2 * h * D_P)
    pdf = mode.pdf(D_P)
    relevant = pdf > 1e-6 * pdf.max()

    np.testing.assert_allclose(derivative[relevant], pdf[relevant], rtol=1e-5)


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_pdf_integrates_to_one(mode: LogNormalMode) -> None:
    """The density integrates to one over the diameter."""
    d_p = np.geomspace(1e-12, 1e-1, 20001)

    assert np.isclose(np.trapezoid(mode.pdf(d_p), d_p), 1.0, rtol=1e-6)


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_peak_is_the_maximum_of_dn_dlogdp(mode: LogNormalMode) -> None:
    """The peak is at 10 ** mu with the height of the scaled dN/dlogdp there."""
    d_p, height = mode.peak
    dn_dlogdp = mode.total * np.log(10) * D_P * mode.pdf(D_P)

    assert np.isclose(d_p, 10.0**mode.mu)
    assert np.isclose(height, mode.total / (mode.sigma * np.sqrt(2 * np.pi)))
    assert dn_dlogdp.max() <= height * (1 + 1e-9)


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_log10_parameters_follow_the_physical_ones(mode: LogNormalMode) -> None:
    """The fit parameters mu and sigma are the log10 of the geometric mean and standard deviation."""
    assert np.isclose(mode.mu, np.log10(mode.geo_mean))
    assert np.isclose(mode.sigma, np.log10(mode.geo_std_dev))


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_from_log10_roundtrip(mode: LogNormalMode) -> None:
    """A mode built from the log10 parameters equals the original."""
    other = LogNormalMode.from_log10(n=mode.total, mu=mode.mu, sigma=mode.sigma)

    assert np.isclose(other.geo_mean, mode.geo_mean, rtol=1e-12)
    assert np.isclose(other.geo_std_dev, mode.geo_std_dev, rtol=1e-12)
    np.testing.assert_allclose(other.cdf(D_P), mode.cdf(D_P), rtol=1e-12, atol=1e-15)


@pytest.mark.parametrize(
    ("geo_mean", "geo_std_dev"), [(0.0, 1.5), (-1e-7, 1.5), (1e-7, 1.0), (1e-7, 0.8)]
)
def test_invalid_parameters_raise(geo_mean: float, geo_std_dev: float) -> None:
    """The geometric mean must be positive and the geometric standard deviation larger than 1."""
    with pytest.raises(ValueError):
        LogNormalMode(
            n=np.float64(10.0),
            geo_mean=np.float64(geo_mean),
            geo_std_dev=np.float64(geo_std_dev),
        )


def test_values_outside_of_the_diameter_range() -> None:
    """Non positive diameters hold no probability and infinity holds all of it."""
    mode = LogNormalMode(
        n=np.float64(10.0), geo_mean=np.float64(1e-7), geo_std_dev=np.float64(1.6)
    )
    outside = np.array([-1.0, 0.0])

    assert np.all(mode.cdf(outside) == 0.0)
    assert np.all(mode.pdf(outside) == 0.0)
    assert mode.cdf(np.inf) == 1.0
    assert mode.pdf(np.inf) == 0.0
