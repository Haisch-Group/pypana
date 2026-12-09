"""What the renderer draws, one step per slider value."""

from dataclasses import dataclass

from pypana.plots.base.element import PlotSetting
from pypana.plots.base.marks import Mark


@dataclass(frozen=True)
class ParamSliderStepContent:
    """The settings and the marks of each panel for one slider value."""

    label: str  # the slider value, "" without slider
    settings: tuple[PlotSetting, ...]
    marks: tuple[tuple[tuple[Mark, ...], ...], ...]  # of each panel, row major


@dataclass(frozen=True)
class PlotContent:
    """Everything the renderer draws."""

    steps: tuple[ParamSliderStepContent, ...]  # a single step without slider
    slider_name: str | None = None
