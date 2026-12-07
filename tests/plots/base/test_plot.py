"""Tests for pypana.plots.base.plot, on a plot whose panels are its keys."""

from collections.abc import Iterable

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from plots.strategies import color_cycles, selections
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.colors import Auto, ColorCycle
from pypana.plots.base.element import PanelDrawing, validated_dataclass
from pypana.plots.base.marks import Line, Mark, Stroke
from pypana.plots.base.param import ParamSlider, Selection
from pypana.plots.base.plot import Plot, PlotElement
from pypana.plots.base.scene import PlotContent
from pypana.plots.base.settings import Axis, Title

KEYS = list(range(8))
INVALID_KEYS = [100, 101]


@validated_dataclass
class KeyLines(PanelDrawing[tuple[int, ...]]):
    """A horizontal line at the height of each key, colored by key."""

    colors: tuple[str, ...] = ColorCycle.PLOTLY
    prefix: str = ""  # of the labels and color keys

    def draw(self, panel: tuple[int, ...]) -> Iterable[Mark]:
        """One line per key."""
        for key in panel:
            label = f"{self.prefix}{key}"
            stroke = Stroke(Auto(self.colors, label))

            yield Line(np.array([0.0, 1.0]), np.full(2, float(key)), stroke, label)


class KeyPlot(Plot[tuple[int, ...]]):
    """Panels that are their keys; keys below 100 are valid."""

    def panel(self, row: int, col: int, items: tuple[int, ...]) -> tuple[int, ...]:
        """The keys."""
        return items

    def is_valid(self, item: int) -> bool:
        """Whether the key is below 100."""
        return item < INVALID_KEYS[0]

    def defaults(self) -> tuple[PlotElement[tuple[int, ...]], ...]:
        """A label and a scale for x."""
        return (Axis("x", label="Default", scale="log"),)


def lines(content: PlotContent) -> list[Line]:
    """All lines of all steps and panels."""
    return [
        mark
        for step in content.steps
        for row in step.marks
        for panel in row
        for mark in panel
        if isinstance(mark, Line)
    ]


@settings(max_examples=10)
@given(selection=selections(KEYS))
def test_add_leaves_the_plot_unchanged(selection: Selection) -> None:
    """+ returns a new plot, the original keeps its elements."""
    plot = KeyPlot(selection) + KeyLines()
    extended = plot + Title("Title")

    assert not any(isinstance(s, Title) for s in plot.content().steps[0].settings)
    assert any(isinstance(s, Title) for s in extended.content().steps[0].settings)


@settings(max_examples=10)
@given(label=st.text(min_size=1, max_size=10), title=st.text(max_size=10))
def test_same_key_replaces_and_takes_unset_fields_from_the_default(
    label: str, title: str
) -> None:
    """A later Axis x replaces the default one but keeps its unset scale; a later Title wins."""
    plot = KeyPlot(0) + Axis("x", label=label) + Title("first") + Title(title)
    settings_ = plot.content().steps[0].settings
    axes = [s for s in settings_ if isinstance(s, Axis)]
    titles = [s for s in settings_ if isinstance(s, Title)]

    assert axes == [Axis("x", label=label, scale="log")]
    assert titles == [Title(title)]


@settings(max_examples=10)
@given(selection=selections(KEYS))
def test_unkeyed_drawings_stack(selection: Selection) -> None:
    """Two drawings without a key both draw."""
    once = lines((KeyPlot(selection) + KeyLines()).content())
    twice = lines((KeyPlot(selection) + KeyLines() + KeyLines()).content())

    assert len(twice) == 2 * len(once)


@settings(max_examples=25)
@given(selection=selections(KEYS, slider=True), colors=color_cycles)
def test_a_key_keeps_its_color_in_every_panel_and_step(
    selection: Selection, colors: tuple[str, ...]
) -> None:
    """Colors follow the order of first appearance and repeat after the cycle."""
    content = (KeyPlot(selection) + KeyLines(colors)).content()
    order: dict[str, int] = {}

    for line in lines(content):
        index = order.setdefault(str(line.label), len(order))

        assert line.stroke.color == colors[index % len(colors)]


@settings(max_examples=10)
@given(selection=selections(KEYS), colors=color_cycles)
def test_each_drawing_has_its_own_color_order(
    selection: Selection, colors: tuple[str, ...]
) -> None:
    """The first key of every drawing gets the first color."""
    plot = KeyPlot(selection) + KeyLines(colors, "a") + KeyLines(colors, "b")
    first_lines: dict[str, Line] = {}

    for line in lines(plot.content()):
        first_lines.setdefault(str(line.label)[0], line)

    assert [line.stroke.color for line in first_lines.values()] == [colors[0]] * 2


@settings(max_examples=25)
@given(selection=selections(KEYS, slider=True, invalid_keys=INVALID_KEYS))
def test_slider_skips_invalid_values(selection: Selection) -> None:
    """One step per valid slider value, in the order of the slider."""
    assert isinstance(selection, list)
    slider = next(
        i
        for row in selection
        for content in row
        if isinstance(content, tuple)
        for i in content
        if isinstance(i, ParamSlider)
    )
    content = (KeyPlot(selection) + KeyLines()).content()

    assert [s.label for s in content.steps] == [
        str(v) for v in slider.values if v not in INVALID_KEYS
    ]
    assert content.slider_name == "Key"


def test_slider_without_valid_values_raises() -> None:
    """A slider that can show nothing raises."""
    with pytest.raises(ParticleAnalysisError):
        KeyPlot(ParamSlider(INVALID_KEYS)).content()


@settings(max_examples=10)
@given(values=st.lists(st.sampled_from(KEYS), min_size=1, max_size=5, unique=True))
def test_texts_are_formatted_with_the_slider_value(values: list[int]) -> None:
    """Each step formats the texts of the elements with its value."""
    plot = KeyPlot(ParamSlider(values)) + Title("Key {}") + Axis("y", label="{}")

    for value, step in zip(values, plot.content().steps, strict=True):
        assert Title(f"Key {value}") in step.settings
        assert Axis("y", label=str(value)) in step.settings
