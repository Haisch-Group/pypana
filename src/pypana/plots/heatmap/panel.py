"""The data of the heatmap panel."""

from dataclasses import dataclass
from datetime import datetime

import numpy as np

from pypana.data.defs import DataType, DateTime64Array, FloatArray
from pypana.data.measurement import Measurement
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.transform import ValueTransform
from pypana.plots.base.types import Transform

PAUSE_FACTOR = 2
"""An interval longer than this many median intervals is a pause, which stays empty."""

SINGLE_COLUMN_WIDTH = np.timedelta64(1, "m")
"""The width of the column of a single measurement, which has no interval."""


@dataclass(frozen=True)
class HeatmapCells:
    """The columns of the heatmap, pauses included."""

    time_edges: DateTime64Array
    starts: tuple[datetime | None, ...]  # of each column, None: a pause
    values: FloatArray  # one row per bin, NaN in pauses


@dataclass(frozen=True)
class HeatmapPanel:
    """The measurements of the heatmap, in order of time."""

    measurements: tuple[Measurement, ...]
    data_type: DataType
    transform: Transform | None  # of the values

    def __post_init__(self) -> None:
        """Ensures that all measurements hold the quantity in the same bins.

        Raises:
            ParticleAnalysisError: If there is no measurement, or one lacks the quantity or has other bins.
        """
        if not self.measurements:
            raise ParticleAnalysisError("A heatmap needs at least one measurement.")

        first = self.measurements[0]

        for m in self.measurements:
            if self.data_type.quantity not in m.distributions:
                raise ParticleAnalysisError(
                    f"Measurement {m.scan_nr} has no {self.data_type.quantity.name.lower()} distribution."
                )

            if not np.array_equal(m.bin_boundaries, first.bin_boundaries):
                raise ParticleAnalysisError(
                    f"Measurement {m.scan_nr} has other diameter bins than measurement {first.scan_nr}."
                )

    @property
    def diameter_edges(self) -> FloatArray:
        """The bin edges, the same for all measurements."""
        return self.measurements[0].bin_boundaries

    def cells(self) -> HeatmapCells:
        """The columns of the measurements and the empty columns of pauses.

        A column lasts from the start of its measurement to the next start, the last one the median interval.
        """
        starts = np.array([m.time for m in self.measurements], dtype="datetime64[ms]")

        if len(starts) > 1:
            interval = np.median(np.diff(starts))
        else:
            interval = SINGLE_COLUMN_WIDTH

        ends = np.append(starts[1:], starts[-1] + interval)
        transform = ValueTransform(self.transform, self.data_type)
        empty = np.full(len(self.diameter_edges) - 1, np.nan)
        edges = [starts[0]]
        column_starts: list[datetime | None] = []
        columns = []

        for start, end, m in zip(starts, ends, self.measurements, strict=True):
            column_starts.append(m.time)
            columns.append(transform.apply(m[self.data_type], m))

            if end - start > PAUSE_FACTOR * interval:
                # the measurement lasts one interval, the rest of the pause stays empty
                edges.append(start + interval)
                column_starts.append(None)
                columns.append(empty)

            edges.append(end)

        return HeatmapCells(
            np.array(edges), tuple(column_starts), np.column_stack(columns)
        )
