import numpy as np
import pytest
from hypothesis import given, settings
from scipy.stats import weibull_min

from analysis.strategies import weibull_modes
from pypana.analysis.distribution import WeibullMode

D_P = np.geomspace(1e-9, 1e-4, 400)


@settings(max_examples=25)
@given(mode=weibull_modes())
def test_cdf_and_pdf_match_scipy(mode: WeibullMode) -> None:
    """The functions equal scipy's Weibull with the shape and the scale."""
    expected_pdf = weibull_min.pdf(D_P, float(mode.shape), scale=float(mode.scale))

    np.testing.assert_allclose(
        mode.cdf(D_P),
        weibull_min.cdf(D_P, float(mode.shape), scale=float(mode.scale)),
        rtol=1e-9,
        atol=1e-14,
    )
    np.testing.assert_allclose(
        mode.pdf(D_P), expected_pdf, rtol=1e-9, atol=1e-12 * expected_pdf.max()
    )


@settings(max_examples=25)
@given(mode=weibull_modes())
def test_pdf_integrates_to_one(mode: WeibullMode) -> None:
    """The density integrates to one over the diameter."""
    d_p = np.geomspace(1e-16, 1e-1, 200001)

    assert np.isclose(np.trapezoid(mode.pdf(d_p), d_p), 1.0, rtol=1e-5)


@settings(max_examples=25)
@given(mode=weibull_modes())
def test_peak_is_the_maximum_of_dn_dlogdp(mode: WeibullMode) -> None:
    """The peak is at the scale with the height of the scaled dN/dlogdp there."""
    d_p, height = mode.peak
    dn_dlogdp = mode.total * np.log(10) * D_P * mode.pdf(D_P)

    assert np.isclose(d_p, mode.scale)
    assert np.isclose(height, mode.total * mode.shape * np.log(10) / np.e)
    assert dn_dlogdp.max() <= height * (1 + 1e-9)


@settings(max_examples=25)
@given(mode=weibull_modes())
def test_from_log10_roundtrip(mode: WeibullMode) -> None:
    """A mode built from the log10 parameters equals the original."""
    other = WeibullMode.from_log10(n=mode.total, mu=mode.mu, shape=mode.shape)

    assert np.isclose(other.scale, mode.scale, rtol=1e-12)
    np.testing.assert_allclose(other.cdf(D_P), mode.cdf(D_P), rtol=1e-12, atol=1e-15)


@pytest.mark.parametrize(
    ("scale", "shape"), [(0.0, 3.0), (-1e-7, 3.0), (1e-7, 0.0), (1e-7, -2.0)]
)
def test_invalid_parameters_raise(scale: float, shape: float) -> None:
    """The scale and the shape must be positive."""
    with pytest.raises(ValueError):
        WeibullMode(
            n=np.float64(10.0), scale=np.float64(scale), shape=np.float64(shape)
        )


def test_values_outside_of_the_diameter_range() -> None:
    """Non positive diameters hold no probability and infinity holds all of it."""
    mode = WeibullMode(
        n=np.float64(10.0), scale=np.float64(1e-7), shape=np.float64(4.0)
    )
    outside = np.array([-1.0, 0.0])

    assert np.all(mode.cdf(outside) == 0.0)
    assert np.all(mode.pdf(outside) == 0.0)
    assert mode.cdf(np.inf) == 1.0
    assert mode.pdf(np.inf) == 0.0
