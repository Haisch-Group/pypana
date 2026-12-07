from pypana.plots.base.colors import ColorCycle
from pypana.plots.heatmap.elements import Heatmap

(
    data.heatmap(range(len(data)), "dN/dlogdp")
    + Heatmap(
        colors=ColorCycle.RAINBOW,  # from low to high values
        lim=(10, 1e5),  # values outside get the colors of the limits
        label="Number\nper cm³",  # \n breaks the line
    )
)
