"""Tests for pypana.plots.base.ticks."""

import math

import numpy as np
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from pypana.plots.base.ticks import LogTicks, SIFormat

PREFIX_POWERS = {prefix: power for power, prefix in SIFormat.PREFIXES.items()}
DECADE = 10
positive = st.floats(min_value=1e-15, max_value=1e14)


@settings(max_examples=50)
@given(value=positive)
def test_si_format_round_trip(value: float) -> None:
    """The number times its prefix gives the value back."""
    text = SIFormat.format(value, "m", digits=12)
    number, prefix = text[:-1], ""

    if number[-1] in PREFIX_POWERS:
        number, prefix = number[:-1], number[-1]

    assert float(number) * 10.0 ** PREFIX_POWERS[prefix] == pytest.approx(value)


@settings(max_examples=50)
@given(value=positive)
def test_si_format_number_below_a_thousand(value: float) -> None:
    """The prefix keeps the number between 1 and 1000."""
    number = SIFormat.format(value, digits=12).rstrip("".join(PREFIX_POWERS))

    assert 1 <= float(number) < 1000 * (1 + 1e-12)


def mantissas(low: float, high: float) -> set[float]:
    """The first digits of the ticks from low to high, which must lie in between."""
    ticks = np.array(LogTicks.between(low, high))

    assert np.all((ticks >= low) & (ticks <= high))

    return set(np.round(ticks / 10.0 ** np.floor(np.log10(ticks)), 9))


@settings(max_examples=50)
@given(low=positive, factor=st.floats(min_value=DECADE, max_value=1e12))
def test_log_ticks_over_many_decades_are_powers_of_ten(
    low: float, factor: float
) -> None:
    """Over more than three decades only powers of ten are ticks."""
    high = low * factor
    assume(
        math.ceil(math.log10(high)) - math.floor(math.log10(low))
        > LogTicks.MAX_DECADES_WITH_STEPS
    )

    assert mantissas(low, high) == {1}


@settings(max_examples=50)
@given(low=positive, factor=st.floats(min_value=DECADE, max_value=DECADE**2))
def test_log_ticks_over_few_decades_are_1_2_and_5(low: float, factor: float) -> None:
    """Over one to three decades 1, 2 and 5 of each decade are ticks."""
    high = low * factor
    assume(
        math.ceil(math.log10(high)) - math.floor(math.log10(low))
        <= LogTicks.MAX_DECADES_WITH_STEPS
    )

    assert mantissas(low, high) == {1, 2, 5}


@settings(max_examples=50)
@given(value=positive, digits=st.integers(min_value=3, max_value=6))
def test_si_format_trailing_zeros_keep_all_digits(value: float, digits: int) -> None:
    """With trailing zeros the number has exactly the significant digits; from three on, as it stays below 1000."""
    text = SIFormat.format(value, digits=digits, trailing_zeros=True)
    number = text.rstrip("".join(PREFIX_POWERS))

    assert len(number.replace(".", "").lstrip("0")) == digits


@pytest.mark.parametrize(
    ("value", "text"),
    [(1e-6, "1.00µm"), (9.49e-7, "949nm"), (9.996e-7, "1.00µm"), (1.5e-8, "15.0nm")],
)
def test_si_format_examples(value: float, text: str) -> None:
    """Rounding up to the next prefix moves to that prefix."""
    assert SIFormat.format(value, "m", 3, trailing_zeros=True) == text
