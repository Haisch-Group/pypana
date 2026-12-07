"""Tests for pypana.plots.base.renderer on hand built contents, independent of the plot types."""

import math
from datetime import datetime

import numpy as np
import plotly.graph_objects as go
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from numpy.typing import NDArray
from plotly.basedatatypes import BaseTraceType
from plotly.graph_objects import Figure

from plots.strategies import hex_colors
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.element import PlotSetting
from pypana.plots.base.marks import Bins, ColorBar, ColorMesh, Line, Mark, Stroke
from pypana.plots.base.renderer import PX_PER_UNIT, WEBGL_MIN_POINTS, PlotlyRenderer
from pypana.plots.base.scene import ParamSliderStepContent, PlotContent
from pypana.plots.base.settings import Axis, FigureSize
from pypana.plots.base.ticks import SIFormat
from pypana.plots.base.types import SizeUnit, YAxis

BLACK = Stroke("#000000")
GRAY = ColorBar(("#000000", "#ffffff"))
positive = st.floats(min_value=1e-9, max_value=1e9)


def render(marks: list[Mark], *settings_: PlotSetting) -> Figure:
    """The figure of one panel with the marks and settings."""
    step = ParamSliderStepContent("", settings_, ((tuple(marks),),))

    return PlotlyRenderer(PlotContent((step,))).render()


def traces(figure: Figure) -> list[BaseTraceType]:
    """The traces of the figure."""
    return [t for t in figure.select_traces() if isinstance(t, BaseTraceType)]


def only_trace(figure: Figure, trace_class: type[BaseTraceType]) -> BaseTraceType:
    """The only trace of the figure, which must be of the class."""
    (trace,) = traces(figure)

    assert type(trace) is trace_class

    return trace


def numbers(trace: BaseTraceType, name: str) -> NDArray[np.float64]:
    """A numeric property of the trace."""
    return np.asarray(trace[name], dtype=float)


def objects(trace: BaseTraceType, name: str) -> NDArray[np.object_]:
    """A property of the trace that holds texts or mixed values."""
    return np.asarray(trace[name], dtype=object)


def text(trace: BaseTraceType, name: str) -> str:
    """A text property of the trace."""
    return str(trace[name])


def line(n: int = 2, label: str | None = None, axis: YAxis = "y") -> Line:
    """A line of n points."""
    x = np.arange(n, dtype=float)

    return Line(x, x, BLACK, label, axis)


def mesh(values: np.ndarray, color_bar: ColorBar) -> ColorMesh:
    """Cells of the values on unit edges."""
    rows, cols = values.shape

    return ColorMesh(
        np.arange(cols + 1, dtype=float),
        np.arange(rows + 1, dtype=float),
        values,
        color_bar,
    )


def test_twin_axis_only_when_used() -> None:
    """A line on y2 creates the twin axis and is drawn on it."""
    plain = render([line()])
    twin = render([line(), line(axis="y2")])

    assert "yaxis2" not in plain.layout.to_plotly_json()
    assert text(traces(twin)[1], "yaxis") == "y2"


@settings(max_examples=25)
@given(low=positive, factor=st.floats(min_value=1.01, max_value=1e6))
def test_log_axis_range_in_log10(low: float, factor: float) -> None:
    """Plotly takes the range of a log axis as log10 of the limits."""
    figure = render([line()], Axis("x", scale="log", lim=(low, low * factor)))

    assert figure.layout.xaxis.range == pytest.approx(
        (math.log10(low), math.log10(low * factor))
    )


def test_date_axis_range_keeps_the_dates() -> None:
    """Date limits pass unchanged."""
    lim = (datetime(2026, 1, 1), datetime(2026, 1, 2))
    figure = render([line()], Axis("x", scale="date", lim=lim))

    assert tuple(figure.layout.xaxis.range) == lim


@settings(max_examples=10)
@given(values=st.lists(positive, min_size=1, max_size=5, unique=True))
def test_fixed_ticks_with_suffix_get_si_texts(values: list[float]) -> None:
    """Plotly drops the suffix of fixed ticks, so the texts are written out."""
    axis = Axis("x", tick_format="~s", tick_suffix="m", tick_values=tuple(values))
    figure = render([line()], axis)

    assert list(figure.layout.xaxis.ticktext) == [
        SIFormat.format(v, "m") for v in values
    ]


def test_date_ticks_with_suffix_raise() -> None:
    """Dates take no suffix."""
    axis = Axis("x", tick_suffix="m", tick_values=(datetime(2026, 1, 1),))

    with pytest.raises(NotImplementedError):
        render([line()], axis)


@settings(max_examples=10)
@given(labels=st.lists(st.sampled_from(["a", "b", "c", None]), max_size=8))
def test_each_label_shown_once(labels: list[str | None]) -> None:
    """Only the first trace of a label is in the legend."""
    figure = render([line(label=label) for label in labels])
    shown = [text(t, "name") for t in traces(figure) if bool(t["showlegend"])]

    assert shown == list(dict.fromkeys(label for label in labels if label))


