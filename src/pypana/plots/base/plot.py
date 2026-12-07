"""The plot: a grid of panels, computed only when shown, saved or rendered."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from copy import copy
from dataclasses import fields, replace
from pathlib import Path
from typing import Any, Self

from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.colors import Color
from pypana.plots.base.element import Element, PanelDrawing, PlotSetting
from pypana.plots.base.marks import (
    Bins,
    ColorMesh,
    Fill,
    Line,
    Mark,
    Points,
    Stroke,
    VBand,
    VLine,
)
from pypana.plots.base.param import (
    Item,
    Panels,
    Selection,
    find_param_from_slider,
    to_panels,
)
from pypana.plots.base.renderer import Figure, PlotlyRenderer
from pypana.plots.base.scene import ParamSliderStepContent, PlotContent
from pypana.utils.debug import Debuggable

type PlotElement[P] = PlotSetting | PanelDrawing[P]
"""What a plot with panel type P accepts."""

type ColorOrders = dict[int, dict[str, int]]
"""Per drawing, the color index of each key, in order of first appearance."""


class Plot[P](ABC, Debuggable):
    """A grid of panels, computed only when shown, saved or rendered.

    Type Parameters:
        P: The panel type, e.g. HistogramPanel.
    """

    _panels: Panels
    """The items of each panel, row major."""

    _elements: tuple[PlotElement[P], ...]
    """The added elements, in order."""

    def __init__(self, selection: Selection) -> None:
        """A plot of the selected items.

        Args:
            selection: The items of each panel.
        """
        self._panels = to_panels(selection)
        self._elements = ()

    @abstractmethod
    def panel(self, row: int, col: int, items: tuple[int, ...]) -> P:
        """The panel at a position, showing the items."""

    @abstractmethod
    def is_valid(self, item: int) -> bool:
        """Whether a slider value can be shown."""

    def defaults(self) -> tuple[PlotElement[P], ...]:
        """The elements every plot of this type starts with."""
        return ()

    def __add__(self, other: PlotElement[P] | tuple[PlotElement[P], ...]) -> Self:
        """This plot with more elements."""
        plot = copy(self)
        plot._elements = (
            *self._elements,
            *(other if isinstance(other, tuple) else (other,)),
        )

        return plot

    def content(self) -> PlotContent:
        """Everything to draw, one step per valid slider value."""
        elements = _resolve_elements(self.defaults(), self._elements)
        slider = find_param_from_slider(self._panels)
        orders: ColorOrders = {}

        if slider is None:
            return PlotContent((self._build_step(elements, None, orders),))

        steps = tuple(
            self._build_step(elements, v, orders)
            for v in slider.values
            if self.is_valid(v)
        )

        if not steps:
            raise ParticleAnalysisError("No value of the slider can be shown.")

        return PlotContent(steps, slider.name)

    def render(self) -> Figure:
        """The plotly figure."""
        return PlotlyRenderer(self.content()).render()

    def show(self) -> None:
        """Shows the plot."""
        self.render().show()

    def save(self, path: str | Path) -> None:
        """Saves the plot as .html, or as an image like .pdf or .png."""
        path = Path(path)

        if path.suffix == ".html":
            self.render().write_html(path)
        else:
            self.render().write_image(path)

    def _repr_mimebundle_(
        self, include: Iterable[str] | None = None, exclude: Iterable[str] | None = None
    ) -> dict[str, Any]:
        """Shows the plot in notebooks."""
        bundle: dict[str, Any] = self.render()._repr_mimebundle_(include, exclude)

        return bundle

    def _build_step(
        self,
        elements: tuple[PlotElement[P], ...],
        value: int | None,
        orders: ColorOrders,
    ) -> ParamSliderStepContent:
        """The content of one slider value, or the only step without slider."""
        if value is not None:
            elements = tuple(_format_texts(e, value) for e in elements)

        drawings = [e for e in elements if isinstance(e, PanelDrawing)]
        marks = tuple(
            tuple(
                self._draw_panel(drawings, r, c, _bind_step_value(items, value), orders)
                for c, items in enumerate(row)
            )
            for r, row in enumerate(self._panels)
        )
        settings = tuple(e for e in elements if isinstance(e, PlotSetting))
        label = "" if value is None else str(value)

        return ParamSliderStepContent(label, settings, marks)

    def _draw_panel(
        self,
        drawings: list[PanelDrawing[P]],
        row: int,
        col: int,
        items: tuple[int, ...],
        orders: ColorOrders,
    ) -> tuple[Mark, ...]:
        """The marks of all drawings in one panel, with their colors assigned."""
        panel = self.panel(row, col, items)

        return tuple(
            _assign_mark_colors(mark, orders.setdefault(index, {}))
            for index, drawing in enumerate(drawings)
            for mark in drawing.draw(panel)
        )


def _resolve_elements[E: Element](
    defaults: tuple[E, ...], added: tuple[E, ...]
) -> tuple[E, ...]:
    """Per key the last element, its unset fields taken from the default; unkeyed ones stack."""
    by_key = {e.key: e for e in defaults if e.key is not None}
    resolved: dict[object, E] = {}

    for e in (*defaults, *added):
        resolved[object() if e.key is None else e.key] = e

    return tuple(
        _fill_unset_from_default(e, by_key[e.key]) if e.key in by_key else e
        for e in resolved.values()
    )


def _fill_unset_from_default[E: Element](element: E, default: E) -> E:
    """The element with its unset fields taken from the default.

    Used for each added element whose key matches an element of Plot.defaults(),
    e.g. Axis("x"), Axis("y"), Axis("y2") and Histogram of HistogramMatrix.
    """
    unset = [f.name for f in fields(element) if getattr(element, f.name) is None]

    return replace(element, **{name: getattr(default, name) for name in unset})


def _format_texts[E: Element](element: E, value: int) -> E:
    """The element with each text formatted with the slider value."""
    texts = {f.name: getattr(element, f.name) for f in fields(element)}

    return replace(
        element, **{k: v.format(value) for k, v in texts.items() if isinstance(v, str)}
    )


def _bind_step_value(items: tuple[Item, ...], value: int | None) -> tuple[int, ...]:
    """The items with the slider replaced by the value of the step."""
    if value is None:
        return tuple(i for i in items if isinstance(i, int))

    return tuple(i if isinstance(i, int) else value for i in items)


def _assign_mark_colors(mark: Mark, order: dict[str, int]) -> Mark:
    """The mark with the colors of its strokes and fills assigned."""
    match mark:
        case Line() | VLine():
            return replace(mark, stroke=_assign_style_color(mark.stroke, order))
        case Bins():
            stroke = mark.stroke and _assign_style_color(mark.stroke, order)
            fill = mark.fill and _assign_style_color(mark.fill, order)

            return replace(mark, stroke=stroke, fill=fill)
        case Points() | VBand():
            return replace(mark, fill=_assign_style_color(mark.fill, order))
        case ColorMesh():
            return mark


def _assign_style_color[S: (Stroke, Fill)](style: S, order: dict[str, int]) -> S:
    """The style with its color assigned."""
    return replace(style, color=_assign_color(style.color, order))


def _assign_color(color: Color, order: dict[str, int]) -> str:
    """The color itself, or the cycle color of its key in order of first appearance."""
    if isinstance(color, str):
        return color

    index = order.setdefault(color.key, len(order))

    return color.cycle[index % len(color.cycle)]
