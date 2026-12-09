"""The values of measurements over time and diameter."""

from pypana.data.defs import DataType, DataTypeLike
from pypana.data.measurement import Measurement
from pypana.plots.base.plot import Plot, PlotElement
from pypana.plots.base.settings import Axis
from pypana.plots.base.ticks import DIAMETER_TICKS
from pypana.plots.base.transform import ValueTransform
from pypana.plots.base.types import Transform
from pypana.plots.heatmap.elements import Heatmap
from pypana.plots.heatmap.panel import HeatmapPanel


class HeatmapPlot(Plot[HeatmapPanel]):
    """The values of measurements over time and diameter, colored by value."""

    _measurements: dict[int, Measurement]
    """The measurements by key."""

    _keys: tuple[int, ...]
    """The keys of the measurements to show."""

    _data_type: DataType
    """The data type of the values."""

    _transform: Transform | None
    """The transform of the values."""

    def __init__(
        self,
        measurements: dict[int, Measurement],
        keys: tuple[int, ...] | range,
        data_type: DataTypeLike,
        transform: Transform | None = None,
    ) -> None:
        """A heatmap of the measurements with the keys in one panel.

        Args:
            measurements: The measurements by key.
            keys: The keys of the measurements to show.
            data_type: The data type of the values, e.g. "dN/dlogdp".
            transform: The transform of the values.
        """
        super().__init__(tuple(keys))
        self._measurements = measurements
        self._keys = tuple(keys)
        self._data_type = DataType.parse(data_type)
        self._transform = transform

    def panel(self, row: int, col: int, items: tuple[int, ...]) -> HeatmapPanel:
        """The measurements with the keys, in order of time."""
        measurements = sorted(
            (self._measurements[i] for i in items), key=lambda m: m.time
        )

        return HeatmapPanel(tuple(measurements), self._data_type, self._transform)

    def is_valid(self, item: int) -> bool:
        """Whether a measurement with the key exists."""
        return item in self._measurements

    def defaults(self) -> tuple[PlotElement[HeatmapPanel], ...]:
        """The heatmap and the time and diameter axes.

        Raises:
            ParticleAnalysisError: If the measurements cannot be shown.
        """
        # the panel checks the measurements before the first one is read
        diameter_type = self.panel(0, 0, self._keys).measurements[0].diameter_type
        relative = self._transform == "relative"
        label = ValueTransform(self._transform, self._data_type).label

        # a single measurement has no time span, only its start
        if len(self._keys) == 1:
            time_ticks = (self._measurements[self._keys[0]].time,)
        else:
            time_ticks = None

        return (
            Heatmap(label=label, tick_format=None if relative else "~s"),
            Axis("x", label="Time", scale="date", tick_values=time_ticks),
            Axis(
                "y",
                label=f"{diameter_type.capitalize()} Diameter",
                scale="log",
                tick_format="~s",
                tick_suffix="m",
                tick_values=DIAMETER_TICKS,
            ),
        )
