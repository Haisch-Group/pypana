"""Tests for the histogram plots of pypana.plots.histograms."""

import math

import numpy as np
import pytest
from analysis.strategies import lognormal_modes
from data.strategies import instrument_data, populated_measurement, series_measurement
from hypothesis import given, settings
from hypothesis import strategies as st

from pypana.analysis.distribution import LogNormalMode
from pypana.data.defs import DataType
from pypana.data.instrument_data import InstrumentData
from pypana.data.measurement import Measurement
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.marks import Bins, Line, VBand, VLine
from pypana.plots.base.param import ParamSlider
from pypana.plots.base.scene import PlotContent
from pypana.plots.base.settings import Axis
from pypana.plots.histograms.elements import (
    HighlightPlot,
    Histogram,
    LinePlot,
    Quantiles,
)

DATA_TYPE = DataType.parse("dN/dlogdp")
levels = st.lists(
    st.floats(min_value=0.01, max_value=0.99), min_size=1, max_size=5
).map(lambda v: tuple(sorted(v)))


def panel_marks(content: PlotContent) -> tuple:
    """The marks of the only panel of the only step."""
    return content.steps[0].marks[0][0]


@settings(max_examples=15)
@given(data=instrument_data(min_n=1, max_n=5))
def test_histogram_draws_the_bins_of_each_measurement(data: InstrumentData) -> None:
    """One Bins per measurement with its edges, values and scan label."""
    keys = tuple(data.measurements)
    bins = panel_marks(data.histogram(keys, DATA_TYPE).content())

    assert len(bins) == len(keys)

    for mark, key in zip(bins, keys, strict=True):
        m = data[key]

        assert isinstance(mark, Bins)
        np.testing.assert_array_equal(mark.edges, m.bin_boundaries)
        np.testing.assert_array_equal(mark.values, m[DATA_TYPE])
        assert mark.label == f"Scan {m.scan_nr}"


@pytest.mark.parametrize(
    ("style", "fill", "stroke"),
    [("bar", True, False), ("stairs", False, True), ("both", True, True)],
)
@settings(max_examples=3)
@given(data=instrument_data(n=1))
def test_histogram_styles(
    data: InstrumentData, style: str, fill: bool, stroke: bool
) -> None:
    """Bars are a fill, stairs a stroke, both are both."""
    plot = data.histogram(0, DATA_TYPE) + Histogram(style=style)  # type: ignore[arg-type]
    (bins,) = panel_marks(plot.content())

    assert (bins.fill is not None) == fill
    assert (bins.stroke is not None) == stroke


@settings(max_examples=15)
@given(data=instrument_data(n=2, nonzero_total=True))
def test_relative_transform_divides_by_the_total(data: InstrumentData) -> None:
    """Relative bins times the total are the values, and the label says so."""
    content = data.histogram((0, 1), DATA_TYPE, "relative").content()

    for bins, m in zip(panel_marks(content), data.measurements.values(), strict=True):
        np.testing.assert_allclose(bins.values * m.total, m[DATA_TYPE])

    assert Axis("y", label="dN/dlogdp / N", from_zero=True) in content.steps[0].settings


@settings(max_examples=15)
@given(data=instrument_data(n=1, nonzero_total=True))
def test_cdf_rises_to_one_on_the_twin_axis(data: InstrumentData) -> None:
    """The cdf starts at 0, never falls and ends at 1, on y2."""
    plot = data.histogram(0, DATA_TYPE) + LinePlot("cdf")
    line = panel_marks(plot.content())[-1]

    assert isinstance(line, Line)
    assert line.axis == "y2"
    assert line.y[0] == 0
    assert line.y[-1] == pytest.approx(1)
    assert np.all(np.diff(line.y) >= 0)


