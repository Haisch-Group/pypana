"""The drawing elements of heatmaps."""

from collections.abc import Iterable
from typing import Annotated, Self

from annotated_types import MinLen
from pydantic import model_validator

from pypana.plots.base.colors import ColorCycle
from pypana.plots.base.element import PanelDrawing, validated_dataclass
from pypana.plots.base.marks import ColorBar, ColorMesh, Mark
from pypana.plots.base.types import ColorScale
from pypana.plots.heatmap.panel import HeatmapPanel


@validated_dataclass
class Heatmap(PanelDrawing[HeatmapPanel]):
    """The values of each measurement over time and diameter, colored by value."""

    #: The colors from low to high values.
    colors: Annotated[tuple[str, ...], MinLen(2)] = ColorCycle.VIRIDIS
    #: The color scale; on a log scale, values of 0 or below get the lowest color.
    scale: ColorScale = "log"
    #: The values of the lowest and highest color; None: the range of the values.
    lim: tuple[float, float] | None = None
    #: The label of the color bar; ``\n`` breaks the line.
    label: str | None = None
    #: The d3 format of the color bar ticks.
    tick_format: str | None = None

    @property
    def key(self) -> str:
        """The class name, so an added Heatmap replaces the default one."""
        return type(self).__name__

    @model_validator(mode="after")
    def _check_lim(self) -> Self:
        """Ensures that the lower limit is below the upper one and positive on a log scale."""
        if self.lim is None:
            return self

        if self.lim[0] >= self.lim[1]:
            raise ValueError(
                f"The lower limit must be below the upper one, got {self.lim}."
            )

        if self.scale == "log" and self.lim[0] <= 0:
            raise ValueError(
                f"The limits of a log scale must be positive, got {self.lim}."
            )

        return self

    def draw(self, panel: HeatmapPanel) -> Iterable[Mark]:
        """The cells of all measurements, with the start of each in the hover."""
        cells = panel.cells()
        color_bar = ColorBar(
            self.colors, self.scale, self.lim, self.label, self.tick_format
        )
        column_labels = tuple(
            "" if start is None else f"{start:%Y-%m-%d %H:%M:%S}"
            for start in cells.starts
        )

        yield ColorMesh(
            cells.time_edges,
            panel.diameter_edges,
            cells.values,
            color_bar,
            column_labels,
        )
