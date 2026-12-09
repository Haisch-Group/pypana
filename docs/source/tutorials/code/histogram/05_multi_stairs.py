(
    data.histogram((2, 3, 4, 5), Quantity.NUMBER)
    + Histogram(style="stairs", line_width=2, label=lambda m: f"T = {m.scan_nr} min")
    + Title("Histogram of four measurements")
    + Axis("x", lim=(1.5e-7, 3e-6))
)
