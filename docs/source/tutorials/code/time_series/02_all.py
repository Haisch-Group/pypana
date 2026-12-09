from pypana.data.defs import Quantity

data.time_series(
    range(len(data)),  # measurements to plot, a tuple of keys or a range
    Quantity.NUMBER,  # quantity of the series
)
