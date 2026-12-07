"""Color cycles for plots, all with explicit colors."""

from dataclasses import dataclass
from typing import Annotated

import numpy as np
from annotated_types import Gt, MinLen

type ColorSpec = str | Annotated[tuple[str, ...], MinLen(1)]
"""One color or a cycle of colors, as hex codes."""


class ColorCycle:
    """Predefined color cycles."""

    RAINBOW = (
        "#96005a",
        "#0000c8",
        "#0019ff",
        "#0098ff",
        "#2cff96",
        "#97ff00",
        "#ffea00",
        "#ff6f00",
        "#ff0000",
    )
    """Rainbow colors."""

    VIRIDIS = (
        "#440154",
        "#482878",
        "#3e4989",
        "#31688e",
        "#26828e",
        "#1f9e89",
        "#35b779",
        "#6ece58",
        "#b5de2b",
        "#fde725",
    )
    """Viridis colors."""

    PLOTLY = (
        "#636efa",
        "#EF553B",
        "#00cc96",
        "#ab63fa",
        "#FFA15A",
        "#19d3f3",
        "#FF6692",
        "#B6E880",
        "#FF97FF",
        "#FECB52",
    )
    """The plotly default palette."""

    TAB10 = (
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
        "#17becf",
    )
    """The Tab10 palette (matplotlib default)."""

    FRAUNHOFER = (
        "#179c7d",
        "#005b7f",
        "#f58220",
        "#a6bbc8",
        "#7c154d",
        "#008598",
        "#39c1cd",
        "#b2d235",
    )
    """The Fraunhofer palette."""

    IBM = ("#648fff", "#785ef0", "#dc267f", "#fe6100", "#ffb000", "#000000")
    """The color blind safe palette of the IBM Design Library."""

    COLORFUL = (
        "#69085A",
        "#0F1B5F",
        "#00778A",
        "#007C30",
        "#679A1D",
        "#FFDC00",
        "#F9BA00",
        "#D64C13",
        "#C4071B",
        "#9C0D16",
    )
    """A rainbow like palette."""

    TOL3 = ("#0077bb", "#33bbee", "#009988", "#ee7733", "#cc3311", "#ee3377")
    """The vibrant color blind safe palette of Paul Tol, https://sronpersonalpages.nl/~pault/data/colourschemes.pdf."""

    TOL7 = (
        "#77aadd",
        "#99ddff",
        "#44bb99",
        "#bbcc33",
        "#aaaa00",
        "#eedd88",
        "#ee8866",
        "#ffaabb",
    )
    """The light color blind safe palette of Paul Tol, https://sronpersonalpages.nl/~pault/data/colourschemes.pdf."""

    WONG = (
        "#e69f00",
        "#56b4e9",
        "#009e73",
        "#f0e442",
        "#0072b2",
        "#d55e00",
        "#cc79a7",
        "#000000",
    )
    """The color blind safe palette of Bang Wong (2011), https://www.nature.com/articles/nmeth.1618."""

    @classmethod
    def rainbow(cls, n: Annotated[int, Gt(0)]) -> tuple[str, ...]:
        """N colors evenly spaced along the rainbow.

        Args:
            n: The number of colors.

        Returns:
            The colors.
        """
        return _gradient(cls.RAINBOW, n)

    @classmethod
    def viridis(cls, n: Annotated[int, Gt(0)]) -> tuple[str, ...]:
        """N colors evenly spaced along viridis.

        Args:
            n: The number of colors.

        Returns:
            The colors.
        """
        return _gradient(cls.VIRIDIS, n)


@dataclass(frozen=True)
class Auto:
    """A color of a cycle, assigned by key once all marks are collected."""

    cycle: tuple[str, ...]
    key: str


type Color = str | Auto
"""What marks accept."""


def _gradient(colors: tuple[str, ...], n: int) -> tuple[str, ...]:
    """N colors evenly spaced along the given colors."""
    rgb = np.array([list(bytes.fromhex(color[1:])) for color in colors])
    x = np.linspace(0, len(colors) - 1, n)
    mixed = [np.interp(x, range(len(colors)), channel) for channel in rgb.T]

    return tuple(f"#{bytes(c).hex()}" for c in np.rint(mixed).astype(np.uint8).T)
