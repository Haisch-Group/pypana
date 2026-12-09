"""Tests for pypana.plots.timeseries."""

import math
from datetime import timedelta

import numpy as np
import pytest
from data.strategies import populated_measurement, series_instrument_data
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from pypana.data.defs import Quantity
from pypana.data.instrument_data import InstrumentData
from pypana.data.measurement import Measurement
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.marks import Line
from pypana.plots.base.settings import Axis
from pypana.plots.timeseries.elements import TimeSeriesLine
from pypana.plots.timeseries.panel import TimeSeriesPanel

averages = st.integers(min_value=1, max_value=600).map(lambda s: timedelta(seconds=s))


def lines(data: InstrumentData, *elements: TimeSeriesLine) -> list[Line]:
    """The lines of a time series of all measurements."""
    plot = data.time_series(tuple(data.measurements), Quantity.NUMBER)

    for element in elements:
        plot += element

    return [m for m in plot.content().steps[0].marks[0][0] if isinstance(m, Line)]


@settings(max_examples=15)
@given(data=series_instrument_data())
def test_every_sample_by_default(data: InstrumentData) -> None:
    """One line per measurement with all its samples."""
    for line, m in zip(lines(data), data.measurements.values(), strict=True):
        series = m.series[Quantity.NUMBER]

        np.testing.assert_array_equal(line.x, series.timestamps)
        np.testing.assert_array_equal(line.y, series.values)
        assert line.label == f"Scan {m.scan_nr}"


@settings(max_examples=50)
@given(data=series_instrument_data(allow_nan=True), average=averages)
def test_average_is_the_mean_of_each_interval(
    data: InstrumentData, average: timedelta
) -> None:
    """Intervals start at the first sample; each point is the mean of its samples at the interval center."""
    step = np.timedelta64(average)

    for line, m in zip(
        lines(data, TimeSeriesLine(average=average)),
        data.measurements.values(),
        strict=True,
    ):
        series = m.series[Quantity.NUMBER]
        first, last = series.timestamps[0], series.timestamps[-1]
        count = math.floor((last - first) / step) + 1

        assert len(line.x) == count

        for k in range(count):
            inside = (series.timestamps >= first + k * step) & (
                series.timestamps < first + (k + 1) * step
            )
            samples = series.values[inside]
            samples = samples[~np.isnan(samples)]

            assert line.x[k] == first + k * step + step / 2

            if samples.size == 0:
                assert np.isnan(line.y[k])
            else:
                assert line.y[k] == pytest.approx(samples.mean())


@settings(max_examples=15)
@given(data=series_instrument_data(), average=averages)
def test_transform_comes_after_the_average(
    data: InstrumentData, average: timedelta
) -> None:
    """The transform sees the means, not the samples."""
    plot = data.time_series(tuple(data.measurements), Quantity.NUMBER, np.square)
    plot += TimeSeriesLine(average=average)
    squared = [m for m in plot.content().steps[0].marks[0][0] if isinstance(m, Line)]
    plain = lines(data, TimeSeriesLine(average=average))

    for a, b in zip(squared, plain, strict=True):
        np.testing.assert_allclose(a.y, np.square(b.y))


@settings(max_examples=5)
@given(m=populated_measurement(scan_nr=4))
def test_missing_series_raises(m: Measurement) -> None:
    """A measurement without the series raises."""
    with pytest.raises(ParticleAnalysisError, match="Measurement 4"):
        TimeSeriesPanel((m,), Quantity.NUMBER, None)


def test_no_measurement_raises() -> None:
    """A time series needs a measurement."""
    with pytest.raises(ParticleAnalysisError):
        TimeSeriesPanel((), Quantity.NUMBER, None)


@pytest.mark.parametrize("average", [timedelta(0), timedelta(seconds=-1), 5])
def test_average_must_be_a_positive_duration(average: object) -> None:
    """Averaging needs a positive duration."""
    with pytest.raises(ValidationError):
        TimeSeriesLine(average=average)  # type: ignore[arg-type]


@settings(max_examples=5)
@given(data=series_instrument_data(min_n=1, max_n=1))
def test_y_label_names_the_quantity(data: InstrumentData) -> None:
    """N with its unit, f(N) with a transform."""
    for transform, label in ((None, "N [1/cm³]"), (np.sqrt, "f(N)")):
        content = data.time_series((0,), Quantity.NUMBER, transform).content()
        y = next(
            s
            for s in content.steps[0].settings
            if isinstance(s, Axis) and s.which == "y"
        )

        assert y.label == label
