"""Base classes of all plot elements."""

from collections.abc import Iterable
from dataclasses import Field
from typing import Any, ClassVar, cast, dataclass_transform

from pydantic import ConfigDict
from pydantic.dataclasses import dataclass

from pypana.plots.base.marks import Mark

VALIDATION_CONFIG = ConfigDict(strict=True, arbitrary_types_allowed=True)


@dataclass_transform(frozen_default=True)
def validated_dataclass[T](cls: type[T]) -> type[T]:
    """The class as a frozen dataclass whose fields are validated on creation."""
    return cast(type[T], dataclass(frozen=True, config=VALIDATION_CONFIG)(cls))


class Element:
    """A part of a plot, added with +."""

    # every element is a dataclass
    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]

    @property
    def key(self) -> str | None:
        """A later element replaces an earlier one with the same key, elements without one stack."""
        return None


class PlotSetting(Element):
    """A setting of the whole plot, read by the renderer."""

    @property
    def key(self) -> str:
        """The class name."""
        return type(self).__name__


class PanelDrawing[P](Element):
    """An element that draws in each panel.

    Type Parameters:
        P: The panel type it draws in, e.g. HistogramPanel.
    """

    def draw(self, panel: P) -> Iterable[Mark]:
        """The marks drawn in a panel."""
        return ()
