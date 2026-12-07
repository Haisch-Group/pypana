"""The drawing elements of histogram plots."""

import math
from collections.abc import Callable, Iterable, Iterator
from typing import Literal

import numpy as np

from pypana.analysis.distribution import MixtureFit
from pypana.analysis.distribution.fit import Fit
from pypana.data.defs import FloatArray, Normalization
from pypana.data.measurement import Measurement
from pypana.plots.base.colors import Auto, ColorCycle, ColorSpec
from pypana.plots.base.element import PanelDrawing, validated_dataclass
from pypana.plots.base.marks import Bins, Fill, Line, Mark, Stroke, VBand, VLine
from pypana.plots.base.transform import ValueTransform
from pypana.plots.base.types import Dash, Fraction, Level, Positive, Transform, YAxis
from pypana.plots.histograms.panel import HistogramPanel

LINE_POINTS = 500
"""Points of each curve, evenly spaced on the log axis."""


@validated_dataclass
class Histogram(PanelDrawing[HistogramPanel]):
    """The histogram of each measurement in the panel."""

    #: Filled bars, outlined stairs, or both.
    style: Literal["bar", "stairs", "both"] = "bar"
    #: One color for all measurements, or a cycle of colors, one per measurement.
    colors: ColorSpec = ColorCycle.PLOTLY
    #: The opacity of the bars.
    alpha: Fraction = 1.0
    #: The width of the stairs in pixels.
    line_width: Positive = 1.5
    #: The legend entry of a measurement.
    label: Callable[[Measurement], str] = lambda m: f"Scan {m.scan_nr}"

    @property
    def key(self) -> str:
        """The class name, so an added Histogram replaces the default one."""
        return type(self).__name__

    def draw(self, panel: HistogramPanel) -> Iterable[Mark]:
        """The bins of each measurement."""
        for m in panel.measurements:
            color = (
                self.colors
                if isinstance(self.colors, str)
                else Auto(self.colors, str(m.scan_nr))
            )

            yield Bins(
                m.bin_boundaries,
                panel.values(m),
                stroke=None if self.style == "bar" else Stroke(color, self.line_width),
                fill=None if self.style == "stairs" else Fill(color, self.alpha),
                label=self.label(m),
            )


@validated_dataclass
class LinePlot(PanelDrawing[HistogramPanel]):
    """A curve of the first measurement: its cdf, its fit, a given fit or a function of its values."""

    #: The cumulative share of the data or of the fit on the right axis, the fit, a given fit, or a function of the values.
    source: (
        Literal["cdf", "fit_pdf", "fit_cdf"] | Fit | Callable[[FloatArray], FloatArray]
    )
    #: The transform of fit densities and function values, like that of the histogram.
    transform: Transform | None = None
    #: The color of the curve.
    color: str = "#000000"
    #: The width in pixels.
    width: Positive = 1.5
    #: The dash.
    dash: Dash = "solid"
    #: The opacity.
    alpha: Fraction = 1.0
    #: The legend entry; None: named after the source.
    label: str | None = None
    #: Whether each mode of a mixture fit is drawn too.
    modes: bool = False
    #: The colors of the modes.
    mode_colors: ColorSpec = ColorCycle.PLOTLY
    #: The dash of the modes.
    mode_dash: Dash = "dash"

    def draw(self, panel: HistogramPanel) -> Iterable[Mark]:
        """The curve, and the modes of a mixture fit if wanted."""
        stroke = Stroke(self.color, self.width, self.dash, self.alpha)

        match self.source:
            case "cdf":
                x, y = panel.cdf
                yield Line(x, y, stroke, self.label or "CDF", "y2")
            case "fit_pdf":
                yield from self._fit_lines(panel, panel.fit, stroke, "Fit")
            case "fit_cdf":
                yield from self._fit_lines(panel, panel.fit, stroke, "Fit CDF")
            case Fit():
                yield from self._fit_lines(panel, self.source, stroke, "Fit")
            case _:
                y = self.source(panel.first[panel.data_type])
                yield Line(
                    panel.first.d_p,
                    self._transformed(panel, y),
                    stroke,
                    self.label or "Function",
                    "y2",
                )

    def _fit_lines(
        self, panel: HistogramPanel, fit: Fit, stroke: Stroke, default_label: str
    ) -> Iterator[Line]:
        """The curve of the fit and of each of its modes if wanted."""
        edges = panel.first.bin_boundaries
        x = np.geomspace(edges[0], edges[-1], LINE_POINTS)
        cumulative = self.source == "fit_cdf"
        axis: YAxis = "y2" if cumulative else "y"

        def curve(part: Fit) -> FloatArray:
            if cumulative:
                return part.total / fit.total * part.cdf(x)

            return self._transformed(panel, self._density(panel, part, x))

        yield Line(x, curve(fit), stroke, self.label or default_label, axis)

        if self.modes and isinstance(fit, MixtureFit):
            for i, mode in enumerate(fit.modes, start=1):
                key = f"Mode {i}"
                color = (
                    self.mode_colors
                    if isinstance(self.mode_colors, str)
                    else Auto(self.mode_colors, key)
                )
                mode_stroke = Stroke(color, self.width, self.mode_dash, self.alpha)

                yield Line(x, curve(mode), mode_stroke, key, axis)

    def _transformed(self, panel: HistogramPanel, y: FloatArray) -> FloatArray:
        """The curve values with the transform of this line."""
        transform = ValueTransform(self.transform, panel.data_type)

        return transform.apply(y, panel.first)

    @staticmethod
    def _density(panel: HistogramPanel, fit: Fit, x: FloatArray) -> FloatArray:
        """The fit in the data type of the panel, e.g. dN/dlogdp."""
        if panel.data_type.normalization is Normalization.DLOG_DP:
            return float(fit.total) * math.log(10) * x * fit.pdf(x)

        # dN: what a bin of the local width centered at x holds
        first = panel.first
        widths = np.interp(np.log10(x), np.log10(first.d_p), first.delta_log_d_p)
        half = 10 ** (widths / 2)

        return float(fit.total) * (fit.cdf(x * half) - fit.cdf(x / half))


