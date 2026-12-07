from pypana.plots.base.param import ParamSlider

measurements = ParamSlider(range(len(data)), "Measurement")

(
    data.histogram(measurements, "dN/dlogdp")
    + Title("Measurement {}")  # {} is the value of the slider
    + Axis("x", lim=(1.5e-7, 3e-6))
)
