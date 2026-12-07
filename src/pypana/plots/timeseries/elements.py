"""The drawing elements of time series plots."""

from collections.abc import Callable, Iterable

from pypana.data.measurement import Measurement
from pypana.plots.base.colors import Auto, ColorCycle, ColorSpec
from pypana.plots.base.element import PanelDrawing, validated_dataclass
from pypana.plots.base.marks import Line, Mark, Stroke
from pypana.plots.base.types import Dash, Fraction, Positive, PositiveDuration
from pypana.plots.timeseries.panel import TimeSeriesPanel


@validated_dataclass
class TimeSeriesLine(PanelDrawing[TimeSeriesPanel]):
    """The values of each measurement over time."""

    #: One color for all measurements, or a cycle of colors, one per measurement.
    colors: ColorSpec = ColorCycle.PLOTLY
    #: The width in pixels.
    width: Positive = 1.5
    #: The dash.
    dash: Dash = "solid"
    #: The opacity.
    alpha: Fraction = 1.0
    #: The legend entry of a measurement.
    label: Callable[[Measurement], str] = lambda m: f"Scan {m.scan_nr}"
    #: The interval of the means, from the first sample of each measurement; None: every sample.
    average: PositiveDuration | None = None

    @property
    def key(self) -> str:
        """The class name, so an added TimeSeriesLine replaces the default one."""
        return type(self).__name__

    def draw(self, panel: TimeSeriesPanel) -> Iterable[Mark]:
        """A line per measurement."""
        for m in panel.measurements:
            color = (
                self.colors
                if isinstance(self.colors, str)
                else Auto(self.colors, str(m.scan_nr))
            )
            stroke = Stroke(color, self.width, self.dash, self.alpha)
            times, values = panel.samples(m, self.average)

            yield Line(times, values, stroke, self.label(m))
