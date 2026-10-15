import numpy as np
import pytest
from hypothesis import given, settings
from numpy.typing import ArrayLike
from scipy.stats import lognorm

from analysis.strategies import lognormal_modes
from pypana.analysis.distribution import LogNormalMode, MixtureFit

QUANTILES = np.array([1e-6, 1e-3, 0.2, 0.5, 0.8, 0.999, 1 - 1e-6])


@settings(max_examples=25)
@given(mode=lognormal_modes())
def test_quantiles_match_scipy(mode: LogNormalMode) -> None:
    """For one lognormal mode the quantiles equal scipy's."""
    expected = lognorm.ppf(QUANTILES, s=np.log(mode.geo_std_dev), scale=mode.geo_mean)

    np.testing.assert_allclose(mode.quantiles(QUANTILES), expected, rtol=1e-7)


@settings(max_examples=25)
@given(first=lognormal_modes(), second=lognormal_modes())
def test_quantiles_invert_the_cdf(first: LogNormalMode, second: LogNormalMode) -> None:
    """The CDF of a mixture returns the quantiles."""
    mixture = MixtureFit([first, second])
    diameters = mixture.quantiles(QUANTILES)

    np.testing.assert_allclose(mixture.cdf(diameters), QUANTILES, atol=1e-9)
    assert np.all(np.diff(diameters) > 0)


@pytest.mark.parametrize("q", [0.5, [[0.1, 0.5], [0.9, 0.99]]])
def test_quantiles_require_one_dimension(q: ArrayLike) -> None:
    """Scalars and multidimensional arrays raise."""
    mode = LogNormalMode(
        n=np.float64(100.0), geo_mean=np.float64(1e-7), geo_std_dev=np.float64(2.0)
    )

    with pytest.raises(ValueError):
        mode.quantiles(q)


@pytest.mark.parametrize("q", [0.0, 1.0, [0.5, 1.2], [-0.1]])
def test_quantiles_outside_of_the_open_unit_interval_raise(q: ArrayLike) -> None:
    """Quantiles must be strictly between 0 and 1."""
    mode = LogNormalMode(
        n=np.float64(100.0), geo_mean=np.float64(1e-7), geo_std_dev=np.float64(2.0)
    )

    with pytest.raises(ValueError):
        mode.quantiles(q)
