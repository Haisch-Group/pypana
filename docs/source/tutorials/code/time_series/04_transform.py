from datetime import datetime

from pypana.plots.base.settings import Axis

(
    data.time_series((1, 2, 3), Quantity.NUMBER, lambda values: values / 1000)
    + Axis("y", label="N in 1000 per cm³")
    + Axis("x", lim=(datetime(2023, 2, 22, 16, 26), datetime(2023, 2, 22, 16, 40)))
)
