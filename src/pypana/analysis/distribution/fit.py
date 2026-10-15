"""Generic Fit class for distribution fitting."""

from abc import ABC, abstractmethod

import numpy as np
from numpy.typing import ArrayLike, NDArray


class Fit(ABC):
    """Abstract base class for pypana fits."""

    @property
    @abstractmethod
    def total(self) -> np.floating:
        """Area of the fit/total content of the fitted distribution."""
        ...

    @abstractmethod
    def cdf(self, x: ArrayLike) -> NDArray[np.float64]:
        r"""The cumulative distribution function of the fit.

        :math:`F(d_p) = P(D_p \leq d_p)`

        Args:
            x:  :math:`d_p`

        Returns:
            The probability of :math:`D_p \leq d_p`
        """
        ...

    @abstractmethod
    def pdf(self, x: ArrayLike) -> NDArray[np.float64]:
        r"""The probability density function of the fit.

        :math:`f(d_p) = \frac{d}{dd_p} F(d_p)`

        Args:
            x:  :math:`d_p`

        Returns:
            The derivative of :math:`F(d_p)`.
        """
        ...

    def quantiles(self, x: ArrayLike | float) -> NDArray[np.float64]:
        r"""The values of specific quantiles.

        Performs a binary search on the CDF.

        Args:
            x: The x-quantiles.

        Returns:
            The corresponding values to the given quantiles.

        Raises:
            ValueError: For invalid quantile inputs.
        """
        x = np.asarray(x, dtype=float)
        values = np.empty_like(x)

        if x.ndim != 1:
            raise ValueError(f"Expected 1D array, got {x.ndim}D array.")

        if np.any((x <= 0) | (x >= 1)):
            raise ValueError("Quantiles must be in range (0, 1).")

        for i, val in enumerate(x):
            low = -22.0
            high = -2.0
            mid = -100.0

            for _ in range(100):
                mid = ((high - low) / 2) + low

                mid_evaluated = self.cdf(np.pow(10, mid))

                if mid_evaluated < val:
                    low = mid
                    continue

                if mid_evaluated > val:
                    high = mid
                    continue

            values[i] = np.pow(10, mid)

        return values
