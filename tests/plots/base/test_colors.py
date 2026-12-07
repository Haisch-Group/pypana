"""Tests for pypana.plots.base.colors."""

from hypothesis import given, settings
from hypothesis import strategies as st

from pypana.plots.base.colors import ColorCycle


def test_rainbow_of_its_length_is_the_cycle() -> None:
    """Nine rainbow colors are the explicit rainbow colors."""
    assert ColorCycle.rainbow(len(ColorCycle.RAINBOW)) == ColorCycle.RAINBOW


@settings(max_examples=25)
@given(n=st.integers(min_value=2, max_value=300))
def test_gradients_keep_their_ends(n: int) -> None:
    """N colors are returned, from the first to the last explicit color."""
    for colors, gradient in (
        (ColorCycle.RAINBOW, ColorCycle.rainbow(n)),
        (ColorCycle.VIRIDIS, ColorCycle.viridis(n)),
    ):
        assert len(gradient) == n
        assert gradient[0] == colors[0]
        assert gradient[-1] == colors[-1]
