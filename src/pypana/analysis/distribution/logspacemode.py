"""Base class for modes defined on the log10 particle diameter."""

from abc import abstractmethod
from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray

from pypana.analysis.distribution.fit import Fit


class LogSpaceMode(Fit):
    r"""A single mode, defined as a distribution of :math:`u = \log_{10}(d_p)` scaled to area ``n``."""

    _n: np.floating

    def __init__(self, n: np.floating) -> None:
        """A single mode.

        Args:
            n: Area scaling. For one single mode the :meth:`pypana.data.size_distribution.SizeDistribution.total`.
        """
        self._n = n

    @classmethod
    @abstractmethod
    def bounds(cls, max_width: float) -> tuple[list[float], list[float]]:
        """Lower and upper bounds of the fit parameters.

        Args:
            max_width: Maximum width in decades.

        Returns:
            The lower and the upper bounds.
        """
        ...

    @classmethod
    @abstractmethod
    def start(cls, n: float, u: float, width: float) -> list[float]:
        r"""Initial fit parameters.

        Args:
            n: Area scaling.
            u: Position of the mode in :math:`\log_{10}(d_p / \text{m})`.
            width: Width of the mode in decades.

        Returns:
            The initial parameters.
        """
        ...

    @classmethod
    @abstractmethod
    def from_params(cls, params: Sequence[float]) -> "LogSpaceMode":
        """The mode from fit parameters.

        Args:
            params: The fit parameters.

        Returns:
            The mode.
        """
        ...

    @property
    @abstractmethod
    def params(self) -> list[float]:
        """The fit parameters of this mode, in the order used by :meth:`from_params`."""
        ...

    @classmethod
    @abstractmethod
    def binned(
        cls,
        u_lower: NDArray[np.float64],
        u_upper: NDArray[np.float64],
        params: Sequence[float],
    ) -> NDArray[np.float64]:
        r"""Content per bin for fit parameters.

        Args:
            u_lower: Lower bin edges in :math:`\log_{10}(d_p / \text{m})`.
            u_upper: Upper bin edges in :math:`\log_{10}(d_p / \text{m})`.
            params: The fit parameters.

        Returns:
            The content of each bin.
        """
        ...

    @property
    def total(self) -> np.floating:
        """Content of this mode, which is the area under its dX/dlogdp."""
        return self._n

    @abstractmethod
    def _cdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The cumulative distribution function of :math:`u = \log_{10}(d_p)`, normalized to one.

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`F_u(u)`
        """
        ...

    @abstractmethod
    def _pdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The probability density function of :math:`u = \log_{10}(d_p)`, integrating to one.

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`f_u(u)`, the density per decade.
        """
        ...

    @property
    @abstractmethod
    def _peak_u(self) -> float:
        r"""The :math:`\log_{10}(d_p)` of the maximum of :math:`f_u`."""
        ...

    def cdf(self, x: ArrayLike) -> NDArray[np.float64]:
        r"""The cumulative distribution function evaluated at x, normalized to one.

        :math:`F(d_p) = F_u(\log_{10} d_p)`, which is 0 for :math:`d_p \le 0`.

        The area of this mode is :attr:`total`.

        Args:
            x: :math:`d_p`

        Returns:
            F(x)
        """
        d_p = np.asarray(x, dtype=float)

        with np.errstate(divide="ignore", invalid="ignore"):
            values = self._cdf_u(np.log10(d_p))

        return np.asarray(np.where(d_p > 0, values, 0.0), dtype=float)

    def pdf(self, x: ArrayLike) -> NDArray[np.float64]:
        r"""The probability density function evaluated at x, integrating to one.

        :math:`f(d_p) = f_u(\log_{10} d_p) / (d_p \ln 10)`, which is 0 for :math:`d_p \le 0`.

        The area of this mode is :attr:`total`.

        Args:
            x: :math:`d_p`

        Returns:
            f(x)
        """
        d_p = np.asarray(x, dtype=float)

        with np.errstate(divide="ignore", invalid="ignore"):
            values = self._pdf_u(np.log10(d_p)) / (d_p * np.log(10))

        return np.asarray(np.where(d_p > 0, values, 0.0), dtype=float)

    @property
    def peak(self) -> tuple[np.floating, np.floating]:
        r"""d_p and delta_dlogdp of this mode's maximum."""
        height = self._n * self._pdf_u(np.asarray(self._peak_u, dtype=float))

        return np.float64(10.0**self._peak_u), np.float64(height)
