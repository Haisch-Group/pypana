print(ce.d_50)  # cut diameter [m] (only when a fit was performed)
print(ce.d_p, ce.eta)  # per-pair upstream diameter [m] and efficiency
print(ce.fit_r_squared)  # goodness of fit
print(ce.upstream_scan_nrs, ce.downstream_scan_nrs)  # which scans formed each pair
