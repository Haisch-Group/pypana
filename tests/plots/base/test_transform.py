"""Tests for pypana.plots.base.transform."""

import numpy as np
from data.strategies import populated_measurement
from hypothesis import given, settings

from pypana.data.defs import DataType
from pypana.data.measurement import Measurement
from pypana.plots.base.transform import ValueTransform

DATA_TYPE = DataType.parse("dN/dlogdp")


@settings(max_examples=20)
@given(m=populated_measurement(nonzero_total=True))
def test_relative_times_total_gives_the_values(m: Measurement) -> None:
    """Relative values times the total concentration are the values."""
    relative = ValueTransform("relative", DATA_TYPE).apply(m[DATA_TYPE], m)

    np.testing.assert_allclose(relative * m.total, m[DATA_TYPE])


@settings(max_examples=10)
@given(m=populated_measurement())
def test_function_and_none(m: Measurement) -> None:
    """A function is applied to the values, None keeps them."""
    values = m[DATA_TYPE]

    np.testing.assert_array_equal(
        ValueTransform(np.sqrt, DATA_TYPE).apply(values, m), np.sqrt(values)
    )
    assert ValueTransform(None, DATA_TYPE).apply(values, m) is values


def test_labels() -> None:
    """The label names the data type and the transform."""
    assert ValueTransform(None, DATA_TYPE).label == DATA_TYPE.axis_label()
    assert ValueTransform("relative", DATA_TYPE).label == "dN/dlogdp / N"
    assert ValueTransform(np.sqrt, DATA_TYPE).label == "f(dN/dlogdp)"