@settings(max_examples=15)
@given(data=instrument_data(n=1), mode=lognormal_modes())
def test_given_fit_is_drawn_as_density(
    data: InstrumentData, mode: LogNormalMode
) -> None:
    """A fit is drawn in the data type: dN/dlogdp is total · ln 10 · d · pdf."""
    plot = data.histogram(0, DATA_TYPE) + LinePlot(mode)
    line = panel_marks(plot.content())[-1]

    np.testing.assert_allclose(
        line.y, mode.total * math.log(10) * line.x * mode.pdf(line.x)
    )


@pytest.mark.parametrize("source", ["fit_pdf", "fit_cdf"])
@settings(max_examples=3)
@given(data=instrument_data(n=1))
def test_fit_sources_without_fit_raise(data: InstrumentData, source: str) -> None:
    """The fit of a measurement that was not fitted raises."""
    plot = data.histogram(0, DATA_TYPE) + LinePlot(source)  # type: ignore[arg-type]

    with pytest.raises(ParticleAnalysisError):
        plot.content()


@settings(max_examples=15)
@given(
    data=instrument_data(n=1, nonzero_total=True, min_bins=2),
    low=st.floats(min_value=0.01, max_value=0.49),
    high=st.floats(min_value=0.51, max_value=0.99),
)
def test_highlight_band_holds_its_median(
    data: InstrumentData, low: float, high: float
) -> None:
    """The band between two data quantiles around 0.5 holds the median tick."""
    plot = data.histogram(0, DATA_TYPE) + HighlightPlot("data", (low, high))
    band, tick = panel_marks(plot.content())[-2:]

    assert isinstance(band, VBand)
    assert isinstance(tick, VLine)
    assert band.x0 <= tick.x <= band.x1


@settings(max_examples=15)
@given(data=instrument_data(n=1, nonzero_total=True), quantiles=levels)
def test_quantiles_draw_one_ordered_line_each(
    data: InstrumentData, quantiles: tuple[float, ...]
) -> None:
    """One vertical line per level, in the order of the levels."""
    plot = data.histogram(0, DATA_TYPE) + Quantiles(quantiles, "data")
    vlines = [m for m in panel_marks(plot.content()) if isinstance(m, VLine)]

    assert len(vlines) == len(quantiles)
    assert all(a.x <= b.x for a, b in zip(vlines, vlines[1:], strict=False))


@settings(max_examples=10)
@given(data=instrument_data(min_n=1, max_n=4))
def test_slider_shows_only_existing_keys(data: InstrumentData) -> None:
    """Keys without a measurement are no slider steps."""
    keys = list(data.measurements)
    plot = data.histogram(ParamSlider([*keys, len(keys) + 10]), DATA_TYPE)

    assert [s.label for s in plot.content().steps] == [str(k) for k in keys]


@settings(max_examples=5)
@given(data=instrument_data(n=1))
def test_default_axes(data: InstrumentData) -> None:
    """The x axis names the diameter type, y the data type with its unit."""
    settings_ = data.histogram(0, DATA_TYPE).content().steps[0].settings
    axes = {s.which: s for s in settings_ if isinstance(s, Axis)}

    assert axes["x"].label == "Mobility Diameter"
    assert axes["y"].label == "dN/dlogdp [1/cm³]"


@settings(max_examples=5)
@given(
    series=series_measurement(scan_nr=1),
    sizes=populated_measurement(scan_nr=2, diameter_type="optical"),
)
def test_selected_measurement_names_the_diameter_and_errors(
    series: Measurement, sizes: Measurement
) -> None:
    """The label follows the first selected measurement, a slider skips invalid ones, a time series raises with its name."""
    data = InstrumentData(measurements={0: series, 1: sizes})

    for selection in (1, ParamSlider((0, 1))):
        settings_ = data.histogram(selection, DATA_TYPE).content().steps[0].settings
        x = next(s for s in settings_ if isinstance(s, Axis) and s.which == "x")

        assert x.label == "Optical Diameter"

    with pytest.raises(ParticleAnalysisError, match="Measurement 1"):
        data.histogram((0, 1), DATA_TYPE).content()
