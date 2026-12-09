(
    data.histogram(
        (2, 3, 4, 5),
        DataType.parse("dN"),  # parse() creates the data type from a string
    )
    + Histogram(alpha=0.6, label=lambda m: f"Mean {m.geo_mean * 1e9:.0f} nm")
    + Title("Histogram of four measurements")
    + Axis("x", lim=(1.5e-7, 3e-6))
)
