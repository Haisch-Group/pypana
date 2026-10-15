"""WeibullMode class for a single Weibull fit."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from pypana.analysis.distribution.logspacemode import LogSpaceMode

_MAX_EXPONENT = 700.0


class WeibullMode(LogSpaceMode):
    r"""A Weibull mode (Rosin-Rammler) in the particle diameter."""

    _shape: np.floating
    _mu: np.floating

    def __init__(self, n: np.floating, scale: np.floating, shape: np.floating) -> None:
        """A single Weibull mode.

        Args:
            n: Area scaling. For one single mode the :meth:`pypana.data.size_distribution.SizeDistribution.total`.
            scale: Scale diameter of the mode [m], which is the position of the peak of its dX/dlogdp.
            shape: Shape of the mode. Larger is narrower.

        Raises:
            ValueError: If the scale or the shape is not positive.
        """
        if scale <= 0:
            raise ValueError(f"The scale must be positive, got {scale}.")

        if shape <= 0:
            raise ValueError(f"The shape must be positive, got {shape}.")

        super().__init__(n)
        self._mu = np.log10(scale)
        self._shape = shape

    @classmethod
    def from_log10(
        cls, n: np.floating, mu: np.floating, shape: np.floating
    ) -> "WeibullMode":
        r"""A Weibull mode from the log10 parameters that the fit works with.

        Args:
            n: Area scaling.
            mu: Position of the mode in :math:`\log_{10}(d_p / \text{m})`.
            shape: Shape of the mode.

        Returns:
            The mode.
        """
        return cls(n=n, scale=10.0**mu, shape=shape)

    @staticmethod
    def _shape_of(width: float) -> float:
        """The shape for which the log10 diameter has the standard deviation ``width`` in decades."""
        return float(np.pi / (np.sqrt(6) * np.log(10) * width))

    @classmethod
    def bounds(cls, max_width: float) -> tuple[list[float], list[float]]:
        """Lower and upper bounds of the fit parameters n, shape and mu.

        Args:
            max_width: Maximum standard deviation in decades.

        Returns:
            The lower and the upper bounds.
        """
        return [0.0, cls._shape_of(max_width), -np.inf], [
            np.inf,
            cls._shape_of(1e-6),
            np.inf,
        ]

    @classmethod
    def start(cls, n: float, u: float, width: float) -> list[float]:
        r"""Initial fit parameters n, shape and mu.

        Args:
            n: Area scaling.
            u: Position of the mode in :math:`\log_{10}(d_p / \text{m})`.
            width: Standard deviation in decades.

        Returns:
            The initial parameters.
        """
        return [n, cls._shape_of(width), u]

    @classmethod
    def from_params(cls, params: Sequence[float]) -> "WeibullMode":
        """The mode from the fit parameters n, shape and mu.

        Args:
            params: The fit parameters.

        Returns:
            The mode.
        """
        n, shape, mu = params

        return cls.from_log10(
            n=np.float64(n), mu=np.float64(mu), shape=np.float64(shape)
        )

    @classmethod
    def binned(
        cls,
        u_lower: NDArray[np.float64],
        u_upper: NDArray[np.float64],
        params: Sequence[float],
    ) -> NDArray[np.float64]:
        r"""Content per bin for the fit parameters n, shape and mu.

        Args:
            u_lower: Lower bin edges in :math:`\log_{10}(d_p / \text{m})`.
            u_upper: Upper bin edges in :math:`\log_{10}(d_p / \text{m})`.
            params: The fit parameters.

        Returns:
            The content of each bin.
        """
        n, shape, mu = params

        return np.asarray(
            n * (cls._cdf(u_upper, mu, shape) - cls._cdf(u_lower, mu, shape)),
            dtype=float,
        )

    @staticmethod
    def _cdf(u: NDArray[np.float64], mu: float, shape: float) -> NDArray[np.float64]:
        """The Weibull cumulative distribution function of the log10 diameter."""
        z = np.minimum(shape * np.log(10) * (u - mu), _MAX_EXPONENT)

        return np.asarray(-np.expm1(-np.exp(z)), dtype=float)

    @property
    def params(self) -> list[float]:
        """The fit parameters n, shape and mu of this mode."""
        return [float(self._n), float(self._shape), float(self._mu)]

    @property
    def shape(self) -> np.floating:
        """Shape of this mode."""
        return self._shape

    @property
    def mu(self) -> np.floating:
        """Position of this mode in log10 of the diameter in meters."""
        return self._mu

    @property
    def scale(self) -> np.floating:
        """Scale diameter of this mode [m]."""
        return np.float64(10.0**self._mu)

    def _cdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The Weibull cumulative distribution function of the log10 diameter.

        .. math::
            F_u(u) = 1 - \exp\left( -10^{k (u - \mu)} \right)

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`F_u(u)`
        """
        return self._cdf(u, float(self._mu), float(self._shape))

    def _pdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The Weibull probability density function of the log10 diameter.

        .. math::
            f_u(u) = k \ln 10 \, 10^{k (u - \mu)} \exp\left( -10^{k (u - \mu)} \right)

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`f_u(u)`
        """
        z = np.minimum(self._shape * np.log(10) * (u - self._mu), _MAX_EXPONENT)
        x = np.exp(z)

        return np.asarray(self._shape * np.log(10) * x * np.exp(-x), dtype=float)

    @property
    def _peak_u(self) -> float:
        return float(self._mu)
