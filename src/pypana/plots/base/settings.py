"""Settings of the whole plot."""

from datetime import datetime
from typing import Self

from pydantic import model_validator

from pypana.plots.base.element import PlotSetting, validated_dataclass
from pypana.plots.base.types import (
    AxisName,
    Dash,
    LegendPosition,
    Positive,
    Scale,
    SizeUnit,
    Spine,
)


@validated_dataclass
class Title(PlotSetting):
    """The title of the plot."""

    #: The text; ``\n`` breaks the line.
    text: str
    #: The font size, overriding that of :class:`Font`.
    font_size: Positive | None = None


@validated_dataclass
class FigureSize(PlotSetting):
    """The size of the figure."""

    #: The width of the figure.
    width: Positive
    #: The height of the figure.
    height: Positive
    #: The unit of width and height; plotly draws at 96 pixels per inch.
    unit: SizeUnit = "px"


@validated_dataclass
class Axis(PlotSetting):
    """A graph axis, shared by all panels."""

    #: The axis: x, the left y or the right y2.
    which: AxisName
    #: The label; ``\n`` breaks the line.
    label: str | None = None
    #: The lower and upper limit, dates on a date axis; None: fit the data.
    lim: tuple[float, float] | tuple[datetime, datetime] | None = None
    #: The scale.
    scale: Scale | None = None
    #: Whether the range starts at zero, when ``lim`` is not set.
    from_zero: bool | None = None
    #: The d3 format of the tick labels, e.g. ``"~s"`` for SI prefixes.
    tick_format: str | None = None
    #: The unit after each tick label, e.g. ``"m"``.
    tick_suffix: str | None = None
    #: The values of the ticks; None: chosen by plotly.
    tick_values: tuple[float, ...] | tuple[datetime, ...] | None = None

    @property
    def key(self) -> str:
        """The class name and the axis."""
        return f"{type(self).__name__} {self.which}"

    @model_validator(mode="after")
    def _check_lim(self) -> Self:
        """Ensures that the lower limit is below the upper one."""
        match self.lim:
            case (float() as low, float() as high):
                ordered = low < high
            case (datetime() as low, datetime() as high):
                ordered = low < high
            case _:
                ordered = True

        if not ordered:
            raise ValueError(
                f"The lower limit must be below the upper one, got {self.lim}."
            )

        return self


@validated_dataclass
class Grid(PlotSetting):
    """The grid lines of the x and y axis."""

    #: Whether the grid lines are shown.
    show: bool | None = None
    #: The color of the lines.
    color: str | None = None
    #: The width of the lines in pixels.
    width: Positive | None = None
    #: The dash of the lines.
    dash: Dash | None = None


@validated_dataclass
class Spines(PlotSetting):
    """The spines of each panel."""

    #: The spines shown; top needs bottom and right needs left.
    show: tuple[Spine, ...] | None = None
    #: The color of the spines.
    color: str | None = None
    #: The width of the spines in pixels.
    width: Positive | None = None

    @model_validator(mode="after")
    def _check_show(self) -> Self:
        """Ensures that top is only shown with bottom and right only with left."""
        show = self.show or ()

        if ("top" in show and "bottom" not in show) or (
            "right" in show and "left" not in show
        ):
            raise ValueError(f"Top needs bottom and right needs left, got {self.show}.")

        return self


@validated_dataclass
class Legend(PlotSetting):
    """The legend of the plot."""

    #: Where the legend sits, in a panel corner or as a row below or a column beside the panels.
    position: LegendPosition | None = None
    #: Whether the legend is shown.
    show: bool | None = None
    #: Whether the legend has a frame.
    frame: bool | None = None
    #: The title above the entries.
    title: str | None = None


@validated_dataclass
class Font(PlotSetting):
    """The font of all text."""

    #: The font family, e.g. ``"Georgia"``.
    family: str | None = None
    #: The base font size in pixels.
    size: Positive | None = None
    #: The color of all text.
    color: str | None = None


@validated_dataclass
class BackgroundColor(PlotSetting):
    """The background colors of the figure and of the panels."""

    #: The color around the panels.
    figure: str | None = None
    #: The color inside the panels.
    panel: str | None = None
