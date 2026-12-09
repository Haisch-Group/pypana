from pypana.plots.base.settings import Axis, Title
from pypana.plots.histograms.elements import LinePlot

fitted = (
    plot
    + LinePlot("fit_pdf")  # the fit of the measurement
    + Title("Hexadecanol coating")
    + Axis("x", lim=(1.5e-8, 3e-7))  # zoom into the mode
)
fitted
