"""The data of the time series panel."""

from dataclasses import dataclass
from datetime import timedelta

import numpy as np

from pypana.data.defs import DateTime64Array, FloatArray, Quantity
from pypana.data.measurement import Measurement
from pypana.data.time_series import TimeSeries
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.types import ValueFunction


@dataclass(frozen=True)
class TimeSeriesPanel:
    """The measurements of the time series, in order of time."""

    measurements: tuple[Measurement, ...]
    quantity: Quantity
    transform: ValueFunction | None  # of the values

    def __post_init__(self) -> None:
        """Ensures that all measurements hold a series of the quantity.

        Raises:
            ParticleAnalysisError: If there is no measurement, or one lacks the series.
        """
        if not self.measurements:
            raise ParticleAnalysisError("A time series needs at least one measurement.")

        for m in self.measurements:
            if self.quantity not in m.series:
                raise ParticleAnalysisError(
                    f"Measurement {m.scan_nr} has no {self.quantity.name.lower()} time series."
                )

    def samples(
        self, measurement: Measurement, average: timedelta | None
    ) -> tuple[DateTime64Array, FloatArray]:
        """The times and values of the measurement, averaged first if wanted, then transformed."""
        series = measurement.series[self.quantity]

        if average is None:
            times, values = series.timestamps, series.values
        else:
            times, values = self._average(series, average)

        if self.transform is None:
            return times, values

        return times, self.transform(values)

    @staticmethod
    def _average(
        series: TimeSeries, interval: timedelta
    ) -> tuple[DateTime64Array, FloatArray]:
        """The mean of each interval from the first sample, at its center; NaN where an interval has no value."""
        step = np.timedelta64(interval)
        index = (series.timestamps - series.timestamps[0]) // step
        count = int(index[-1]) + 1
        valid = ~np.isnan(series.values)
        sums = np.bincount(index[valid], weights=series.values[valid], minlength=count)
        counts = np.bincount(index[valid], minlength=count)
        means = np.divide(sums, counts, out=np.full(count, np.nan), where=counts > 0)
        centers = series.timestamps[0] + np.arange(count) * step + step / 2

        return centers, means
