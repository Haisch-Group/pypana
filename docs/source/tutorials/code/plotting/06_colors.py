from pypana.plots.base.colors import ColorCycle

(
    data.histogram([[(13, 6), (13, 8)]], "dN/dlogdp")
    + Histogram(colors=ColorCycle.WONG, alpha=0.6)
    + LinePlot("fit_pdf", color="#000000")
    + Axis("x", lim=(1.5e-8, 1.5e-7))
)
