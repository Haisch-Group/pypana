"""Shared Hypothesis strategies for plot test data."""

from hypothesis import strategies as st
from hypothesis.strategies import DrawFn

from pypana.plots.base.param import PanelContent, ParamSlider, Selection

hex_colors = st.integers(min_value=0, max_value=0xFFFFFF).map(lambda v: f"#{v:06x}")
color_cycles = st.lists(hex_colors, min_size=1, max_size=10).map(tuple)


@st.composite
def selections(
    draw: DrawFn,
    keys: list[int],
    *,
    max_rows: int = 3,
    max_cols: int = 3,
    slider: bool = False,
    invalid_keys: list[int] | None = None,
) -> Selection:
    """A grid of panels holding some of the keys, with a slider in one panel if wanted.

    Args:
        keys: The keys the panels hold.
        max_rows: Upper bound on the number of rows.
        max_cols: Upper bound on the number of columns.
        slider: When ``True``, one panel also holds a slider over the keys.
        invalid_keys: Keys the slider holds besides the valid ones.
    """
    rows = draw(st.integers(min_value=1, max_value=max_rows))
    cols = draw(st.integers(min_value=1, max_value=max_cols))
    panel = st.lists(st.sampled_from(keys), min_size=1, max_size=3).map(tuple)
    grid: list[list[PanelContent]] = [
        [draw(panel) for _ in range(cols)] for _ in range(rows)
    ]

    if slider:
        values = draw(st.permutations([*keys, *(invalid_keys or [])]))
        row = draw(st.integers(min_value=0, max_value=rows - 1))
        col = draw(st.integers(min_value=0, max_value=cols - 1))
        content = grid[row][col]
        items = content if isinstance(content, tuple) else (content,)
        grid[row][col] = (*items, ParamSlider(values, "Key"))

    return grid
