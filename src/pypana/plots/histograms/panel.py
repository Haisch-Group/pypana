"""The data of one histogram panel."""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from pypana.analysis.distribution.fit import Fit
from pypana.data.defs import DataType, FloatArray
from pypana.data.measurement import Measurement
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.transform import ValueTransform
from pypana.plots.base.types import Transform


@dataclass(frozen=True)
class HistogramPanel:
    """The measurements of one panel; panel level elements read the first."""

    measurements: tuple[Measurement, ...]
    data_type: DataType
    transform: Transform | None  # of the histogram values

    @property
    def first(self) -> Measurement:
        """The measurement panel level elements read."""
        return self.measurements[0]

    @property
    def fit(self) -> Fit:
        """The fit of the first measurement.

        Raises:
            ParticleAnalysisError: If it has no fit.
        """
        distribution = self.first.distributions.get(self.data_type.quantity)

        if distribution is None or distribution.distribution_fit is None:
            raise ParticleAnalysisError(
                f"Measurement {self.first.scan_nr} has no fit. Call fit() before plotting it."
            )

        return distribution.distribution_fit

    @property
    def cdf(self) -> tuple[FloatArray, FloatArray]:
        """The bin edges of the first measurement and its cumulative fraction at them."""
        values = self.first[DataType.parse(self.data_type.quantity)]
        cumulative = np.concatenate(([0.0], np.nancumsum(values)))

        return self.first.bin_boundaries, cumulative / cumulative[-1]

    def data_quantiles(self, levels: Sequence[float]) -> FloatArray:
        """The diameters where the cdf of the first measurement reaches the levels."""
        edges, cdf = self.cdf

        return 10 ** np.interp(levels, cdf, np.log10(edges))

    def values(self, measurement: Measurement) -> FloatArray:
        """The histogram values of the measurement."""
        transform = ValueTransform(self.transform, self.data_type)

        return transform.apply(measurement[self.data_type], measurement)
