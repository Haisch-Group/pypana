"""A slider for a placeholder value and the parsing of selections."""

from collections.abc import Sequence
from typing import Annotated

from pydantic import BeforeValidator

from pypana.plots.base.element import validated_dataclass


@validated_dataclass
class ParamSlider:
    """A slider for a placeholder value in the plot."""

    #: The values to browse; those the plot cannot show are skipped.
    values: Annotated[Sequence[int], BeforeValidator(lambda v: list(v))]  # noqa: PLW0108
    #: The name shown before the value.
    name: str | None = None


type Item = int | ParamSlider
"""One entry of a selection as explicit scan number or implicit slider value."""

type PanelContent = Item | tuple[Item, ...]
"""What each panel contains."""

type Selection = PanelContent | list[list[PanelContent]]
"""The panel matrix with contents."""

type Panels = tuple[tuple[tuple[Item, ...], ...], ...]
"""The items of each panel, row major."""


def to_panels(selection: Selection) -> Panels:
    """The items of each panel of a selection."""
    rows = selection if isinstance(selection, list) else [[selection]]

    return tuple(
        tuple(c if isinstance(c, tuple) else (c,) for c in row) for row in rows
    )


def find_param_from_slider(panels: Panels) -> ParamSlider | None:
    """The last slider in the panels, if any."""
    sliders = [
        i for row in panels for cell in row for i in cell if isinstance(i, ParamSlider)
    ]

    return sliders[-1] if sliders else None
