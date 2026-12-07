from pypana.plots.histograms.elements import Histogram

(
    plot
    + Histogram(style="stairs")
    + Histogram(style="both", alpha=0.3)  # same key: replaces the stairs
    + Axis("x", label="Mobility diameter of the particles")  # keeps scale and ticks
    + LinePlot("fit_pdf")
    + LinePlot("cdf", color="#DC143C")  # no key: both curves are drawn
)
