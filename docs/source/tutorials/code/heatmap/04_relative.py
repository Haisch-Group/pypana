(
    data.heatmap(range(len(data)), "dN/dlogdp", "relative")  # divided by the total
    + Heatmap(scale="linear", lim=(0, 5))  # a few outliers reach far above
)
