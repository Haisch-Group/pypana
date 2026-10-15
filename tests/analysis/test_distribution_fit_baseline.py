from pathlib import Path

import numpy as np
import pytest
from readers.defs import TSIAPS3321_FILE1, TSISMPS3938_ROW_TAB

from pypana.analysis.distribution import DistributionFit
from pypana.data.defs import Quantity
from pypana.data.size_distribution import SizeDistribution
from pypana.readers.base_instrument_reader import BaseInstrumentReader
from pypana.readers.tsi.tsi_aps3321 import TSIAPS3321InstrumentReader
from pypana.readers.tsi.tsi_smps3938 import TSISMPS3938InstrumentReader

RTOL = 1e-3


def _distribution(
    reader: type[BaseInstrumentReader], path: Path, scan: int
) -> SizeDistribution:
    return reader(path).read().measurements[scan].distributions[Quantity.NUMBER]


def _fit(distribution: SizeDistribution, n_modes: int) -> DistributionFit:
    return distribution.fit(modes=n_modes)


@pytest.mark.parametrize(
    ("reader", "path", "scan", "n_modes", "diameters", "cdf", "pdf", "total"),
    [
        pytest.param(
            TSISMPS3938InstrumentReader,
            TSISMPS3938_ROW_TAB,
            13,
            1,
            [4.37e-08, 4.61e-08, 4.78e-08, 4.96e-08, 5.26e-08],
            [437.732, 1624.08, 2997.39, 4585.26, 6504.77],
            [
                293988000000.0,
                699498000000.0,
                884325000000.0,
                837489000000.0,
                417264000000.0,
            ],
            7400.42,
            id="smps_mode",
        ),
        pytest.param(
            TSISMPS3938InstrumentReader,
            TSISMPS3938_ROW_TAB,
            6,
            2,
            [3.48e-08, 4.82e-08, 5.23e-08, 5.55e-08, 6e-08],
            [53.2455, 164.223, 269.148, 391.176, 528.72],
            [11948500000.0, 15194100000.0, 35218300000.0, 38163500000.0, 20937700000.0],
            599.218,
            id="smps_mixture_2",
        ),
        pytest.param(
            TSIAPS3321InstrumentReader,
            TSIAPS3321_FILE1,
            9,
            1,
            [9.7e-07, 1.1e-06, 1.19e-06, 1.27e-06, 1.42e-06],
            [86.578, 540.698, 1150.06, 1759.59, 2613.75],
            [1590830000.0, 5612000000.0, 7586000000.0, 7333640000.0, 3807380000.0],
            3055.16,
            id="aps_mode",
        ),
        pytest.param(
            TSIAPS3321InstrumentReader,
            TSIAPS3321_FILE1,
            17,
            2,
            [5.7e-07, 7e-07, 7.78e-07, 8.54e-07, 9.62e-07],
            [315.964, 874.299, 1529.74, 2267.23, 3076.33],
            [2485230000.0, 6856460000.0, 9579920000.0, 9299040000.0, 5403750000.0],
            3625.95,
            id="aps_mixture_2",
        ),
    ],
)
def test_lognormal_fit_matches_baseline(
    reader: type[BaseInstrumentReader],
    path: Path,
    scan: int,
    n_modes: int,
    diameters: list[float],
    cdf: list[float],
    pdf: list[float],
    total: float,
) -> None:
    """The total, and the cdf and pdf scaled by it, equal the values from before the refactor."""
    fit = _fit(_distribution(reader, path, scan), n_modes)
    area = float(fit.cdf(np.inf))
    x = np.array(diameters)

    np.testing.assert_allclose(fit.total, total, rtol=RTOL)
    np.testing.assert_allclose(total * fit.cdf(x) / area, cdf, rtol=RTOL)
    np.testing.assert_allclose(total * fit.pdf(x) / area, pdf, rtol=RTOL)
