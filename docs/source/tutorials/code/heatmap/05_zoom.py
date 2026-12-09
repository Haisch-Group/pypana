from datetime import datetime

from pypana.plots.base.settings import Axis, Title

(
    data.heatmap(range(len(data)), "dN/dlogdp")
    + Axis("x", lim=(datetime(2024, 6, 20, 14, 0), datetime(2024, 6, 20, 15, 10)))
    + Axis("y", lim=(1.8e-8, 1.5e-7))
    + Title("Coating, 14:00 to 15:10")
)
