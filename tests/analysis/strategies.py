import numpy as np
from hypothesis import strategies as st

from pypana.analysis.distribution import (
    LogHyperbolicMode,
    LogNormalMode,
    SkewLogLaplaceMode,
    WeibullMode,
)

amplitudes = st.floats(min_value=1.0, max_value=1e5)
geo_means = st.floats(min_value=np.log10(2e-8), max_value=np.log10(1e-5)).map(
    lambda log_d_p: 10.0**log_d_p
)
geo_std_devs = st.floats(min_value=1.05, max_value=2.8)
shapes = st.floats(min_value=1.3, max_value=20.0)
exponents = st.floats(min_value=1.5, max_value=8.0)
width_factors = st.floats(min_value=1.02, max_value=2.0)
factors = st.floats(min_value=1.05, max_value=2.0)


@st.composite
def lognormal_modes(draw: st.DrawFn) -> LogNormalMode:
    """A lognormal mode with a geometric mean between 20 nm and 10 µm and a GSD between 1.05 and 2.8."""
    return LogNormalMode(
        n=np.float64(draw(amplitudes)),
        geo_mean=np.float64(draw(geo_means)),
        geo_std_dev=np.float64(draw(geo_std_devs)),
    )


@st.composite
def skew_log_laplace_modes(draw: st.DrawFn) -> SkewLogLaplaceMode:
    """A skew log-Laplace mode with a peak between 20 nm and 10 µm and factors between 1.05 and 2."""
    return SkewLogLaplaceMode(
        n=np.float64(draw(amplitudes)),
        peak_diameter=np.float64(draw(geo_means)),
        left_factor=np.float64(draw(factors)),
        right_factor=np.float64(draw(factors)),
    )


@st.composite
def weibull_modes(draw: st.DrawFn) -> WeibullMode:
    """A Weibull mode with a scale between 20 nm and 10 µm and a shape between 1.3 and 20."""
    return WeibullMode(
        n=np.float64(draw(amplitudes)),
        scale=np.float64(draw(geo_means)),
        shape=np.float64(draw(shapes)),
    )


@st.composite
def log_hyperbolic_modes(draw: st.DrawFn) -> LogHyperbolicMode:
    """A log-hyperbolic mode with a peak between 20 nm and 10 µm, exponents between 1.5 and 8 and a width factor up to 2."""
    return LogHyperbolicMode(
        n=np.float64(draw(amplitudes)),
        peak_diameter=np.float64(draw(geo_means)),
        left_exponent=np.float64(draw(exponents)),
        right_exponent=np.float64(draw(exponents)),
        width_factor=np.float64(draw(width_factors)),
    )
