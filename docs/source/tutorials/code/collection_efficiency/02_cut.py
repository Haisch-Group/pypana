for key, m in data.measurements.items():
    if key not in (4, 5):  # leave the 0.4 µm pair un-cut
        m.cut((0.35e-6, 10e-6))  # bounds in metres: drop the secondary modes
