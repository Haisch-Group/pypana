from pypana.data.defs import DataType, Normalization, Quantity
from pypana.plots.base.settings import Axis, Title
from pypana.plots.histograms.elements import Histogram, LinePlot

(
    data.histogram(
        1,
        DataType(quantity=Quantity.NUMBER, normalization=Normalization.DLOG_DP),
    )
    + Histogram(style="both", colors="#2ca02c", alpha=0.6)  # bars with an outline
    + LinePlot("cdf")  # cumulative share of the measurement on the right axis
    + Title("Histogram of a single measurement with elements")
    + Axis("x", lim=(1.5e-7, 1e-6))
    + Axis("y2", label="CDF")
)
