import numpy as np
import pytest
from readers.defs import TSISMPS3938_ROW_TAB

from pypana.analysis.distribution import LogNormalMode, MixtureFit
from pypana.data.defs import Quantity
from pypana.data.size_distribution import SizeDistribution
from pypana.pana_error import ParticleAnalysisError
from pypana.readers.tsi.tsi_smps3938 import TSISMPS3938InstrumentReader

SCAN = 13


def _distribution() -> SizeDistribution:
    return (
        TSISMPS3938InstrumentReader(TSISMPS3938_ROW_TAB)
        .read()
        .measurements[SCAN]
        .distributions[Quantity.NUMBER]
    )


def test_initial_mode_reaches_the_default_fit() -> None:
    """Starting at the seed gives the same fit as the automatic start."""
    distribution = _distribution()
    default = distribution.fit(modes=1)
    initial = LogNormalMode(
        np.float64(distribution.total),
        np.float64(distribution.geo_mean),
        np.float64(1.25),
    )

    fit = distribution.fit(initial=[initial])

    assert fit.total == pytest.approx(default.total, rel=1e-3)


def test_initial_modes_define_the_mixture() -> None:
    """Two initial modes give a mixture of two modes."""
    distribution = _distribution()
    initial = [
        LogNormalMode(
            np.float64(distribution.total / 2),
            np.float64(distribution.geo_mean * factor),
            np.float64(1.25),
        )
        for factor in (0.8, 1.25)
    ]

    fit = distribution.fit(initial=initial)

    assert isinstance(fit, MixtureFit)
    assert len(fit.modes) == len(initial)


def test_initial_mode_outside_bounds_raises() -> None:
    """A start width above the maximum raises."""
    wide = LogNormalMode(np.float64(1.0), np.float64(5e-8), np.float64(10.0))

    with pytest.raises(ParticleAnalysisError):
        _distribution().fit(initial=[wide])


def test_empty_initial_raises() -> None:
    """No initial modes raises."""
    with pytest.raises(ParticleAnalysisError):
        _distribution().fit(initial=[])


def test_repeated_family_matches_single_family() -> None:
    """Assigning the same family to every candidate gives the same fit."""
    distribution = _distribution()
    single = distribution.fit(modes=2)
    repeated = distribution.fit(modes=2, families=(LogNormalMode, LogNormalMode))

    assert repeated.total == pytest.approx(single.total, rel=1e-3)
