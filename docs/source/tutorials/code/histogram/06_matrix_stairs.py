from pypana.plots.base.colors import ColorCycle

(
    data.histogram([[2, 3, 4], [(2, 5), (3, 5), (4, 5)]], "dN")
    + Histogram(style="stairs", line_width=2, colors=ColorCycle.WONG)
    + Title("Matrix Histogram")
)
