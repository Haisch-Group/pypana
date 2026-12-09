"""The collection efficiency of a device over the particle diameter."""

from pypana.data.collection_efficiency import CollectionEfficiency
from pypana.plots.base.plot import Plot, PlotElement
from pypana.plots.base.settings import Axis
from pypana.plots.base.ticks import DIAMETER_TICKS
from pypana.plots.efficiency.elements import EfficiencyPoints


class CollectionEfficiencyPlot(Plot[CollectionEfficiency]):
    """The collection efficiency of a device over the particle diameter."""

    _result: CollectionEfficiency
    """The collection efficiency to show."""

    def __init__(self, result: CollectionEfficiency) -> None:
        """A plot of the collection efficiency in one panel.

        Args:
            result: The collection efficiency to show.
        """
        super().__init__(0)
        self._result = result

    def panel(self, row: int, col: int, items: tuple[int, ...]) -> CollectionEfficiency:
        """The collection efficiency."""
        return self._result

    def is_valid(self, item: int) -> bool:
        """Whether the item is the only one, the collection efficiency."""
        return item == 0

    def defaults(self) -> tuple[PlotElement[CollectionEfficiency], ...]:
        """The points and the diameter and efficiency axes."""
        return (
            EfficiencyPoints(),
            Axis(
                "x",
                label=f"{self._result.diameter_type.capitalize()} Diameter",
                scale="log",
                tick_format="~s",
                tick_suffix="m",
                tick_values=DIAMETER_TICKS,
            ),
            Axis("y", label="Collection Efficiency", from_zero=True),
        )
