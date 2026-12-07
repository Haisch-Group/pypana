from pypana.plots.base.settings import (
    BackgroundColor,
    FigureSize,
    Font,
    Grid,
    Legend,
    Spines,
)

(
    fitted
    + FigureSize(18, 10, unit="cm")
    + Font(family="Georgia", size=13)
    + Grid(color="#dddddd", dash="dot")
    + Spines(show=("left", "bottom"), width=2)
    + Legend("top right", frame=True)
    + BackgroundColor(figure="#f5f5f5")
)
