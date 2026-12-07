"""Definition of a dataclass for instrument output.

This module provides a class to store the data and perform calculations on it
"""

import contextlib
import copy
from collections.abc import Callable, Hashable, Sequence
from pathlib import Path
from textwrap import dedent
from typing import Annotated, Any, ClassVar, Literal, Self, overload

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from rich import inspect
from scipy.optimize import curve_fit
from tqdm import tqdm

from pypana.analysis.distribution import (
    DistributionFit,
    LogNormalMode,
    LogSpaceMode,
)
from pypana.console import console
from pypana.data.collection_efficiency import CollectionEfficiency
from pypana.data.defs import DataType, DataTypeLike, FloatArray, Quantity
from pypana.data.defs.data_type_str import DataTypeStr
from pypana.data.exceptions.invalid_index_error import InvalidIndexError
from pypana.data.measurement import Measurement
from pypana.exceptions.incompatible_argument_error import IncompatibleArgumentError
from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.param import Selection
from pypana.plots.base.types import Transform, ValueFunction
from pypana.plots.heatmap.plot import HeatmapPlot
from pypana.plots.histograms.matrix import HistogramMatrix
from pypana.plots.timeseries.plot import TimeSeriesPlot
from pypana.utils.debug import Debuggable


class InstrumentData(BaseModel, Debuggable):
    """Data class for instrument data."""

    model_config = {"arbitrary_types_allowed": True}

    measurements: dict[int, Measurement] = Field(
        default_factory=dict,
        description="List of measurement data to include in the analysis",
    )

    device_name: str = Field(
        default="",
        description="Name of the device the data was measured on",
    )

    file_path: Path | None = Field(
        default=None,
        description="Path to the imported measurement file",
    )

    other_info: dict[Hashable, Any] = Field(
        default_factory=dict,
        description="Other info about the measurements that might be required.",
    )

    outline_fit: tuple[Quantity, LogNormalMode] | None = Field(
        default=None,
        description="The outline fit over all measurements and the quantity it was fitted on.",
    )

    MIN_OUTLINE_POINTS: ClassVar[int] = 5

    def __len__(self) -> int:
        return len(self.measurements)

    @overload
    def __getitem__(self, index: int) -> Measurement: ...

    @overload
    def __getitem__(self, index: slice) -> Self: ...

    @overload
    def __getitem__(self, index: Quantity) -> Self: ...  # type: ignore[overload-overlap]  # a Quantity never equals a DataTypeStr

    @overload
    def __getitem__(self, index: DataType | DataTypeStr) -> FloatArray: ...

    @overload
    def __getitem__(self, index: str) -> FloatArray | Self: ...

    def __getitem__(
        self, index: int | slice | DataTypeLike | str
    ) -> Measurement | Self | FloatArray:
        if isinstance(index, int):
            return self.measurements[index]

        if isinstance(index, slice):
            try:
                scan_nrs = list(self.measurements.keys())[index]

                return self.keep_measurements(scan_nrs, inplace=False, verbose=False)

            except InvalidIndexError as e:
                raise ValueError(
                    "Unexpected indices. If the Measurements are currently not contiguous,"
                    "call `reindex()` first."
                ) from e

        if isinstance(index, Quantity):
            return self._filtered(index)

        if isinstance(index, str):
            try:
                quantity = Quantity(index)
            except ValueError:
                quantity = None

            if quantity is not None:
                return self._filtered(quantity)

        if isinstance(index, (DataType, str)):
            return self.matrix(index)

        raise TypeError(f"Cannot index InstrumentData with {type(index).__name__!r}.")

    def _filtered(self, quantity: Quantity) -> Self:
        """A new InstrumentData with every measurement filtered to one quantity."""
        filtered = {k: m[quantity] for k, m in self.measurements.items()}

        return self.__class__(
            measurements=filtered,
            device_name=self.device_name,
            file_path=self.file_path,
        )

    def matrix(self, data_type: DataType | str) -> FloatArray:
        """Stack one binned data type across all measurements into a 2-D array.

        Args:
            data_type: A binned data type: ``"dN"``, ``"dV/dlogdp"``, or a ``DataType``.
                Bare quantities are not accepted here; index with a ``Quantity`` to filter.
                An unknown string raises ``ValueError``.

        Returns:
            A ``(n_scans × n_bins)`` array; row ``i`` is the ``i``-th measurement's values,
            in insertion order.

        Raises:
            ValueError: If there are no measurements, or they don't share a bin count.
            KeyError: If a measurement has no size distribution (time-series only).
            NotImplementedError: If a measurement would need to derive the quantity.
        """
        if not self.measurements:
            raise ValueError("No measurements to build a matrix from.")

        requested = DataType.parse(data_type)
        rows = [m[requested] for m in self.measurements.values()]

        widths = {row.size for row in rows}
        if len(widths) != 1:
            raise ValueError(
                f"Measurements have differing bin counts {sorted(widths)}; "
                "cannot stack into a matrix."
            )

        return np.array(rows, dtype=float)

    def apply(self, f: Callable[[Self], Self]) -> Self:
        """Applies a function to this InstrumentData object.

        Args:
            f: The function or lambda to apply.

        Returns:
            The output of the supplied function.
        """
        return f(self)

    def mapply(self, f: Callable[[Measurement], Measurement]) -> Self:
        """Applies a function all contained Measurements.

        Args:
            f: The function or lambda to apply.

        Returns:
            Itself with modified Measurements.

        Note:
            This operation is inplace in regard to the InstrumentData object.
        """
        _measurements = {k: f(v) for k, v in self.measurements.items()}
        self.measurements = _measurements

        return self

    def permute(self, p: list[int]) -> Self:
        """Permutes the order of Measurements.

        Args:
            p: The permutation list where the position of a listed index is its new index.

        Returns:
            Itself with permuted Measurements.
        """
        if not set(p).issubset(set(self.measurements.keys())):
            raise ValueError(
                f"Unexpected indices: {set(p) - set(self.measurements.keys())}"
            )

        _measurements: dict[int, Measurement] = {}
        for new, old in enumerate(p, start=0):
            _measurements[new] = self.measurements[old]

        self.measurements = _measurements
        return self

    def reindex(self) -> Self:
        """Re-indexes the InstrumentData object.

        Returns:
            Itself, but with contiguous Measurement keys ranging from `0..(len(measurements)-1)`
        """
        p = list(self.measurements.keys())
        return self.permute(p)

    def info(self, *, verbose: bool = False) -> None:  # pragma: no cover
        """Prints the state of the instrument data."""
        scan_numbers = list(self.measurements.keys())

        if not scan_numbers:
            console.print("[bold]No Analyzable Measurements![/bold]\n")
        else:
            first_scan = scan_numbers[0]
            last_scan = scan_numbers[-1]
            first_scan_time = self.measurements[first_scan].time
            last_scan_time = self.measurements[last_scan].time

            console.print(
                f"[bold]Analyzable Measurements:[/bold]\n"
                f"[cyan]{len(scan_numbers)}[/cyan] measurements ([cyan]{first_scan}[/cyan] → [cyan]{last_scan}[/cyan])\n"
                f"between [magenta]{first_scan_time:%Y-%m-%d %H:%M:%S}[/magenta] and "
                f"[magenta]{last_scan_time:%Y-%m-%d %H:%M:%S}[/magenta] "
                f"(Duration: [magenta]{last_scan_time - first_scan_time}[/magenta])"
            )

        console.print(self.other_info)

        if verbose:
            inspect(self)

    def summary(self) -> pd.DataFrame:
        """A debug DataFrame with one row per measurement.

        Index is the measurement key. Columns are the keys of ``Measurement.summary()``.

        Returns:
            The overview DataFrame.
        """
        rows = {key: m.summary() for key, m in self.measurements.items()}
        return pd.DataFrame.from_dict(rows, orient="index")

    def keep_measurements(  # noqa: PLR0912
        self,
        scan_nrs: Annotated[int | list[int] | range, Field(min_length=1)],
        *,
        inplace: bool = True,
        deepcopy: bool = False,
        verbose: bool = True,
    ) -> Self:
        """Select a subset of measurements bases on indices.

        Args:
            scan_nrs (int | list[int] | range): Indices to select. All have to be valid and not duplicates.
            inplace (bool, optional): Whether to modify the data in this instance. Defaults to `True``
            deepcopy (bool, optional): Whether to deepcopy the data in this instance. Defaults to ``False``.
                If ``True``, it has precedence over inplace.
            verbose (bool, optional): Whether to output textual hints. Defaults to True.

        Raises:
            ~pypana.exceptions.InvalidIndexError: If the indices provided are invalid.

        Note:
            inplace=False will not deepcopy the measurement data itself. Its modifications will be reflected in the
            newly returned object.
            Ranges can include empty measurement indices or go beyond the actual measurement
            scan numbers, as long as they are lower bounded by 0 and no duplicates exist.
        """
        valid_scan_nrs: list[int] | range

        if isinstance(scan_nrs, int):
            if scan_nrs < 0:
                raise InvalidIndexError(
                    message="Negative scan number given.", invalid_indices=[scan_nrs]
                )
            if scan_nrs not in self.measurements:
                raise InvalidIndexError(
                    message="Scan number doesn't exist.", invalid_indices=[scan_nrs]
                )

            valid_scan_nrs = [scan_nrs]
        else:
            if min(scan_nrs) < 0:
                raise InvalidIndexError(
                    message="Negative scan numbers given.",
                    invalid_indices=[x for x in scan_nrs if x < 0],
                )

            if isinstance(scan_nrs, list):
                if len(scan_nrs) != len(set(scan_nrs)):
                    raise InvalidIndexError(
                        message="Duplicate scan numbers given.",
                        invalid_indices=[
                            x for x in set(scan_nrs) if scan_nrs.count(x) > 1
                        ],
                    )

                missing_scan_nrs = set(scan_nrs) - set(self.measurements.keys())
                if missing_scan_nrs:
                    raise InvalidIndexError(
                        message="Some scan numbers don't exist. Use `range()` instead.",
                        invalid_indices=list(missing_scan_nrs),
                    )

            valid_scan_nrs = scan_nrs

        selected_measurements: dict[int, Measurement] = {
            i: self.measurements[i] for i in valid_scan_nrs if i in self.measurements
        }

        if not selected_measurements:
            raise InvalidIndexError(
                "No valid measurements found for the given scan numbers.",
                invalid_indices=[],
            )

        if verbose:
            selected_ordered = sorted(selected_measurements.keys())

            first = selected_measurements[selected_ordered[0]]
            last = selected_measurements[selected_ordered[-1]]

            console.print(
                dedent(f"""\
                [bold]Selected Measurements:[/bold]
                 [Scan [cyan]{first.scan_nr}[/cyan] at time [magenta]{first.time:%Y-%m-%d %H:%M:%S}[/magenta]] \\
                 → [Scan [cyan]{last.scan_nr}[/cyan] at time [magenta]{last.time:%Y-%m-%d %H:%M:%S}[/magenta]]
            """)
            )

        if deepcopy:
            return self.__class__(
                measurements=copy.deepcopy(selected_measurements),
                device_name=copy.deepcopy(self.device_name),
                file_path=copy.deepcopy(self.file_path),
            )

        if inplace:
            self.measurements = selected_measurements
            return self

        return self.__class__(
            measurements=selected_measurements,
            device_name=self.device_name,
            file_path=self.file_path,
        )

    def cut(self, d: tuple[float, float]) -> Self:
        """Sets bins with midpoint diameter outside the lower and higher bound to zero.

        Args:
            d (tuple[float, float]): The boundaries in (lower, higher)

        Returns:
            Itself, after applying the changes


        Note:
            This operation is inplace.
        """
        self.outline_fit = None

        return self.mapply(lambda m: m.cut(d))

    def fit(
        self,
        *,
        outline: bool = False,
        modes: int | None = 1,
        families: Sequence[type[LogSpaceMode]] = (LogNormalMode,),
        loss: Literal["linear", "soft_l1", "huber", "cauchy", "arctan"] = "linear",
        outlier_scale: float = 0.05,
    ) -> DistributionFit | None:
        """Fits the function to the all :class:`pypana.data.size_distribution.SizeDistribution` of the Measurement.

        The model is fitted against the contents of each bin.
        Bins holding ``NaN`` are treated as missing and are ignored.

        Args:
            outline: Treat the peak of each :class:`pypana.data.size_distribution.SizeDistribution` as one data point
                to fit an outline lognormal over multiple SizeDistributions together. Failed fits are ignored in this case.
            modes: Number of modes to fit or ``None`` to autodetect it with BIC. For vastly different measurement results,
                it is advised to automatically detect the number of modes with ``modes=None``.
            families: The mode classes to fit.
            loss: The residual loss function used for fitting. If ``"linear"`` becomes unstable, try ``"soft_l1"``.
            outlier_scale: Residual relative magnitude at which a bin is treated as outlier.
                Ignored for ``loss="linear"``.

        Returns:
            The fit if ``outline=True`` was selected.

        Raises:
            ParticleAnalysisError: If no :class:`pypana.data.measurement.Measurement` is present.
        """
        if outline:
            quantities = {
                q for m in self.measurements.values() for q in m.distributions
            }

            if len(quantities) != 1:
                raise IncompatibleArgumentError(
                    message="Outline may only depend on one type of quantity"
                )

            (quantity,) = quantities

            self.fit(
                loss=loss,
                outlier_scale=outlier_scale,
            )

            peaks: list[tuple[np.floating, np.floating]] = [
                _fit.peak
                for m in self.measurements.values()
                if isinstance(
                    _fit := m.distributions[quantity].distribution_fit, LogNormalMode
                )
            ]

            if len(peaks) < self.MIN_OUTLINE_POINTS:
                raise ParticleAnalysisError("Not enough supports for outline!")

            d_p, heights = np.array(peaks).T

            def outline_func(
                x: FloatArray,
                amplitude: np.floating,
                sigma: np.floating,
                mu: np.floating,
            ) -> FloatArray:
                return np.asarray(
                    amplitude * np.exp(-((np.log10(x) - mu) ** 2) / (2 * sigma**2)),
                    dtype=float,
                )

            popt, _ = curve_fit(
                outline_func,
                d_p,
                heights,
                p0=[
                    heights.max(),
                    np.log10(1.25),
                    float(np.log10(d_p[int(np.argmax(heights))])),
                ],
                bounds=([0.0, 1e-6, -np.inf], [np.inf, np.inf, np.inf]),
                loss=loss,
                f_scale=outlier_scale * float(heights.max()),
                maxfev=50_000,
            )
            amplitude, sigma, mu = popt

            outline_fit = LogNormalMode.from_log10(
                n=amplitude * sigma * np.sqrt(2 * np.pi),
                sigma=sigma,
                mu=mu,
            )
            self.outline_fit = (quantity, outline_fit)

            return outline_fit

        for measurement in tqdm(self.measurements.values()):
            with contextlib.suppress(ParticleAnalysisError, RuntimeError):
                measurement.fit(
                    modes=modes,
                    families=families,
                    loss=loss,
                    outlier_scale=outlier_scale,
                )

        return None

    def histogram(
        self,
        m: Selection,
        data_type: DataTypeLike,
        transform: Transform | None = None,
    ) -> HistogramMatrix:
        """The histograms of the selected measurements, to show, save or extend with +.

        Args:
            m: The measurement keys of each panel, row major; a ParamSlider adds a slider.
            data_type: The data type, e.g. "dN/dlogdp".
            transform: "relative" divides by the total concentration; a callable transforms the values.

        Returns:
            The plot.
        """
        return HistogramMatrix(self.measurements, m, data_type, transform)

    def heatmap(
        self,
        m: tuple[int, ...] | range,
        data_type: DataTypeLike,
        transform: Transform | None = None,
    ) -> HeatmapPlot:
        """The values of the selected measurements over time and diameter, to show, save or extend with +.

        Args:
            m: The measurement keys.
            data_type: The data type, e.g. "dN/dlogdp".
            transform: "relative" divides by the total concentration; a callable transforms the values.

        Returns:
            The plot.
        """
        return HeatmapPlot(self.measurements, m, data_type, transform)

    def time_series(
        self,
        m: tuple[int, ...] | range,
        quantity: Quantity,
        transform: ValueFunction | None = None,
    ) -> TimeSeriesPlot:
        """The series of the selected measurements over time, to show, save or extend with +.

        Args:
            m: The measurement keys.
            quantity: The quantity of the series, e.g. Quantity.NUMBER.
            transform: A function of the values.

        Returns:
            The plot.
        """
        return TimeSeriesPlot(self.measurements, m, quantity, transform)

    def collection_efficiency(
        self,
        m: tuple[int, int] | range | slice | None = None,
        *,
        dp_type: Quantity = Quantity.NUMBER,
        diameter: Literal["median", "geometric_mean"] = "geometric_mean",
    ) -> CollectionEfficiency:
        """Computes the collection efficiency from consecutive (upstream, downstream) pairs.

        Args:
            m (tuple[int, int] | range | slice | None): The measurement pairs. Defaults to
                ``None``, which uses *all* measurements in insertion order as consecutive
                ``(up, down)`` pairs (the total count must be even and ≥ 2). A ``tuple``
                ``(lo, hi)`` selects all scan numbers ``s`` with ``lo ≤ s ≤ hi`` and pairs
                them consecutively. A ``range`` or ``slice`` selects consecutive
                measurements by *position* in ``self.measurements``. All selections must
                yield an even, ≥ 2 count. Use ``permute()`` beforehand to arrange them.
            dp_type (Quantity): The quantity to analyze. Defaults to Quantity.NUMBER.
            diameter (str): Which diameter to use. Defaults to ``geometric_mean``.

        Returns:
            The ``CollectionEfficiency`` result, to fit with ``fit_collection_efficiency``
            and to show with ``CollectionEfficiencyPlot``.

        Raises:
            ~pypana.exceptions.InvalidIndexError: If any scan number is not present.
            ValueError: If the input shape is invalid or an upstream total concentration is 0.
        """
        keys = list(self.measurements.keys())

        if m is None:
            scan_nrs = keys
            if len(scan_nrs) == 0 or len(scan_nrs) % 2 != 0:
                raise ValueError(
                    f"Cannot pair all measurements: need an even, ≥ 2 number, "
                    f"got {len(scan_nrs)}."
                )

        elif isinstance(m, tuple):
            lo, hi = m
            if lo > hi:
                raise ValueError(
                    f"Tuple bounds must satisfy lower ≤ upper, got ({lo}, {hi})."
                )

            scan_nrs = [s for s in keys if lo <= s <= hi]
            if not scan_nrs:
                raise InvalidIndexError(
                    message=f"No scans in bound range [{lo}, {hi}].",
                    invalid_indices=[],
                )

            if len(scan_nrs) == 0 or len(scan_nrs) % 2 != 0:
                raise ValueError(
                    f"Bound selection [{lo}, {hi}] yielded {len(scan_nrs)} scans; "
                    f"need an even, ≥ 2 number."
                )

        elif isinstance(m, (range, slice)):
            try:
                scan_nrs = keys[m] if isinstance(m, slice) else [keys[i] for i in m]
            except IndexError as e:
                raise InvalidIndexError(
                    message=f"Position out of range for {len(keys)} measurements.",
                    invalid_indices=[],
                ) from e
            if len(scan_nrs) == 0 or len(scan_nrs) % 2 != 0:
                raise ValueError(
                    f"Selection must have an even, ≥ 2 number of measurements, got {len(scan_nrs)}."
                )

        else:
            raise TypeError(
                f"Expected None, tuple, range, or slice, got {type(m).__name__}."
            )

        ups, downs = scan_nrs[0::2], scan_nrs[1::2]

        n_ups = np.array([float(self.measurements[s].total) for s in ups])
        n_downs = np.array([float(self.measurements[s].total) for s in downs])
        if np.any(n_ups == 0):
            raise ValueError(
                "Upstream measurement has zero total concentration; η is undefined."
            )

        raw_measurements = [
            self.measurements[s].distributions[dp_type].median
            if diameter == "median"
            else self.measurements[s].distributions[dp_type].geo_mean
            for s in ups
        ]
        return CollectionEfficiency(
            d_p=np.array(raw_measurements, dtype=float),
            eta=1.0 - n_downs / n_ups,
            upstream_scan_nrs=ups,
            downstream_scan_nrs=downs,
            diameter_type=self.measurements[ups[0]].diameter_type,
        )
