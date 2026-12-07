"""Primitive marks that drawing elements produce and the renderer draws."""

from dataclasses import dataclass

from pypana.data.defs import DateTime64Array, FloatArray
from pypana.plots.base.colors import Color
from pypana.plots.base.types import ColorScale, Dash, Fraction, MarkerSymbol, YAxis


@dataclass(frozen=True)
class Stroke:
    """Line style."""

    #: A hex color, or an :class:`~pypana.plots.base.colors.Auto` color of a cycle.
    color: Color
    #: The width in pixels.
    width: float = 1.5
    #: The dash.
    dash: Dash = "solid"
    #: The opacity.
    alpha: Fraction = 1.0


@dataclass(frozen=True)
class Fill:
    """Area style."""

    #: A hex color, or an :class:`~pypana.plots.base.colors.Auto` color of a cycle.
    color: Color
    #: The opacity.
    alpha: Fraction = 1.0


@dataclass(frozen=True)
class ColorBar:
    """The colors of values and the bar that explains them."""

    #: The colors from low to high values.
    colors: tuple[str, ...]
    #: The color scale.
    scale: ColorScale = "linear"
    #: The values of the lowest and highest color; None: the range of the values.
    lim: tuple[float, float] | None = None
    #: The label of the bar.
    label: str | None = None
    #: The format of the bar ticks.
    tick_format: str | None = None


@dataclass(frozen=True)
class Line:
    """Polyline."""

    #: The x values, numbers or dates.
    x: FloatArray | DateTime64Array
    #: The y values.
    y: FloatArray
    #: The line style.
    stroke: Stroke
    #: The legend entry; None: none.
    label: str | None = None
    #: The y axis, the left or the right one.
    axis: YAxis = "y"


@dataclass(frozen=True)
class Bins:
    """Histogram bins: fill only draws bars, stroke only stairs, both draws both."""

    #: The bin edges, one more than values.
    edges: FloatArray
    #: The value of each bin.
    values: FloatArray
    #: The style of the stairs; None: no stairs.
    stroke: Stroke | None = None
    #: The style of the bars; None: no bars.
    fill: Fill | None = None
    #: The legend entry; None: none.
    label: str | None = None
    #: The y axis, the left or the right one.
    axis: YAxis = "y"


@dataclass(frozen=True)
class Points:
    """Markers at points."""

    #: The x values.
    x: FloatArray
    #: The y values.
    y: FloatArray
    #: The marker color.
    fill: Fill
    #: The marker size in pixels.
    size: float = 8
    #: The marker symbol.
    symbol: MarkerSymbol = "circle"
    #: The legend entry; None: none.
    label: str | None = None
    #: The y axis, the left or the right one.
    axis: YAxis = "y"


@dataclass(frozen=True)
class VLine:
    """Vertical line from the x-axis, height as a fraction of the panel."""

    #: The x value.
    x: float
    #: The line style.
    stroke: Stroke
    #: The height as a fraction of the panel.
    height: Fraction = 1.0


@dataclass(frozen=True)
class VBand:
    """Vertical band over the full panel height, drawn below the data."""

    #: The x value where the band starts.
    x0: float
    #: The x value where the band ends.
    x1: float
    #: The band style.
    fill: Fill


@dataclass(frozen=True)
class ColorMesh:
    """Cells between edges colored by their values; NaN cells stay empty."""

    #: The x edges of the cells, numbers or dates.
    x_edges: FloatArray | DateTime64Array
    #: The y edges of the cells.
    y_edges: FloatArray
    #: The value of each cell, one row per y cell.
    values: FloatArray
    #: The colors and the bar that explains them.
    color_bar: ColorBar
    #: The x shown in the hover for each column; None: the cell center.
    column_labels: tuple[str, ...] | None = None


type Mark = Line | Bins | Points | VLine | VBand | ColorMesh
