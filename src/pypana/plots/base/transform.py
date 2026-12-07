"""The transform of plotted values."""

from dataclasses import dataclass

from pypana.data.defs import DataType, FloatArray
from pypana.data.measurement import Measurement
from pypana.plots.base.types import Transform


@dataclass(frozen=True)
class ValueTransform:
    """A transform of the values of a data type."""

    transform: Transform | None
    data_type: DataType

    @property
    def label(self) -> str:
        """The axis label of the transformed values."""
        match self.transform:
            case None:
                return self.data_type.axis_label()
            case "relative":
                return f"{self.data_type} / {self.data_type.quantity.value}"
            case _:
                return f"f({self.data_type})"

    def apply(self, values: FloatArray, measurement: Measurement) -> FloatArray:
        """The values transformed; relative divides by the total of the measurement."""
        match self.transform:
            case None:
                return values
            case "relative":
                return values / measurement[self.data_type.quantity].total
            case _:
                return self.transform(values)
