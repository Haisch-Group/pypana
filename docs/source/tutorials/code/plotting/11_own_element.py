from collections.abc import Iterable

from pypana.plots.base.colors import Auto, ColorSpec
from pypana.plots.base.element import PanelDrawing, validated_dataclass
from pypana.plots.base.marks import Mark, Stroke, VLine
from pypana.plots.histograms.panel import HistogramPanel


@validated_dataclass
class GeometricMeans(PanelDrawing[HistogramPanel]):
    """A dashed line at the geometric mean diameter of each measurement."""

    colors: ColorSpec = ColorCycle.PLOTLY

    def draw(self, panel: HistogramPanel) -> Iterable[Mark]:
        """One line per measurement, in the color of its histogram."""
        for m in panel.measurements:
            if isinstance(self.colors, str):
                color = self.colors
            else:
                color = Auto(self.colors, str(m.scan_nr))

            yield VLine(m.geo_mean, Stroke(color, 2, "dash"))


(
    data.histogram((6, 13), "dN/dlogdp")
    + Histogram(alpha=0.5)
    + GeometricMeans()
    + Axis("x", lim=(2e-8, 1.5e-7))
)
