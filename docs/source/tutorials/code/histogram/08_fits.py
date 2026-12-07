from pypana.plots.histograms.elements import HighlightPlot, Quantiles

data.measurements[1].fit()  # one lognormal mode, see the fit tutorials

(
    data.histogram(1, "dN/dlogdp")
    + LinePlot("fit_pdf")  # the fitted mode
    + HighlightPlot()  # median tick and the range between the quartiles of the fit
    + Quantiles((0.1, 0.9), source="data", dash="dot")  # 10 % and 90 % of the data
    + Axis("x", lim=(1.5e-7, 1e-6))
)
