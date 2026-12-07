"""Tests for pypana.plots.heatmap."""

import numpy as np
import pytest
from data.strategies import instrument_data, populated_measurement, series_measurement
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from pypana.data.defs import DataType
from pypana.data.instrument_data import InstrumentData
from pypana.data.measurement import Measurement
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.marks import ColorMesh
from pypana.plots.base.settings import Axis
from pypana.plots.heatmap.elements import Heatmap
from pypana.plots.heatmap.panel import (
    PAUSE_FACTOR,
    SINGLE_COLUMN_WIDTH,
    HeatmapCells,
    HeatmapPanel,
)

DATA_TYPE = DataType.parse("dN/dlogdp")


def cells(data: InstrumentData) -> HeatmapCells:
    """The cells of all measurements."""
    return HeatmapPanel(tuple(data.measurements.values()), DATA_TYPE, None).cells()


@settings(max_examples=50)
@given(data=instrument_data(min_n=1, max_n=8, shared_axis=True))
def test_columns_follow_the_starts(data: InstrumentData) -> None:
    """Each measurement has a column from its start; one more edge than columns."""
    result = cells(data)
    starts = [m.time for m in data.measurements.values()]
    filled = [i for i, start in enumerate(result.starts) if start is not None]

    assert len(result.time_edges) == len(result.starts) + 1
    assert result.values.shape == (data[0].n_bins, len(result.starts))
    assert np.all(np.diff(result.time_edges) > np.timedelta64(0, "ms"))
    assert [result.starts[i] for i in filled] == starts
    assert [result.time_edges[i] for i in filled] == [
        np.datetime64(s, "ms") for s in starts
    ]

    for i, m in zip(filled, data.measurements.values(), strict=True):
        np.testing.assert_array_equal(result.values[:, i], m[DATA_TYPE])


@settings(max_examples=50)
@given(data=instrument_data(min_n=2, max_n=8, shared_axis=True))
def test_pauses_are_empty_columns(data: InstrumentData) -> None:
    """An interval longer than twice the median adds one empty column after its measurement."""
    result = cells(data)
    starts = np.array([m.time for m in data.measurements.values()], "datetime64[ms]")
    intervals = np.diff(starts)
    pauses = intervals > PAUSE_FACTOR * np.median(intervals)
    empty = [i for i, start in enumerate(result.starts) if start is None]

    assert len(empty) == np.count_nonzero(pauses)
    assert np.all(np.isnan(result.values[:, empty]))
    assert all(result.starts[i - 1] is not None for i in empty)


@settings(max_examples=10)
@given(data=instrument_data(n=1))
def test_single_measurement_column_and_tick(data: InstrumentData) -> None:
    """One measurement is one column of fixed width, with one tick at its start."""
    result = cells(data)
    start = np.datetime64(data[0].time, "ms")
    settings_ = data.heatmap((0,), DATA_TYPE).content().steps[0].settings
    x = next(s for s in settings_ if isinstance(s, Axis) and s.which == "x")

    assert list(result.time_edges) == [start, start + SINGLE_COLUMN_WIDTH]
    assert x.tick_values == (data[0].time,)


@settings(max_examples=10)
@given(data=instrument_data(min_n=2, max_n=5, shared_axis=True))
def test_keys_are_shown_in_order_of_time(data: InstrumentData) -> None:
    """The order of the keys does not matter."""
    keys = tuple(data.measurements)
    forward = data.heatmap(keys, DATA_TYPE).content().steps[0].marks[0][0][0]
    backward = data.heatmap(keys[::-1], DATA_TYPE).content().steps[0].marks[0][0][0]

    assert isinstance(forward, ColorMesh)
    assert isinstance(backward, ColorMesh)
    np.testing.assert_array_equal(forward.x_edges, backward.x_edges)
    np.testing.assert_array_equal(forward.values, backward.values)


@settings(max_examples=10)
@given(data=instrument_data(min_n=1, max_n=5, shared_axis=True))
def test_hover_shows_the_start_of_each_column(data: InstrumentData) -> None:
    """Each column is labeled with its start, pauses with nothing."""
    mesh = data.heatmap(tuple(data.measurements), DATA_TYPE).content().steps[0]
    (mark,) = mesh.marks[0][0]
    result = cells(data)

    assert isinstance(mark, ColorMesh)
    assert mark.column_labels == tuple(
        "" if s is None else f"{s:%Y-%m-%d %H:%M:%S}" for s in result.starts
    )


@settings(max_examples=10)
@given(first=populated_measurement(scan_nr=1), second=populated_measurement(scan_nr=2))
def test_other_bins_raise(first: Measurement, second: Measurement) -> None:
    """All measurements need the bins of the first."""
    assume(not np.array_equal(first.bin_boundaries, second.bin_boundaries))

    with pytest.raises(ParticleAnalysisError, match="Measurement 2"):
        HeatmapPanel((first, second), DATA_TYPE, None)


@settings(max_examples=5)
@given(m=series_measurement(scan_nr=3))
def test_missing_quantity_raises(m: Measurement) -> None:
    """A measurement without the distribution raises."""
    with pytest.raises(ParticleAnalysisError, match="Measurement 3"):
        HeatmapPanel((m,), DATA_TYPE, None)


def test_no_measurement_raises() -> None:
    """A heatmap needs a measurement."""
    with pytest.raises(ParticleAnalysisError):
        HeatmapPanel((), DATA_TYPE, None)


@settings(max_examples=25)
@given(
    low=st.floats(min_value=-1e6, max_value=1e6),
    high=st.floats(min_value=-1e6, max_value=1e6),
)
def test_color_lim(low: float, high: float) -> None:
    """Color limits must be ordered, and positive on a log scale."""
    if low >= high:
        with pytest.raises(ValidationError):
            Heatmap(scale="linear", lim=(low, high))
    elif low <= 0:
        assert Heatmap(scale="linear", lim=(low, high)).lim == (low, high)

        with pytest.raises(ValidationError):
            Heatmap(scale="log", lim=(low, high))
    else:
        assert Heatmap(scale="log", lim=(low, high)).lim == (low, high)


def test_single_color_is_no_scale() -> None:
    """A color scale needs two colors."""
    with pytest.raises(ValidationError):
        Heatmap(colors=("#000000",))


@settings(max_examples=5)
@given(
    series=series_measurement(scan_nr=1),
    sizes=populated_measurement(scan_nr=2, diameter_type="optical"),
)
def test_entry_point_names_the_measurement_and_its_diameter(
    series: Measurement, sizes: Measurement
) -> None:
    """A time series raises with its name; the label follows the selected measurement."""
    data = InstrumentData(measurements={0: series, 1: sizes})
    settings_ = data.heatmap((1,), DATA_TYPE).content().steps[0].settings
    y = next(s for s in settings_ if isinstance(s, Axis) and s.which == "y")

    assert y.label == "Optical Diameter"

    with pytest.raises(ParticleAnalysisError, match="Measurement 1"):
        data.heatmap((0, 1), DATA_TYPE).content()
