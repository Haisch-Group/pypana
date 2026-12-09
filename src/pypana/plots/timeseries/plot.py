"""The values of measurements over time."""

from pypana.data.defs import Quantity
from pypana.data.measurement import Measurement
from pypana.plots.base.plot import Plot, PlotElement
from pypana.plots.base.settings import Axis
from pypana.plots.base.types import ValueFunction
from pypana.plots.timeseries.elements import TimeSeriesLine
from pypana.plots.timeseries.panel import TimeSeriesPanel


class TimeSeriesPlot(Plot[TimeSeriesPanel]):
    """The values of measurements over time."""

    _measurements: dict[int, Measurement]
    """The measurements by key."""

    _quantity: Quantity
    """The quantity of the series."""

    _transform: ValueFunction | None
    """The transform of the values."""

    def __init__(
        self,
        measurements: dict[int, Measurement],
        keys: tuple[int, ...] | range,
        quantity: Quantity,
        transform: ValueFunction | None = None,
    ) -> None:
        """A time series of the measurements with the keys in one panel.

        Args:
            measurements: The measurements by key.
            keys: The keys of the measurements to show.
            quantity: The quantity of the series.
            transform: The transform of the values.
        """
        super().__init__(tuple(keys))
        self._measurements = measurements
        self._quantity = quantity
        self._transform = transform

    def panel(self, row: int, col: int, items: tuple[int, ...]) -> TimeSeriesPanel:
        """The measurements with the keys, in order of time."""
        measurements = sorted(
            (self._measurements[i] for i in items), key=lambda m: m.time
        )

        return TimeSeriesPanel(tuple(measurements), self._quantity, self._transform)

    def is_valid(self, item: int) -> bool:
        """Whether a measurement with the key exists."""
        return item in self._measurements

    def defaults(self) -> tuple[PlotElement[TimeSeriesPanel], ...]:
        """The lines and the time and value axes."""
        if self._transform is None:
            y_label = f"{self._quantity.value} [{self._quantity.base_unit}]"
        else:
            y_label = f"f({self._quantity.value})"

        return (
            TimeSeriesLine(),
            Axis("x", label="Time", scale="date"),
            Axis("y", label=y_label, from_zero=True, tick_format="~s"),
        )
