"""LogNormalMode class for a single lognormal fit."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from scipy.special import ndtr

from pypana.analysis.distribution.logspacemode import LogSpaceMode


class LogNormalMode(LogSpaceMode):
    r"""A lognormal mode."""

    _sigma: np.floating
    _mu: np.floating

    def __init__(
        self, n: np.floating, geo_mean: np.floating, geo_std_dev: np.floating
    ) -> None:
        """A single lognormal mode.

        Args:
            n: Area scaling. For one single mode the :meth:`pypana.data.size_distribution.SizeDistribution.total`.
            geo_mean: Geometric mean diameter of the mode [m] (median and the position of its peak).
            geo_std_dev: Geometric standard deviation of the mode. 1.0 is monodisperse.

        Raises:
            ValueError: If the geometric mean is not positive or the geometric standard deviation is not larger than 1.
        """
        if geo_mean <= 0:
            raise ValueError(f"The geometric mean must be positive, got {geo_mean}.")

        if geo_std_dev <= 1:
            raise ValueError(
                f"The geometric standard deviation must be larger than 1, got {geo_std_dev}."
            )

        super().__init__(n)
        self._mu = np.log10(geo_mean)
        self._sigma = np.log10(geo_std_dev)

    @classmethod
    def from_log10(
        cls, n: np.floating, mu: np.floating, sigma: np.floating
    ) -> "LogNormalMode":
        r"""A lognormal mode from the log10 parameters that the fit works with.

        Args:
            n: Area scaling.
            mu: Position of the mode in :math:`\log_{10}(d_p / \text{m})`.
            sigma: Width of the mode in decades, :math:`\sigma = \log_{10}(\text{GSD})`.

        Returns:
            The mode.
        """
        return cls(n=n, geo_mean=10.0**mu, geo_std_dev=10.0**sigma)

    @classmethod
    def bounds(cls, max_width: float) -> tuple[list[float], list[float]]:
        """Lower and upper bounds of the fit parameters n, sigma and mu.

        Args:
            max_width: Maximum sigma in decades.

        Returns:
            The lower and the upper bounds.
        """
        return [0.0, 1e-6, -np.inf], [np.inf, max_width, np.inf]

    @classmethod
    def start(cls, n: float, u: float, width: float) -> list[float]:
        r"""Initial fit parameters n, sigma and mu.

        Args:
            n: Area scaling.
            u: Position of the mode in :math:`\log_{10}(d_p / \text{m})`.
            width: Width of the mode in decades.

        Returns:
            The initial parameters.
        """
        return [n, width, u]

    @classmethod
    def from_params(cls, params: Sequence[float]) -> "LogNormalMode":
        """The mode from the fit parameters n, sigma and mu.

        Args:
            params: The fit parameters.

        Returns:
            The mode.
        """
        n, sigma, mu = params

        return cls.from_log10(
            n=np.float64(n), mu=np.float64(mu), sigma=np.float64(sigma)
        )

    @classmethod
    def binned(
        cls,
        u_lower: NDArray[np.float64],
        u_upper: NDArray[np.float64],
        params: Sequence[float],
    ) -> NDArray[np.float64]:
        r"""Content per bin for the fit parameters n, sigma and mu.

        Args:
            u_lower: Lower bin edges in :math:`\log_{10}(d_p / \text{m})`.
            u_upper: Upper bin edges in :math:`\log_{10}(d_p / \text{m})`.
            params: The fit parameters.

        Returns:
            The content of each bin.
        """
        n, sigma, mu = params

        return np.asarray(
            n * (ndtr((u_upper - mu) / sigma) - ndtr((u_lower - mu) / sigma)),
            dtype=float,
        )

    @property
    def params(self) -> list[float]:
        """The fit parameters n, sigma and mu of this mode."""
        return [float(self._n), float(self._sigma), float(self._mu)]

    @property
    def sigma(self) -> np.floating:
        """Width of this mode in decades, which is the log10 of its geometric standard deviation."""
        return self._sigma

    @property
    def mu(self) -> np.floating:
        """Position of this mode in log10 of the diameter in meters."""
        return self._mu

    @property
    def geo_mean(self) -> np.floating:
        """Geometric mean diameter of this mode [m]."""
        return np.float64(10.0**self._mu)

    @property
    def geo_std_dev(self) -> np.floating:
        """Geometric standard deviation of this mode."""
        return np.float64(10.0**self._sigma)

    def _cdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The normal cumulative distribution function.

        .. math::
            F_u(u) = \frac{1}{2} \left[ 1 + erf \left( \frac{u - \mu}{\sigma \sqrt{2}} \right) \right]

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`F_u(u)`
        """
        return np.asarray(ndtr((u - self._mu) / self._sigma), dtype=float)

    def _pdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The normal probability density function.

        .. math::
            f_u(u) = \frac{1}{\sigma \sqrt{2 \pi}} \exp\left( -\frac{(u - \mu)^2}{2 \sigma^2} \right)

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`f_u(u)`
        """
        z = (u - self._mu) / self._sigma

        return np.asarray(
            np.exp(-0.5 * z**2) / (self._sigma * np.sqrt(2 * np.pi)), dtype=float
        )

    @property
    def _peak_u(self) -> float:
        return float(self._mu)
