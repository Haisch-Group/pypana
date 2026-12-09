(
    data.histogram((2, 3, 4, 5), "dN/dlogdp", "relative")  # divided by the total
    + Histogram(style="stairs", line_width=2)
    + Axis("x", lim=(1.5e-7, 3e-6))
)
