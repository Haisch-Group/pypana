from datetime import timedelta

from pypana.plots.timeseries.elements import TimeSeriesLine

(
    data.time_series((1, 2, 3), Quantity.NUMBER)
    + TimeSeriesLine(average=timedelta(seconds=10), width=2)  # 10 s means
)
