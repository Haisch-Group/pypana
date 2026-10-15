"""LogHyperbolicMode class for a single log-hyperbolic fit."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from scipy.integrate import cumulative_simpson
from scipy.interpolate import CubicHermiteSpline
from scipy.special import kve

from pypana.analysis.distribution.logspacemode import LogSpaceMode

_GAUSS_NODES, _GAUSS_WEIGHTS = np.polynomial.legendre.leggauss(8)
_POINTS_PER_SCALE = 10
_MIN_POINTS = 2001
_MAX_POINTS = 200001
_TAIL_LENGTHS = 40.0
_TABLE_DELTAS = 4.0


class LogHyperbolicMode(LogSpaceMode):
    r"""A log-hyperbolic mode, a hyperbolic distribution of the log10 diameter."""

    _left: np.floating
    _right: np.floating
    _delta: np.floating
    _mu: np.floating
    _table: CubicHermiteSpline | None

    def __init__(
        self,
        n: np.floating,
        peak_diameter: np.floating,
        left_exponent: np.floating,
        right_exponent: np.floating,
        width_factor: np.floating,
    ) -> None:
        """A single log-hyperbolic mode.

        Args:
            n: Area scaling. For one single mode the :meth:`pypana.data.size_distribution.SizeDistribution.total`.
            peak_diameter: Diameter of the peak of the mode [m].
            left_exponent: Power law exponent of dX/dlogdp towards smaller diameters.
            right_exponent: Power law exponent of dX/dlogdp towards larger diameters.
            width_factor: Factor by which the diameter has to change from the peak before the power laws set in.

        Raises:
            ValueError: If the peak diameter is not positive, an exponent is not positive or the width factor is not larger than 1.
        """
        if peak_diameter <= 0:
            raise ValueError(
                f"The peak diameter must be positive, got {peak_diameter}."
            )

        if left_exponent <= 0 or right_exponent <= 0:
            raise ValueError(
                f"The exponents must be positive, got {left_exponent} and {right_exponent}."
            )

        if width_factor <= 1:
            raise ValueError(
                f"The width factor must be larger than 1, got {width_factor}."
            )

        super().__init__(n)
        self._mu = np.log10(peak_diameter)
        self._left = left_exponent
        self._right = right_exponent
        self._delta = np.log10(width_factor)
        self._table = None

    @classmethod
    def from_log10(
        cls,
        n: np.floating,
        mu: np.floating,
        left_exponent: np.floating,
        right_exponent: np.floating,
        delta: np.floating,
    ) -> "LogHyperbolicMode":
        r"""A log-hyperbolic mode from the log10 parameters that the fit works with.

        Args:
            n: Area scaling.
            mu: Position of the peak in :math:`\log_{10}(d_p / \text{m})`.
            left_exponent: Power law exponent towards smaller diameters.
            right_exponent: Power law exponent towards larger diameters.
            delta: Width of the peak region in decades.

        Returns:
            The mode.
        """
        return cls(
            n=n,
            peak_diameter=10.0**mu,
            left_exponent=left_exponent,
            right_exponent=right_exponent,
            width_factor=10.0**delta,
        )

    @classmethod
    def bounds(cls, max_width: float) -> tuple[list[float], list[float]]:
        """Lower and upper bounds of the fit parameters n, left exponent, right exponent, delta and mu.

        Args:
            max_width: Maximum standard deviation in decades.

        Returns:
            The lower and the upper bounds.
        """
        lowest = np.sqrt(2) / (max_width * np.log(10))
        highest = 1 / (1e-6 * np.log(10))

        return [0.0, lowest, lowest, 1e-6, -np.inf], [
            np.inf,
            highest,
            highest,
            max_width,
            np.inf,
        ]

    @classmethod
    def start(cls, n: float, u: float, width: float) -> list[float]:
        r"""Initial fit parameters n, left exponent, right exponent, delta and mu.

        Args:
            n: Area scaling.
            u: Position of the peak in :math:`\log_{10}(d_p / \text{m})`.
            width: Standard deviation in decades.

        Returns:
            The initial parameters.
        """
        exponent = float(np.sqrt(2) / (width * np.log(10)))

        return [n, exponent, exponent, width / 2, u]

    @classmethod
    def from_params(cls, params: Sequence[float]) -> "LogHyperbolicMode":
        """The mode from the fit parameters n, left exponent, right exponent, delta and mu.

        Args:
            params: The fit parameters.

        Returns:
            The mode.
        """
        n, left, right, delta, mu = params

        return cls.from_log10(
            n=np.float64(n),
            mu=np.float64(mu),
            left_exponent=np.float64(left),
            right_exponent=np.float64(right),
            delta=np.float64(delta),
        )

    @classmethod
    def binned(
        cls,
        u_lower: NDArray[np.float64],
        u_upper: NDArray[np.float64],
        params: Sequence[float],
    ) -> NDArray[np.float64]:
        r"""Content per bin for the fit parameters n, left exponent, right exponent, delta and mu.

        Args:
            u_lower: Lower bin edges in :math:`\log_{10}(d_p / \text{m})`.
            u_upper: Upper bin edges in :math:`\log_{10}(d_p / \text{m})`.
            params: The fit parameters.

        Returns:
            The content of each bin.
        """
        n, left, right, delta, mu = params
        middle = (u_lower + u_upper) / 2
        half = (u_upper - u_lower) / 2
        nodes = middle[:, None] + half[:, None] * _GAUSS_NODES
        density = cls._pdf(nodes, left, right, delta, mu)

        return np.asarray(n * half * (density @ _GAUSS_WEIGHTS), dtype=float)

    @staticmethod
    def _pdf(
        u: NDArray[np.float64], left: float, right: float, delta: float, mu: float
    ) -> NDArray[np.float64]:
        """The hyperbolic probability density function of the log10 diameter."""
        rate_left = left * np.log(10)
        rate_right = right * np.log(10)
        alpha = (rate_left + rate_right) / 2
        beta = (rate_left - rate_right) / 2
        gamma = np.sqrt(rate_left * rate_right)
        offset = u - (mu - delta * beta / gamma)

        exponent = delta * gamma - alpha * np.sqrt(delta**2 + offset**2) + beta * offset

        return np.asarray(
            gamma / (2 * alpha * delta * kve(1, delta * gamma)) * np.exp(exponent),
            dtype=float,
        )

    @property
    def params(self) -> list[float]:
        """The fit parameters n, left exponent, right exponent, delta and mu of this mode."""
        return [
            float(self._n),
            float(self._left),
            float(self._right),
            float(self._delta),
            float(self._mu),
        ]

    @property
    def left_exponent(self) -> np.floating:
        """Power law exponent of this mode towards smaller diameters."""
        return self._left

    @property
    def right_exponent(self) -> np.floating:
        """Power law exponent of this mode towards larger diameters."""
        return self._right

    @property
    def delta(self) -> np.floating:
        """Width of the peak region of this mode in decades."""
        return self._delta

    @property
    def mu(self) -> np.floating:
        """Position of the peak of this mode in log10 of the diameter in meters."""
        return self._mu

    @property
    def peak_diameter(self) -> np.floating:
        """Diameter of the peak of this mode [m]."""
        return np.float64(10.0**self._mu)

    @property
    def width_factor(self) -> np.floating:
        """Factor of the width of the peak region of this mode."""
        return np.float64(10.0**self._delta)

    def _grid(self) -> CubicHermiteSpline:
        """The tabulated cumulative distribution function, built on first use."""
        if self._table is None:
            rate_left = np.log(10) * float(self._left)
            rate_right = np.log(10) * float(self._right)
            delta = float(self._delta)
            lower = float(self._mu) - _TAIL_LENGTHS / rate_left - _TABLE_DELTAS * delta
            upper = float(self._mu) + _TAIL_LENGTHS / rate_right + _TABLE_DELTAS * delta
            scale = min(delta, 1 / rate_left, 1 / rate_right)
            points = int(
                np.clip(
                    _POINTS_PER_SCALE * (upper - lower) / scale,
                    _MIN_POINTS,
                    _MAX_POINTS,
                )
            )
            u = np.linspace(lower, upper, points)
            density = self._pdf_u(u)
            cumulative = cumulative_simpson(density, x=u, initial=0.0)
            total = cumulative[-1]
            self._table = CubicHermiteSpline(
                u, cumulative / total, density / total, extrapolate=False
            )

        return self._table

    def _cdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The hyperbolic cumulative distribution function, interpolated from a table.

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`F_u(u)`
        """
        table = self._grid()
        values = table(u)

        return np.asarray(
            np.where(u < table.x[0], 0.0, np.where(u > table.x[-1], 1.0, values)),
            dtype=float,
        )

    def _pdf_u(self, u: NDArray[np.float64]) -> NDArray[np.float64]:
        r"""The hyperbolic probability density function.

        .. math::
            f_u(u) = \frac{\gamma}{2 \alpha \delta K_1(\delta \gamma)}
            \exp\left( -\alpha \sqrt{\delta^2 + (u - \mu_0)^2} + \beta (u - \mu_0) \right)

        with the rates :math:`\alpha \pm \beta` of the tails, :math:`\gamma^2 = \alpha^2 - \beta^2`
        and the location :math:`\mu_0` for which the peak is at :math:`\mu`.

        Args:
            u: :math:`\log_{10}(d_p)`

        Returns:
            :math:`f_u(u)`
        """
        return self._pdf(
            u,
            float(self._left),
            float(self._right),
            float(self._delta),
            float(self._mu),
        )

    @property
    def _peak_u(self) -> float:
        return float(self._mu)
