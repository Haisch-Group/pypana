"""MixtureFit class for a mixture of modes."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

from pypana.analysis.distribution.fit import Fit
from pypana.analysis.distribution.logspacemode import LogSpaceMode


class MixtureFit(Fit):
    """A multi mode fit."""

    _fits: list[LogSpaceMode]

    def __init__(self, fits: list[LogSpaceMode]) -> None:
        """A multi mode fit consisting of individual modes.

        Args:
            fits (list[LogSpaceMode]): The modes.
        """
        self._fits = fits

    @property
    def modes(self) -> tuple[LogSpaceMode, ...]:
        """The individual modes of this fit."""
        return tuple(self._fits)

    @property
    def total(self) -> np.floating:
        """Total content of all modes."""
        return np.float64(np.sum([mode.total for mode in self._fits]))

    @property
    def weights(self) -> NDArray[np.float64]:
        """The weights of all modes in share of the total content."""
        return np.asarray(
            np.array([mode.total for mode in self._fits], dtype=float) / self.total,
            dtype=float,
        )

    def cdf(self, x: ArrayLike) -> NDArray[np.float64]:
        r"""The cumulative distribution function evaluated at x.

        .. math::
            F(x) = \sum w_i F_i(x)

        with the shares :math:`w_i` of the modes of the total content.

        Args:
            x: :math:`d_p`

        Returns:
            F(x)
        """
        return np.sum(
            [w * lnf.cdf(x) for w, lnf in zip(self.weights, self._fits, strict=True)],
            axis=0,
            dtype=float,
        )

    def pdf(self, x: ArrayLike) -> NDArray[np.float64]:
        r"""The probability density function evaluated at x.

        .. math::
            f(x) = \sum w_i f_i(x)

        for :math:`x > 0`

        with the shares :math:`w_i` of the modes of the total content.

        Args:
            x: :math:`d_p`

        Returns:
            f(x)
        """
        return np.sum(
            [w * lnf.pdf(x) for w, lnf in zip(self.weights, self._fits, strict=True)],
            axis=0,
            dtype=float,
        )