@pytest.mark.parametrize(
    ("n", "trace_class"),
    [(WEBGL_MIN_POINTS, go.Scatter), (WEBGL_MIN_POINTS + 1, go.Scattergl)],
)
def test_long_lines_use_webgl(n: int, trace_class: type[BaseTraceType]) -> None:
    """Lines with more points than the threshold are drawn with WebGL."""
    only_trace(render([line(n)]), trace_class)


@settings(max_examples=10, deadline=10_000)
@given(counts=st.lists(st.integers(min_value=1, max_value=4), min_size=2, max_size=5))
def test_slider_shows_the_traces_of_one_step(counts: list[int]) -> None:
    """Each slider step makes exactly its own traces visible."""
    steps = tuple(
        ParamSliderStepContent(str(i), (), ((tuple(line() for _ in range(n)),),))
        for i, n in enumerate(counts)
    )
    figure = PlotlyRenderer(PlotContent(steps, "Key")).render()
    slider_steps = figure.layout.sliders[0].steps
    owners = np.repeat(np.arange(len(counts)), counts)

    assert len(traces(figure)) == sum(counts)
    assert [s.label for s in slider_steps] == [str(i) for i in range(len(counts))]

    for i, step in enumerate(slider_steps):
        assert list(step.args[0]["visible"]) == list(owners == i)


@settings(max_examples=25)
@given(
    values=st.lists(
        st.floats(min_value=-10, max_value=1e6) | st.just(np.nan),
        min_size=2,
        max_size=12,
    ),
    colors=st.lists(hex_colors, min_size=2, max_size=5).map(tuple),
)
def test_log_colors_are_log10_of_the_values(
    values: list[float], colors: tuple[str, ...]
) -> None:
    """Log colors draw log10, from the smallest positive value; 0 and below get the lowest color."""
    array = np.array(values).reshape(1, -1)
    positive_values = array[array > 0]

    if positive_values.size == 0:
        with pytest.raises(ParticleAnalysisError):
            render([mesh(array, ColorBar(colors, "log"))])
        return

    low, high = positive_values.min(), positive_values.max()
    trace = only_trace(render([mesh(array, ColorBar(colors, "log"))]), go.Heatmap)
    z = numbers(trace, "z")
    color_scale = objects(trace, "colorscale")

    np.testing.assert_allclose(z, np.log10(np.maximum(array, low)))
    assert np.array_equal(np.isnan(z), np.isnan(array))
    assert numbers(trace, "zmin") == pytest.approx(math.log10(low))
    assert numbers(trace, "zmax") == pytest.approx(math.log10(high))
    assert color_scale[0][1] == colors[0]
    assert color_scale[-1][1] == colors[-1]


@settings(max_examples=10)
@given(
    values=st.lists(st.floats(min_value=-1e6, max_value=1e6), min_size=2, max_size=8)
)
def test_linear_colors_are_the_values(values: list[float]) -> None:
    """Linear colors draw the values within the limits."""
    array = np.array(values).reshape(1, -1)
    color_bar = ColorBar(GRAY.colors, lim=(-1, 1))
    trace = only_trace(render([mesh(array, color_bar)]), go.Heatmap)

    np.testing.assert_array_equal(numbers(trace, "z"), array)
    assert numbers(trace, "zmin") == -1
    assert numbers(trace, "zmax") == 1


def test_column_labels_replace_the_hover_x() -> None:
    """Labeled columns show their label in the hover."""
    labeled = ColorMesh(
        np.arange(4.0), np.arange(3.0), np.ones((2, 3)), GRAY, ("a", "b", "c")
    )
    trace = only_trace(render([labeled]), go.Heatmap)

    assert "%{customdata[1]}" in text(trace, "hovertemplate")
    assert list(objects(trace, "customdata")[0, :, 1]) == ["a", "b", "c"]


@settings(max_examples=10)
@given(values=st.lists(st.floats(min_value=0, max_value=1e6), min_size=1, max_size=8))
def test_bins_close_at_a_tenth_of_the_smallest_value_on_a_log_axis(
    values: list[float],
) -> None:
    """On a log y axis without limits the bins close at a tenth of the smallest positive value."""
    array = np.array(values)
    edges = np.arange(array.size + 1, dtype=float)
    positive_values = array[array > 0]
    assume(positive_values.size > 0)
    figure = render([Bins(edges, array, stroke=BLACK)], Axis("y", scale="log"))

    bottom = numbers(traces(figure)[0], "y")[0]

    assert bottom == pytest.approx(positive_values.min() / 10)


@pytest.mark.parametrize("unit", ["px", "cm", "in"])
def test_figure_size_in_pixels(unit: SizeUnit) -> None:
    """Sizes are converted at 96 pixels per inch."""
    figure = render([line()], FigureSize(40, 30, unit=unit))

    assert figure.layout.width == pytest.approx(40 * PX_PER_UNIT[unit])
    assert figure.layout.height == pytest.approx(30 * PX_PER_UNIT[unit])
