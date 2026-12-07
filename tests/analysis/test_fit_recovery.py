import numpy as np
import pytest
from readers.defs import TSISMPS3938_ROW_TAB

from pypana.analysis.distribution import (
    LogHyperbolicMode,
    LogNormalMode,
    MixtureFit,
    SkewLogLaplaceMode,
    WeibullMode,
)
from pypana.analysis.distribution.logspacemode import LogSpaceMode
from pypana.data.defs import Quantity
from pypana.data.size_distribution import SizeDistribution
from pypana.readers.tsi.tsi_smps3938 import TSISMPS3938InstrumentReader

SCAN = 13


def _synthetic(modes: list[LogSpaceMode]) -> SizeDistribution:
    """A noise free distribution on the axis of a real scan, holding the content of the modes per bin."""
    axis = (
        TSISMPS3938InstrumentReader(TSISMPS3938_ROW_TAB)
        .read()
        .measurements[SCAN]
        .distributions[Quantity.NUMBER]
        .axis
    )
    u_lower, u_upper = np.log10(axis.d_lower), np.log10(axis.d_upper)
    delta = sum(
        (type(mode).binned(u_lower, u_upper, mode.params) for mode in modes),
        start=np.zeros(axis.n_bins),
    )

    return SizeDistribution(quantity=Quantity.NUMBER, axis=axis, delta=delta)


SINGLE_MODES = [
    LogNormalMode(np.float64(5000.0), np.float64(8e-8), np.float64(1.5)),
    SkewLogLaplaceMode(
        np.float64(5000.0), np.float64(8e-8), np.float64(1.3), np.float64(1.6)
    ),
    WeibullMode(np.float64(5000.0), np.float64(8e-8), np.float64(4.0)),
    LogHyperbolicMode(
        np.float64(5000.0),
        np.float64(8e-8),
        np.float64(4.0),
        np.float64(6.0),
        np.float64(1.15),
    ),
]


@pytest.mark.parametrize("mode", SINGLE_MODES, ids=lambda mode: type(mode).__name__)
def test_single_mode_is_recovered(mode: LogSpaceMode) -> None:
    """Fitting noise free data of one mode returns its parameters."""
    fit = _synthetic([mode]).fit(modes=1, families=(type(mode),))

    assert isinstance(fit, type(mode))
    np.testing.assert_allclose(fit.params, mode.params, rtol=1e-3)


def test_families_of_a_mixture_are_found_in_order() -> None:
    """The search assigns the right family to each seed position."""
    small = LogNormalMode(np.float64(3000.0), np.float64(4e-8), np.float64(1.3))
    large = WeibullMode(np.float64(3000.0), np.float64(2e-7), np.float64(6.0))

    fit = _synthetic([small, large]).fit(modes=2, families=(LogNormalMode, WeibullMode))

    assert isinstance(fit, MixtureFit)
    assert [type(mode) for mode in fit.modes] == [LogNormalMode, WeibullMode]
    np.testing.assert_allclose(fit.modes[0].params, small.params, rtol=1e-2)
    np.testing.assert_allclose(fit.modes[1].params, large.params, rtol=1e-2)
