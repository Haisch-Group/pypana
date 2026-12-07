"""Tests for the validation of pypana.plots.base.settings."""

from datetime import datetime, timedelta

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from pypana.plots.base.settings import Axis, FigureSize, Spines
from pypana.plots.histograms.elements import Histogram

finite = st.floats(min_value=-1e12, max_value=1e12)


@settings(max_examples=25)
@given(low=finite, high=finite)
def test_axis_lim_order(low: float, high: float) -> None:
    """Number limits are accepted exactly when the lower one is below the upper one."""
    if low < high:
        assert Axis("x", lim=(low, high)).lim == (low, high)
    else:
        with pytest.raises(ValidationError):
            Axis("x", lim=(low, high))


@settings(max_examples=25)
@given(start=st.datetimes(), seconds=st.integers(min_value=-86400, max_value=86400))
def test_axis_datetime_lim_order(start: datetime, seconds: int) -> None:
    """Date limits are accepted exactly when the lower one is earlier."""
    end = start + timedelta(seconds=seconds)

    if seconds > 0:
        assert Axis("x", lim=(start, end)).lim == (start, end)
    else:
        with pytest.raises(ValidationError):
            Axis("x", lim=(start, end))


def test_axis_mixed_lim_raises() -> None:
    """A number and a date are no limits."""
    with pytest.raises(ValidationError):
        Axis("x", lim=(0.0, datetime(2026, 1, 1)))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("show", "valid"),
    [
        (("left", "bottom"), True),
        (("left", "right", "bottom", "top"), True),
        (("top",), False),
        (("right", "bottom"), False),
    ],
)
def test_spines_mirror_only_with_their_side(show: tuple[str, ...], valid: bool) -> None:
    """Top needs bottom and right needs left."""
    if valid:
        Spines(show=show)  # type: ignore[arg-type]
    else:
        with pytest.raises(ValidationError):
            Spines(show=show)  # type: ignore[arg-type]


@settings(max_examples=10)
@given(width=st.floats(max_value=0.0, allow_nan=False))
def test_positive_fields_reject_zero_and_below(width: float) -> None:
    """Sizes must be positive."""
    with pytest.raises(ValidationError):
        FigureSize(width, 100)


@settings(max_examples=10)
@given(alpha=st.floats(min_value=1.0, exclude_min=True, allow_infinity=False))
def test_fractions_reject_above_one(alpha: float) -> None:
    """Opacities lie between 0 and 1."""
    with pytest.raises(ValidationError):
        Histogram(alpha=alpha)


def test_lists_are_rejected_where_tuples_are_expected() -> None:
    """A list could change after +, so only tuples are accepted."""
    with pytest.raises(ValidationError):
        Axis("x", tick_values=[1.0, 2.0])  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        Histogram(colors=["#000000"])  # type: ignore[arg-type]
