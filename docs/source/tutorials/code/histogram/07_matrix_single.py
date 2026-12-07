from pypana.plots.base.settings import FigureSize

(
    data.histogram([[2, 3, 4], [5, 6, 7]], "dN")
    + Title("Matrix Histogram")
    + FigureSize(9, 6, unit="in")
)
