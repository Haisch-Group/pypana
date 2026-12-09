"""Tests for pypana.plots.base.param."""

from hypothesis import given, settings
from hypothesis import strategies as st

from plots.strategies import selections
from pypana.plots.base.param import (
    ParamSlider,
    Selection,
    find_param_from_slider,
    to_panels,
)

KEYS = list(range(10))


@settings(max_examples=25)
@given(selection=selections(KEYS, slider=True))
def test_grid_keeps_its_shape_and_items(selection: Selection) -> None:
    """Each panel holds the items of its place in the grid."""
    assert isinstance(selection, list)
    panels = to_panels(selection)

    assert len(panels) == len(selection)

    for row, panel_row in zip(selection, panels, strict=True):
        for content, items in zip(row, panel_row, strict=True):
            assert items == (content if isinstance(content, tuple) else (content,))


@given(key=st.sampled_from(KEYS))
def test_single_key_is_one_panel(key: int) -> None:
    """A key alone is a grid of one panel."""
    assert to_panels(key) == (((key,),),)


def test_last_slider_wins() -> None:
    """With several sliders, the last one in row major order is used."""
    first, last = ParamSlider((1, 2)), ParamSlider((3, 4))

    assert find_param_from_slider(to_panels([[first, 1], [2, last]])) is last
    assert find_param_from_slider(to_panels([[1, 2]])) is None
