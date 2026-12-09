from pypana.plots.base.settings import Title
from pypana.plots.efficiency.elements import EfficiencyPoints

(
    CollectionEfficiencyPlot(ce)
    + EfficiencyPoints(color="#ff7f0e", symbol="square", label="WELAS pairs")
    + EfficiencyFit(
        color="#1f77b4",
        dash="dash",
        label=f"sigmoid, d50 = {ce.d_50 * 1e6:.2f} µm",
        diameter_range=(0.3e-6, 4e-6),
    )
    + Title("Impactor collection efficiency")
    + Axis("y", lim=(0, 1))
)
