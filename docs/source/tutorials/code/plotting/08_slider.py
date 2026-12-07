from pypana.plots.base.param import ParamSlider

keys = ParamSlider((*TWO_MODES, *ONE_MODE), "Key")

(
    data.histogram([[keys, (keys, 13)]], "dN/dlogdp")
    + LinePlot("fit_pdf")
    + Title("Key {} against key 13")  # {} is the value of the slider
)
