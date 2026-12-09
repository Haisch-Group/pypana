import numpy as np

from pypana.data.measurement import Measurement
from pypana.plots.base.marks import Fill, Points
from pypana.plots.base.plot import Plot, PlotElement


@validated_dataclass
class TotalPoints(PanelDrawing[tuple[Measurement, ...]]):
    """The total concentration of each measurement over its scan number."""

    color: str = "#000000"

    @property
    def key(self) -> str:
        """The class name, so an added TotalPoints replaces the default one."""
        return type(self).__name__

    def draw(self, panel: tuple[Measurement, ...]) -> Iterable[Mark]:
        """One point per measurement."""
        x = np.array([m.scan_nr for m in panel], dtype=float)
        y = np.array([m.total for m in panel])

        yield Points(x, y, Fill(self.color))


class TotalConcentrationPlot(Plot[tuple[Measurement, ...]]):
    """The total concentrations of measurements in one panel."""

    def __init__(
        self, measurements: dict[int, Measurement], keys: tuple[int, ...]
    ) -> None:
        super().__init__(keys)
        self._measurements = measurements

    def panel(
        self, row: int, col: int, items: tuple[int, ...]
    ) -> tuple[Measurement, ...]:
        """The measurements with the keys."""
        return tuple(self._measurements[key] for key in items)

    def is_valid(self, item: int) -> bool:
        """Whether a slider value is the key of a measurement."""
        return item in self._measurements

    def defaults(self) -> tuple[PlotElement[tuple[Measurement, ...]], ...]:
        """The points and the axes."""
        return (
            TotalPoints(),
            Axis("x", label="Scan"),
            Axis("y", label="N [1/cm³]", tick_format="~s"),
        )


totals = TotalConcentrationPlot(data.measurements, tuple(data.measurements))
totals + TotalPoints("#DC143C")  # replaces the default points
