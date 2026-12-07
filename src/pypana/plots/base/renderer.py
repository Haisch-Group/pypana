"""Draws plot contents with plotly."""

import math
from datetime import datetime
from typing import assert_never

import numpy as np
import plotly.graph_objects as go
from plotly.graph_objects import Figure
from plotly.subplots import make_subplots

from pypana.pana_error import ParticleAnalysisError
from pypana.plots.base.element import PlotSetting
from pypana.plots.base.marks import (
    Bins,
    ColorMesh,
    Line,
    Mark,
    Points,
    Stroke,
    VBand,
    VLine,
)
from pypana.plots.base.scene import ParamSliderStepContent, PlotContent
from pypana.plots.base.settings import (
    Axis,
    BackgroundColor,
    FigureSize,
    Font,
    Grid,
    Legend,
    Spines,
    Title,
)
from pypana.plots.base.ticks import LogTicks, SIFormat
from pypana.plots.base.types import AxisName, LegendPosition, SizeUnit, YAxis

WEBGL_MIN_POINTS = 1000
"""Lines with more points are drawn with WebGL, like plotly express does."""

PX_PER_UNIT: dict[SizeUnit, float] = {"px": 1, "cm": 96 / 2.54, "in": 96}

RANGE_MODES = {True: "tozero", False: "normal"}
"""The plotly range mode of Axis.from_zero."""

LEGEND_POSITIONS: dict[LegendPosition, dict[str, object]] = {
    "top left": {"x": 0, "y": 1, "xanchor": "left", "yanchor": "top"},
    "top center": {"x": 0.5, "y": 1, "xanchor": "center", "yanchor": "top"},
    "top right": {"x": 1, "y": 1, "xanchor": "right", "yanchor": "top"},
    "middle left": {"x": 0, "y": 0.5, "xanchor": "left", "yanchor": "middle"},
    "middle center": {"x": 0.5, "y": 0.5, "xanchor": "center", "yanchor": "middle"},
    "middle right": {"x": 1, "y": 0.5, "xanchor": "right", "yanchor": "middle"},
    "bottom left": {"x": 0, "y": 0, "xanchor": "left", "yanchor": "bottom"},
    "bottom center": {"x": 0.5, "y": 0, "xanchor": "center", "yanchor": "bottom"},
    "bottom right": {"x": 1, "y": 0, "xanchor": "right", "yanchor": "bottom"},
    "row": {
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "yref": "container",
        "y": 0,
        "yanchor": "bottom",
    },
    "column": {
        "orientation": "v",
        "x": 1.02,
        "xanchor": "left",
        "y": 1,
        "yanchor": "top",
    },
}


class PlotlyRenderer:
    """Draws the content of a plot with plotly, with a slider over its steps."""

    def __init__(self, content: PlotContent) -> None:
        """Prepares the steps of the content.

        Args:
            content: What the plot draws.
        """
        self._content = content

    def render(self) -> Figure:
        """The plotly figure, showing the first step."""
        steps = self._content.steps
        cols = max(len(row) for row in steps[0].marks)
        # a twin y axis in each panel where a mark of any step uses it
        specs: list[list[dict[str, bool] | None]] = [
            [
                {
                    "secondary_y": any(
                        isinstance(m, Line | Bins | Points) and m.axis == "y2"
                        for step in steps
                        for m in step.marks[r][c]
                    )
                }
                for c in range(len(row))
            ]
            + [None] * (cols - len(row))
            for r, row in enumerate(steps[0].marks)
        ]
        figures = [ParamSliderStepRenderer(step, specs).render() for step in steps]
        figure = figures[0]

        if len(figures) == 1:
            return figure

        counts = [len(list(f.select_traces())) for f in figures]
        slider_steps = []

        for index, (step, step_figure) in enumerate(zip(steps, figures, strict=True)):
            start = sum(counts[:index])
            visible = [start <= i < start + counts[index] for i in range(sum(counts))]
            layout = step_figure.layout.to_plotly_json()
            layout.pop("template")
            # a step without shapes removes those of the previous one
            layout.setdefault("shapes", [])
            slider_steps.append(
                {
                    "label": step.label,
                    "method": "update",
                    "args": [{"visible": visible}, layout],
                }
            )

            if index > 0:
                step_figure.update_traces(visible=False)
                figure.add_traces(step_figure.data)

        name = self._content.slider_name
        figure.update_layout(
            sliders=[
                {
                    "active": 0,
                    # below the x axis titles
                    "pad": {"t": 60},
                    "currentvalue": {"prefix": "" if name is None else f"{name} "},
                    "steps": slider_steps,
                }
            ]
        )

        return figure


