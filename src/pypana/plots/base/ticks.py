"""Tick values and the SI format of ticks and labels."""

import math

DIAMETER_TICKS = tuple(k * 10.0**e for e in range(-10, -3) for k in (1, 2, 5))
"""1, 2 and 5 of each decade from 0.1 nm to 500 µm; only those in range are drawn."""


class SIFormat:
    """Numbers with an SI prefix, like the ticks of tick_format "~s"."""

    PREFIXES = {
        -15: "f",
        -12: "p",
        -9: "n",
        -6: "µ",
        -3: "m",
        0: "",
        3: "k",
        6: "M",
        9: "G",
        12: "T",
    }
    """Common SI prefixes."""

    @classmethod
    def format(
        cls,
        value: float,
        unit: str = "",
        digits: int = 6,
        trailing_zeros: bool = False,
    ) -> str:
        """The value with an SI prefix and the unit, e.g. 970nm.

        Args:
            value: The value in the base unit.
            unit: The base unit, e.g. "m".
            digits: The significant digits, at most or with trailing zeros exactly.
            trailing_zeros: Whether zeros at the end are kept, e.g. 1.00µm.
        """
        rounded = float(f"{value:.{digits}g}")
        power = 3 * math.floor(math.log10(abs(rounded)) / 3) if rounded else 0
        power = min(max(power, min(cls.PREFIXES)), max(cls.PREFIXES))
        number = rounded / 10**power

        if trailing_zeros and number:
            decimals = max(digits - 1 - math.floor(math.log10(abs(number))), 0)
            text = f"{number:.{decimals}f}"
        else:
            text = f"{number:.{digits}g}"

        return f"{text}{cls.PREFIXES[power]}{unit}"


class LogTicks:
    """Tick values of a log scale."""

    MAX_DECADES_WITH_STEPS = 3
    """Over more decades, only the powers of ten are ticks."""

    @classmethod
    def between(cls, low: float, high: float) -> tuple[float, ...]:
        """1, 2 and 5 times each power of ten from low to high; only the powers over many decades.

        Args:
            low: The lowest value, positive.
            high: The highest value.
        """
        first = math.floor(math.log10(low))
        last = math.ceil(math.log10(high))

        if last - first > cls.MAX_DECADES_WITH_STEPS:
            steps: tuple[int, ...] = (1,)
        else:
            steps = (1, 2, 5)

        values = (k * 10.0**e for e in range(first, last + 1) for k in steps)

        return tuple(v for v in values if low <= v <= high)