@validated_dataclass
class HighlightPlot(PanelDrawing[HistogramPanel]):
    """The range between two quantiles and a tick at the median, of the fit or of the data."""

    #: Whether the quantiles are those of the fit or of the data.
    source: Literal["fit", "data"] = "fit"
    #: The quantiles at the ends of the range; None: only the tick.
    quantiles: tuple[Level, Level] | None = (0.25, 0.75)
    #: The color of range and tick.
    color: str = "#808080"
    #: The opacity of the range.
    alpha: Fraction = 0.25
    #: The height of the tick as a fraction of the panel.
    tick_height: Fraction = 0.05
    #: The width of the tick in pixels.
    tick_width: Positive = 2

    @property
    def key(self) -> str:
        """The class name, so a later HighlightPlot replaces an earlier one."""
        return type(self).__name__

    def draw(self, panel: HistogramPanel) -> Iterable[Mark]:
        """The range and the tick."""
        levels = (0.5, *(self.quantiles or ()))

        match self.source:
            case "data":
                median, *bounds = panel.data_quantiles(levels)
            case "fit":
                median, *bounds = panel.fit.quantiles(levels)

        if bounds:
            yield VBand(bounds[0], bounds[1], Fill(self.color, self.alpha))

        yield VLine(median, Stroke(self.color, self.tick_width), self.tick_height)


@validated_dataclass
class Quantiles(PanelDrawing[HistogramPanel]):
    """Vertical lines at quantiles of the fit or of the data."""

    #: The quantiles, e.g. ``(0.5,)`` for the median.
    levels: tuple[Level, ...]
    #: Whether the quantiles are those of the fit or of the data.
    source: Literal["fit", "data"] = "fit"
    #: The color of the lines.
    color: str = "#000000"
    #: The width in pixels.
    width: Positive = 1.5
    #: The dash.
    dash: Dash = "dash"
    #: The opacity.
    alpha: Fraction = 1.0

    def draw(self, panel: HistogramPanel) -> Iterable[Mark]:
        """A line at each quantile."""
        match self.source:
            case "data":
                values = panel.data_quantiles(self.levels)
            case "fit":
                values = panel.fit.quantiles(self.levels)

        stroke = Stroke(self.color, self.width, self.dash, self.alpha)

        for value in values:
            yield VLine(float(value), stroke)
