from pypana.plots.base.settings import Axis
from pypana.plots.efficiency.elements import EfficiencyFit
from pypana.plots.efficiency.plot import CollectionEfficiencyPlot

(
    CollectionEfficiencyPlot(ce)
    + EfficiencyFit(diameter_range=(0.3e-6, 4e-6))  # draw the fit beyond the data
    + Axis("y", lim=(0, 1))
)
