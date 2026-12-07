from pypana.analysis.fits import fit_collection_efficiency

ce = data.collection_efficiency()
fit_collection_efficiency(ce, model="sigmoid")

print(f"cut diameter d50 = {ce.d_50 * 1e6:.2f} µm")  # ~0.95 µm
