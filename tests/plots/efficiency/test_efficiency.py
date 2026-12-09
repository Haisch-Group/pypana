"""Tests for pypana.plots.efficiency."""

import numpy as np
import pytest
from data.strategies import collection_efficiency
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from pypana.analysis.fits import fit_collection_efficiency
from pypana.data.collection_efficiency import CollectionEfficiency
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.marks import Line, Points
from pypana.plots.base.settings import Axis
from pypana.plots.base.ticks import SIFormat
from pypana.plots.efficiency.elements import EfficiencyFit
from pypana.plots.efficiency.plot import CollectionEfficiencyPlot

D_P = np.geomspace(1e-8, 1e-5, 25)


@st.composite
def sigmoid_efficiencies(draw: st.DrawFn) -> CollectionEfficiency:
    """A collection efficiency on a sigmoid with d50 inside the measured diameters, fitted."""
    d_50 = draw(st.floats(min_value=1e-7, max_value=1e-6))
    slope = draw(st.floats(min_value=2.0, max_value=10.0))
    eta = 1 / (1 + (d_50 / D_P) ** slope)
    ce = CollectionEfficiency(
        d_p=D_P,
        eta=eta,
        upstream_scan_nrs=list(range(0, 2 * D_P.size, 2)),
        downstream_scan_nrs=list(range(1, 2 * D_P.size, 2)),
        diameter_type="aerodynamic",
    )

    return fit_collection_efficiency(ce, model="sigmoid")


def marks(ce: CollectionEfficiency, *elements: EfficiencyFit) -> tuple:
    """The marks of the plot with the elements."""
    plot = CollectionEfficiencyPlot(ce)

    for element in elements:
        plot += element

    return plot.content().steps[0].marks[0][0]


@settings(max_examples=15)
@given(ce=collection_efficiency())
def test_one_point_per_pair(ce: CollectionEfficiency) -> None:
    """The points are the pairs, labeled with their number."""
    (points,) = marks(ce)

    assert isinstance(points, Points)
    np.testing.assert_array_equal(points.x, ce.d_p)
    np.testing.assert_array_equal(points.y, ce.eta)
    assert points.label == f"Data (n={len(ce)})"


@settings(max_examples=5)
@given(ce=collection_efficiency())
def test_fit_without_fit_raises(ce: CollectionEfficiency) -> None:
    """The curve needs a fit."""
    with pytest.raises(ParticleAnalysisError):
        marks(ce, EfficiencyFit())


@settings(max_examples=10, deadline=None)
@given(ce=sigmoid_efficiencies())
def test_fit_curve_is_the_fit_over_the_range(ce: CollectionEfficiency) -> None:
    """The curve runs over the range, is the fit function there and names d50."""
    assert ce.fit_function is not None
    low, high = ce.d_50 / 10, ce.d_50 * 10
    line = marks(ce, EfficiencyFit(diameter_range=(low, high)))[-1]

    assert isinstance(line, Line)
    x = np.asarray(line.x, dtype=float)

    assert x[0] == pytest.approx(low)
    assert x[-1] == pytest.approx(high)
    np.testing.assert_allclose(line.y, ce.fit_function(x))
    assert line.label is not None
    assert (
        f"d50 = {SIFormat.format(ce.d_50, 'm', 3, trailing_zeros=True)}" in line.label
    )


@settings(max_examples=5)
@given(ce=collection_efficiency())
def test_label_without_d50_when_the_fit_misses_half(ce: CollectionEfficiency) -> None:
    """A Gompertz fit that stays below 50 % is labeled without d50."""
    ce.fit_model = "gompertz"
    ce.fit_popt = np.array([3e-8, 0.4, 5.0, 0.0])
    ce.fit_function = lambda x: np.full_like(x, 0.3)
    ce.fit_r_squared = 0.5
    line = marks(ce, EfficiencyFit())[-1]

    assert line.label == "gompertz fit (R² = 0.500)"


def test_reversed_diameter_range_raises() -> None:
    """The lower diameter must be below the upper one."""
    with pytest.raises(ValidationError):
        EfficiencyFit(diameter_range=(1e-6, 1e-7))


@settings(max_examples=5)
@given(ce=collection_efficiency())
def test_x_axis_names_the_diameter_type(ce: CollectionEfficiency) -> None:
    """The x label is the diameter type of the result."""
    settings_ = CollectionEfficiencyPlot(ce).content().steps[0].settings
    x = next(s for s in settings_ if isinstance(s, Axis) and s.which == "x")

    assert x.label == f"{ce.diameter_type.capitalize()} Diameter"