class ParamSliderStepRenderer:
    """Draws the content of one slider step with plotly."""

    def __init__(
        self, step: ParamSliderStepContent, specs: list[list[dict[str, bool] | None]]
    ) -> None:
        """Prepares the panels of the step.

        Args:
            step: What the step draws.
            specs: The plotly subplot specs of the panels, the same for every step.
        """
        self._step = step
        self._axes: dict[AxisName, Axis] = {
            s.which: s for s in self._step.settings if isinstance(s, Axis)
        }
        self._legend_labels: set[str] = set()
        self._rows = len(specs)
        self._cols = len(specs[0])
        self._figure = make_subplots(
            rows=self._rows,
            cols=self._cols,
            specs=specs,
            shared_xaxes="all",  # pyright: ignore[reportArgumentType]
            shared_yaxes="all",  # pyright: ignore[reportArgumentType]
        )
        self._figure.update_layout(template="plotly_white")
        # explicit, plotly loses the y autorange of shared axes when x has a range
        self._figure.update_xaxes(autorange=True)
        self._figure.update_yaxes(autorange=True)
        self._figure.update_yaxes(showgrid=False, secondary_y=True)

    def render(self) -> Figure:
        """The plotly figure."""
        for r, row in enumerate(self._step.marks, start=1):
            for c, marks in enumerate(row, start=1):
                for mark in marks:
                    self._add_mark(mark, r, c)

        for setting in self._step.settings:
            self._apply_setting(setting)

        return self._figure

    def _add_mark(self, mark: Mark, row: int, col: int) -> None:
        """Draws the mark in the panel."""
        match mark:
            case Line():
                trace = go.Scattergl if len(mark.x) > WEBGL_MIN_POINTS else go.Scatter
                self._figure.add_trace(
                    trace(
                        x=mark.x,
                        y=mark.y,
                        mode="lines",
                        line=self._line(mark.stroke),
                        opacity=mark.stroke.alpha,
                        name=mark.label,
                        legendgroup=mark.label,
                        showlegend=self._show_in_legend(mark.label),
                    ),
                    row=row,
                    col=col,
                    secondary_y=mark.axis == "y2",
                )
            case Bins():
                self._add_bins(mark, row, col)
            case Points():
                self._figure.add_trace(
                    go.Scatter(
                        x=mark.x,
                        y=mark.y,
                        mode="markers",
                        marker={
                            "color": mark.fill.color,
                            "size": mark.size,
                            "symbol": mark.symbol,
                        },
                        opacity=mark.fill.alpha,
                        name=mark.label,
                        legendgroup=mark.label,
                        showlegend=self._show_in_legend(mark.label),
                    ),
                    row=row,
                    col=col,
                    secondary_y=mark.axis == "y2",
                )
            case VLine():
                self._figure.add_shape(
                    type="line",
                    xref="x",
                    yref="y domain",
                    x0=mark.x,
                    x1=mark.x,
                    y0=0,
                    y1=mark.height,
                    line=self._line(mark.stroke),
                    opacity=mark.stroke.alpha,
                    row=row,
                    col=col,
                    exclude_empty_subplots=False,
                )
            case VBand():
                self._figure.add_shape(
                    type="rect",
                    xref="x",
                    yref="y domain",
                    x0=mark.x0,
                    x1=mark.x1,
                    y0=0,
                    y1=1,
                    fillcolor=mark.fill.color,
                    opacity=mark.fill.alpha,
                    line_width=0,
                    layer="below",
                    row=row,
                    col=col,
                    exclude_empty_subplots=False,
                )
            case ColorMesh():
                self._add_color_mesh(mark, row, col)
            case _:
                assert_never(mark)

    def _add_bins(self, bins: Bins, row: int, col: int) -> None:
        """Draws the bins and a hover point per bin."""
        bottom = self._find_bins_bottom(bins.axis)
        # on a log axis, values below the bottom are drawn at the bottom
        values = np.maximum(bins.values, bottom) if bottom > 0 else bins.values
        x = np.repeat(bins.edges, 2)
        y = np.concatenate(([bottom], np.repeat(values, 2), [bottom]))
        show_in_legend = self._show_in_legend(bins.label)
        styles: list[dict[str, object]] = []

        if bins.fill is not None:
            styles.append(
                {
                    "fill": "toself",
                    "fillcolor": bins.fill.color,
                    "line_width": 0,
                    "opacity": bins.fill.alpha,
                }
            )

        if bins.stroke is not None:
            styles.append(
                {"line": self._line(bins.stroke), "opacity": bins.stroke.alpha}
            )

        for index, style in enumerate(styles):
            self._figure.add_trace(
                go.Scatter(
                    x=x,
                    y=y,
                    mode="lines",
                    hoverinfo="skip",
                    name=bins.label,
                    legendgroup=bins.label,
                    showlegend=show_in_legend and index == 0,
                    **style,
                ),
                row=row,
                col=col,
                secondary_y=bins.axis == "y2",
            )

        edges = bins.edges
        log_x = "x" in self._axes and self._axes["x"].scale == "log"
        lower = self._hover_value("customdata[0]", "x")
        upper = self._hover_value("customdata[1]", "x")
        self._figure.add_trace(
            go.Scatter(
                x=np.sqrt(edges[:-1] * edges[1:])
                if log_x
                else (edges[:-1] + edges[1:]) / 2,
                y=bins.values,
                customdata=np.column_stack((edges[:-1], edges[1:])),
                mode="markers",
                marker_opacity=0,
                hovertemplate=f"{lower} to {upper}<br>{self._hover_value('y', bins.axis)}",
                name=bins.label,
                legendgroup=bins.label,
                showlegend=False,
            ),
            row=row,
            col=col,
            secondary_y=bins.axis == "y2",
        )

    def _add_color_mesh(self, mesh: ColorMesh, row: int, col: int) -> None:
        """Draws the cells and their color bar; a log scale draws log10 of the values."""
        color_bar = mesh.color_bar
        last = len(color_bar.colors) - 1
        color_scale = [[i / last, color] for i, color in enumerate(color_bar.colors)]
        label = color_bar.label and color_bar.label.replace("\n", "<br>")

        match color_bar.scale:
            case "linear":
                z = mesh.values
                z_range = color_bar.lim
                ticks: dict[str, object] = {"tickformat": color_bar.tick_format}
            case "log":
                low, high = self._find_log_color_range(mesh)
                tick_values = LogTicks.between(low, high)
                # values of 0 or below get the lowest color
                z = np.log10(np.maximum(mesh.values, low))
                z_range = (math.log10(low), math.log10(high))
                ticks = {
                    "tickvals": np.log10(tick_values),
                    "ticktext": self._color_tick_texts(
                        tick_values, color_bar.tick_format
                    ),
                }

        if z_range is None:
            z_min, z_max = None, None
        else:
            z_min, z_max = z_range

        if mesh.column_labels is None:
            custom_data = mesh.values
            value_variable = "customdata"
            x = self._hover_value("x", "x")
        else:
            labels = np.broadcast_to(
                np.array(mesh.column_labels, dtype=object), mesh.values.shape
            )
            custom_data = np.dstack((mesh.values.astype(object), labels))
            value_variable = "customdata[0]"
            x = "%{customdata[1]}"

        if color_bar.tick_format is None:
            value = f"%{{{value_variable}}}"
        else:
            value = f"%{{{value_variable}:{color_bar.tick_format}}}"

        y = self._hover_value("y", "y")
        self._figure.add_trace(
            go.Heatmap(
                x=mesh.x_edges,
                y=mesh.y_edges,
                z=z,
                zmin=z_min,
                zmax=z_max,
                customdata=custom_data,
                colorscale=color_scale,
                colorbar={"title_text": label, **ticks},
                hovertemplate=f"{x}<br>{y}<br>{value}<extra></extra>",
                hoverongaps=False,
            ),
            row=row,
            col=col,
        )

    @staticmethod
    def _find_log_color_range(mesh: ColorMesh) -> tuple[float, float]:
        """The limits of the colors, or the range of the positive values.

        Raises:
            ParticleAnalysisError: If no value is positive.
        """
        if mesh.color_bar.lim is not None:
            return mesh.color_bar.lim

        positive = mesh.values[mesh.values > 0]

        if positive.size == 0:
            raise ParticleAnalysisError(
                "A log color scale needs positive values, use scale='linear'."
            )

        return float(positive.min()), float(positive.max())

    @staticmethod
    def _color_tick_texts(
        values: tuple[float, ...], tick_format: str | None
    ) -> list[str]:
        """The texts of the color bar ticks of a log scale, which plotly cannot format."""
        if tick_format == "~s":
            return [SIFormat.format(v) for v in values]

        if tick_format is None:
            return [f"{v:g}" for v in values]

        raise NotImplementedError("A log color scale needs tick_format '~s' or None.")

    def _find_bins_bottom(self, which: YAxis) -> float:
        """Where the bins on the axis close at the bottom."""
        axis = self._axes.get(which)

        if axis is None or axis.scale != "log":
            return 0

        if axis.lim is not None:
            low = axis.lim[0]

            if isinstance(low, datetime):
                raise NotImplementedError("Bins need a numeric value axis.")

            return low

        # a tenth of the smallest value of all bins, so the lowest bin stays visible
        values = np.concatenate(
            [
                m.values
                for row in self._step.marks
                for cell in row
                for m in cell
                if isinstance(m, Bins) and m.axis == which
            ]
        )

        return float(values[values > 0].min()) / 10

    @staticmethod
    def _tick_texts(axis: Axis) -> list[str] | None:
        """The texts of fixed ticks with a suffix, which plotly drops for them."""
        if axis.tick_values is None or axis.tick_suffix is None:
            return None

        if axis.tick_format != "~s":
            raise NotImplementedError(
                "A tick suffix with tick values needs tick_format='~s'."
            )

        texts = []

        for value in axis.tick_values:
            if isinstance(value, datetime):
                raise NotImplementedError("Dates as tick values take no tick suffix.")

            texts.append(SIFormat.format(value, axis.tick_suffix))

        return texts

    @staticmethod
    def _axis_range(
        axis: Axis,
    ) -> tuple[float, float] | tuple[datetime, datetime] | None:
        """The plotly range of the axis limits, in log10 on a log axis."""
        match axis.lim:
            case (float() as low, float() as high) if axis.scale == "log":
                return math.log10(low), math.log10(high)
            case _:
                return axis.lim

    @staticmethod
    def _line(stroke: Stroke) -> dict[str, object]:
        """The plotly line of the stroke, without its opacity."""
        return {"color": stroke.color, "width": stroke.width, "dash": stroke.dash}

    def _hover_value(self, variable: str, which: AxisName) -> str:
        """A hover placeholder formatted like the ticks of the axis."""
        axis = self._axes.get(which)
        tick_format = (
            "" if axis is None or axis.tick_format is None else f":{axis.tick_format}"
        )
        suffix = "" if axis is None or axis.tick_suffix is None else axis.tick_suffix

        return f"%{{{variable}{tick_format}}}{suffix}"

    def _show_in_legend(self, label: str | None) -> bool:
        """Whether the label is shown, only at its first trace."""
        if label is None or label in self._legend_labels:
            return False

        self._legend_labels.add(label)

        return True

    def _apply_setting(self, setting: PlotSetting) -> None:
        """Sets the layout values of the setting."""
        figure = self._figure

        match setting:
            case Title():
                figure.update_layout(
                    title_text=setting.text.replace("\n", "<br>"),
                    title_font_size=setting.font_size,
                )
            case FigureSize():
                factor = PX_PER_UNIT[setting.unit]
                figure.update_layout(
                    width=setting.width * factor, height=setting.height * factor
                )
            case Axis():
                layout = {
                    "type": setting.scale,
                    "autorange": setting.lim is None,
                    "range": self._axis_range(setting),
                    "rangemode": None
                    if setting.from_zero is None
                    else RANGE_MODES[setting.from_zero],
                    "tickformat": setting.tick_format,
                    "ticksuffix": setting.tick_suffix,
                    "tickvals": setting.tick_values,
                    "ticktext": self._tick_texts(setting),
                }
                label = setting.label and setting.label.replace("\n", "<br>")

                # the label only at the outer panels
                match setting.which:
                    case "x":
                        figure.update_xaxes(**layout)
                        figure.update_xaxes(title_text=label, row=self._rows)
                    case "y":
                        figure.update_yaxes(**layout, secondary_y=False)
                        figure.update_yaxes(title_text=label, col=1, secondary_y=False)
                    case "y2":
                        figure.update_yaxes(**layout, secondary_y=True)
                        figure.update_yaxes(
                            title_text=label, col=self._cols, secondary_y=True
                        )
            case Grid():
                grid = {
                    "showgrid": setting.show,
                    "gridcolor": setting.color,
                    "gridwidth": setting.width,
                    "griddash": setting.dash,
                }
                figure.update_xaxes(**grid)
                figure.update_yaxes(**grid, secondary_y=False)
            case Spines():
                show = setting.show or ()
                line = {"linecolor": setting.color, "linewidth": setting.width}
                figure.update_xaxes(
                    showline="bottom" in show, mirror="top" in show, **line
                )
                figure.update_yaxes(
                    showline="left" in show,
                    mirror="right" in show,
                    **line,
                    secondary_y=False,
                )
            case Legend():
                if setting.position is not None:
                    figure.update_layout(legend=LEGEND_POSITIONS[setting.position])

                figure.update_layout(
                    showlegend=setting.show,
                    legend_borderwidth=None
                    if setting.frame is None
                    else int(setting.frame),
                    legend_title_text=setting.title
                    and setting.title.replace("\n", "<br>"),
                )
            case Font():
                figure.update_layout(
                    font_family=setting.family,
                    font_size=setting.size,
                    font_color=setting.color,
                )
            case BackgroundColor():
                figure.update_layout(
                    paper_bgcolor=setting.figure, plot_bgcolor=setting.panel
                )
