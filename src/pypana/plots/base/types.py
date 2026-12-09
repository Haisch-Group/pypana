"""Literals and numeric constraints shared by the plotting framework."""

from collections.abc import Callable
from datetime import timedelta
from typing import Annotated, Literal

from annotated_types import Gt, Interval

from pypana.data.defs import FloatArray

type Dash = Literal["solid", "dot", "dash", "longdash", "dashdot", "longdashdot"]
type Scale = Literal["linear", "log", "date"]
type ColorScale = Literal["linear", "log"]
type AxisName = Literal["x", "y", "y2"]
type YAxis = Literal["y", "y2"]
type MarkerSymbol = Literal["circle", "square", "diamond", "triangle-up", "cross", "x"]

type Spine = Literal["left", "right", "top", "bottom"]
type SizeUnit = Literal["px", "cm", "in"]
type LegendPosition = Literal[
    "top left",
    "top center",
    "top right",
    "middle left",
    "middle center",
    "middle right",
    "bottom left",
    "bottom center",
    "bottom right",
    "row",
    "column",
]

type Positive = Annotated[float, Gt(0)]
type Fraction = Annotated[float, Interval(ge=0, le=1)]
type Level = Annotated[float, Interval(gt=0, lt=1)]
type PositiveDuration = Annotated[timedelta, Gt(timedelta(0))]

type ValueFunction = Callable[[FloatArray], FloatArray]
"""A function of the values."""

type Transform = Literal["relative"] | ValueFunction
"""A named transform of the values or a custom one; relative divides by the total concentration."""
