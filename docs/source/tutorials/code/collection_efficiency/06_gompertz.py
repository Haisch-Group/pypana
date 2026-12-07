gompertz = fit_collection_efficiency(
    ce.model_copy(), model="gompertz"
)  # ce keeps its sigmoid

CollectionEfficiencyPlot(gompertz) + EfficiencyFit(diameter_range=(0.3e-6, 4e-6))
