"""Histograms of measurements in a grid of panels."""

from pypana.data.defs import DataType, DataTypeLike
from pypana.data.measurement import Measurement
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.param import ParamSlider, Selection
from pypana.plots.base.plot import Plot, PlotElement
from pypana.plots.base.settings import Axis
from pypana.plots.base.ticks import DIAMETER_TICKS
from pypana.plots.base.transform import ValueTransform
from pypana.plots.base.types import Transform
from pypana.plots.histograms.elements import Histogram
from pypana.plots.histograms.panel import HistogramPanel


class HistogramMatrix(Plot[HistogramPanel]):
    """Histograms of measurements in a grid of panels."""

    _measurements: dict[int, Measurement]
    """The measurements by key."""

    _data_type: DataType
    """The data type of the histograms."""

    _transform: Transform | None
    """The transform of the histogram values."""

    def __init__(
        self,
        measurements: dict[int, Measurement],
        selection: Selection,
        data_type: DataTypeLike,
        transform: Transform | None = None,
    ) -> None:
        """A plot of the histograms of the selected measurements.

        Args:
            measurements: The measurements by key.
            selection: The keys of the measurements in each panel.
            data_type: The data type of the histograms, e.g. "dN/dlogdp".
            transform: The transform of the histogram values.
        """
        super().__init__(selection)
        self._measurements = measurements
        self._data_type = DataType.parse(data_type)
        self._transform = transform

    def panel(self, row: int, col: int, items: tuple[int, ...]) -> HistogramPanel:
        """The histograms of the measurements with the keys."""
        measurements = tuple(self._measurements[i] for i in items)

        return HistogramPanel(measurements, self._data_type, self._transform)

    def is_valid(self, item: int) -> bool:
        """Whether a measurement with the key holds the quantity of the data type."""
        measurement = self._measurements.get(item)

        return (
            measurement is not None
            and self._data_type.quantity in measurement.distributions
        )

    def defaults(self) -> tuple[PlotElement[HistogramPanel], ...]:
        """The histograms and the diameter, data type and cumulative axes.

        Raises:
            ParticleAnalysisError: If the first selected measurement cannot be shown.
        """
        diameter_type = self._find_first_shown_measurement().diameter_type
        relative = self._transform == "relative"
        y_label = ValueTransform(self._transform, self._data_type).label

        return (
            Histogram(),
            Axis(
                "x",
                label=f"{diameter_type.capitalize()} Diameter",
                scale="log",
                tick_format="~s",
                tick_suffix="m",
                tick_values=DIAMETER_TICKS,
            ),
            Axis(
                "y",
                label=y_label,
                from_zero=True,
                tick_format=None if relative else "~s",
            ),
            Axis("y2", from_zero=True),
        )

    def _find_first_shown_measurement(self) -> Measurement:
        """The first selected measurement in row major order; of a slider its first valid one.

        Raises:
            ParticleAnalysisError: If it lacks the quantity, or no slider value is valid.
        """
        items = (item for row in self._panels for panel in row for item in panel)

        for item in items:
            if isinstance(item, ParamSlider):
                valid = [key for key in item.values if self.is_valid(key)]

                if valid:
                    return self._measurements[valid[0]]
            else:
                measurement = self._measurements[item]

                if not self.is_valid(item):
                    raise ParticleAnalysisError(
                        f"Measurement {measurement.scan_nr} has no {self._data_type.quantity.name.lower()} distribution."
                    )

                return measurement

        raise ParticleAnalysisError("No value of the slider can be shown.")
