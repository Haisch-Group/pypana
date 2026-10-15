"""SkewLogLaplaceMode class for a single skew log-Laplace fit."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from pypana.analysis.distribution.logspacemode import LogSpaceMode


class SkewLogLaplaceMode(LogSpaceMode):
    r"""A skew log-Laplace mode."""

    _alpha: np.floating
    _beta: np.floating
    _mu: np.floating

    def __init__(
        self,
        n: np.floating,
        peak_diameter: np.floating,
        left_factor: np.floating,
        right_factor: np.floating,
    ) -> None:
        """A single skew log-Laplace mode.

        Args:
            n: Area scaling. For one single mode the :meth:`pypana.data.size_distribution.SizeDistribution.total`.
            peak_diameter: Diameter of the peak of the mode [m].
            left_factor: Factor by which the density falls by a factor of e towards smaller diameters.
            right_factor: Factor by which the density falls by a factor of e towards larger diameters.

        Raises:
            ValueError: If the peak diameter is not positive or a factor is not larger than 1.
        """
        if peak_diameter <= 0:
            raise ValueError(
                f"The peak diameter must be positive, got {peak_diameter}."
            )

        if left_factor <= 1 or right_factor <= 1:
            raise ValueError(
                f"The factors must be larger than 1, got {left_factor} and {right_factor}."
            )

        super().__init__(n)
        self._mu = np.log10(peak_diameter)
        self._alpha = np.log10(left_factor)
        self._beta = np.log10(right_factor)

    @classmethod
    def from_log10(
        cls, n: np.floating, mu: np.floating, alpha: np.floating, beta: np.floating
    ) -> "SkewLogLaplaceMode":
        r"""A skew log-Laplace mode from the log10 parameters that the fit works with.

        Args:
            n: Area scaling.
            mu: Position of the peak in :math:`\log_{10}(d_p / \text{m})`.
            alpha: Decay length towards smaller diameters in decades.
            beta: Decay length towards larger diameters in decades.

        Returns:
            The mode.
        """
        return cls(
            n=n,
            peak_diameter=10.0**mu,
            left_factor=10.0**alpha,
            right_factor=10.0**beta,
        )

    @classmethod
    def bounds(cls, max_width: float) -> tuple[list[float], list[float]]:
        """Lower and upper bounds of the fit parameters n, alpha, beta and mu.

        Args:
            max_width: Maximum standard deviation in decades.

        Returns:
            The lower and the upper bounds.
        """
        limit = max_width / np.sqrt(2)

        return [0.0, 1e-6, 1e-6, -np.inf], [np.inf, limit, limit, np.inf]

    @classmethod
    def start(cls, n: float, u: float, width: float) -> list[float]:
        r"""Initial fit parameters n, alpha, beta and mu.

        Args:
            n: Area scaling.
            u: Position of the peak in :math:`\log_{10}(d_p / \text{m})`.
            width: Standard deviation in decades.

        Returns:
            The initial parameters.
        """
        return [n, width / np.sqrt(2), width / np.sqrt(2), u]

    @classmethod
    def from_params(cls, params: Sequence[float]) -> "SkewLogLaplaceMode":
        """The mode from the fit parameters n, alpha, beta and mu.

        Args:
            params: The fit parameters.

        Returns:
            The mode.
        """
        n, alpha, beta, mu = params

        return cls.from_log10(
            n=np.float64(n),
            mu=np.float64(mu),
            alpha=np.float64(alpha),
            beta=np.float64(beta),
        )

    @classmethod
    def binned(
        cls,
        u_lower: NDArray[np.float64],
        u_upper: NDArray[np.float64],
        params: Sequence[float],
    ) -> NDArray[np.float64]:
        r"""Content per bin for the fit parameters n, alpha, beta and mu.

        Args:
            u_lower: Lower bin edges in :math:`\log_{10}(d_p / \text{m})`.
            u_upper: Upper bin edges in :math:`\log_{10}(d_p / \text{m})`.
            params: The fit parameters.

        Returns:
            The content of each bin.
        """
        n, alpha, beta, mu = params

        return np.asarray(
            n
            * (cls._cdf(u_upper, mu, alpha, beta) - cls._cdf(u_lower, mu, alpha, beta)),
            dtype=float,
        )

    @staticmethod
    def _cdf(
        u: NDArray[np.float64], mu: float, alpha: float, beta: float
    ) -> NDArray[np.float64]:
        """The asymmetric Laplace cumulative distribution function."""
        offset = u - mu
        left = alpha / (alpha + beta) * np.exp(np.minimum(offset, 0.0) / alpha)
        right = 1.0 - beta / (alpha + beta) * np.exp(-np.maximum(offset, 0.0) / beta)

        return np.asarray(np.where(offset <= 0, left, right), dtype=float)

    @property
    def params(self) -> list[float]:
        """The fit parameters n, alpha, beta and mu of this mode."""
        return [
            float(self._n),
            float(self._alpha),
            float(self._beta),
            float(self._mu),
        ]

    @property
    def alpha(self) -> np.floating:
        """Decay length of this mode towards smaller diameters in decades."""
        return self._alpha

    @property
    def beta(self) -> np.floating:
        """Decay length of this mode towards larger diameters in decades."""
        return self._beta

    @property
    def mu(self) -> np.floating:
        """Position of the peak of this mode in log10 of the diameter in meters."""
        return self._mu

    @property
    def peak_diameter(self) -> np.floating:
        """Diameter of the peak of this mode [m]."""
        return np.float64(10.0**self._mu)

    @property
    def left_factor(self) -> np.floating:
        """Factor of the decay towards smaller diameters."""
        return np.float64(10.0**self._alpha)

    @property
    def right_factor(self) -> np.floating:
        """Factor of the decay towards larger diameters."""
        return np.float64(10.0**self._beta)

    def _cdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The asymmetric Laplace cumulative distribution function.

        .. math::
            F_u(u) = \begin{cases}
            \frac{\alpha}{\alpha + \beta} e^{(u - \mu) / \alpha} & u \le \mu \\
            1 - \frac{\beta}{\alpha + \beta} e^{-(u - \mu) / \beta} & u > \mu
            \end{cases}

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`F_u(u)`
        """
        return self._cdf(u, float(self._mu), float(self._alpha), float(self._beta))

    def _pdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The asymmetric Laplace probability density function.

        .. math::
            f_u(u) = \frac{1}{\alpha + \beta} \begin{cases}
            e^{(u - \mu) / \alpha} & u \le \mu \\
            e^{-(u - \mu) / \beta} & u > \mu
            \end{cases}

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`f_u(u)`
        """
        offset = u - self._mu
        decay = np.where(
            offset <= 0,
            np.exp(np.minimum(offset, 0.0) / self._alpha),
            np.exp(-np.maximum(offset, 0.0) / self._beta),
        )

        return np.asarray(decay / (self._alpha + self._beta), dtype=float)

    @property
    def _peak_u(self) -> float:
        return float(self._mu)
