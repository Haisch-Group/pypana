"""The drawing elements of collection efficiency plots."""

from collections.abc import Iterable
from typing import Self

import numpy as np
from pydantic import model_validator

from pypana.data.collection_efficiency import CollectionEfficiency
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.colors import ColorCycle
from pypana.plots.base.element import PanelDrawing, validated_dataclass
from pypana.plots.base.marks import Fill, Line, Mark, Points, Stroke
from pypana.plots.base.ticks import SIFormat
from pypana.plots.base.types import Dash, Fraction, MarkerSymbol, Positive

FIT_POINTS = 500
"""Points of the fit curve, evenly spaced on the log axis."""


@validated_dataclass
class EfficiencyPoints(PanelDrawing[CollectionEfficiency]):
    """The efficiency of each pair over its diameter."""

    #: The color of the points.
    color: str = ColorCycle.PLOTLY[0]
    #: The marker size in pixels.
    size: Positive = 8
    #: The marker symbol.
    symbol: MarkerSymbol = "circle"
    #: The opacity.
    alpha: Fraction = 1.0
    #: The legend entry; None: the number of pairs.
    label: str | None = None

    @property
    def key(self) -> str:
        """The class name, so added EfficiencyPoints replace the default ones."""
        return type(self).__name__

    def draw(self, panel: CollectionEfficiency) -> Iterable[Mark]:
        """One point per pair."""
        fill = Fill(self.color, self.alpha)
        label = self.label or f"Data (n={len(panel)})"

        yield Points(panel.d_p, panel.eta, fill, self.size, self.symbol, label)


@validated_dataclass
class EfficiencyFit(PanelDrawing[CollectionEfficiency]):
    """The fitted efficiency curve."""

    #: The color of the curve.
    color: str = ColorCycle.PLOTLY[1]
    #: The width in pixels.
    width: Positive = 1.5
    #: The dash.
    dash: Dash = "solid"
    #: The opacity.
    alpha: Fraction = 1.0
    #: The legend entry; None: the model, d50 and R².
    label: str | None = None
    #: The diameters the curve spans; None: those of the pairs.
    diameter_range: tuple[Positive, Positive] | None = None

    @model_validator(mode="after")
    def _check_diameter_range(self) -> Self:
        """Ensures that the lower diameter is below the upper one."""
        if (
            self.diameter_range is not None
            and self.diameter_range[0] >= self.diameter_range[1]
        ):
            raise ValueError(
                f"The lower diameter must be below the upper one, got {self.diameter_range}."
            )

        return self

    def draw(self, panel: CollectionEfficiency) -> Iterable[Mark]:
        """The curve of the fit.

        Raises:
            ParticleAnalysisError: If the collection efficiency has no fit.
        """
        if panel.fit_function is None:
            raise ParticleAnalysisError(
                "The collection efficiency has no fit. Call fit_collection_efficiency() before plotting it."
            )

        if self.diameter_range is None:
            low, high = float(panel.d_p.min()), float(panel.d_p.max())
        else:
            low, high = self.diameter_range

        x = np.geomspace(low, high, FIT_POINTS)
        stroke = Stroke(self.color, self.width, self.dash, self.alpha)
        label = self.label or self._fit_label(panel)

        yield Line(x, panel.fit_function(x), stroke, label)

    @staticmethod
    def _fit_label(panel: CollectionEfficiency) -> str:
        """The model, d50 if the fit crosses 50 %, and R²."""
        try:
            d_50 = f"d50 = {SIFormat.format(panel.d_50, 'm', 3, trailing_zeros=True)}, "
        except ValueError:
            d_50 = ""

        return f"{panel.fit_model} fit ({d_50}R² = {panel.fit_r_squared:.3f})"
