"""Every entry point builds its figure from real example files."""

from datetime import timedelta

from plotly.graph_objects import Figure
from readers.defs import (
    PALASUSMPS_FILE1,
    PALASWELAS_FILE1,
    TSIAPS3321_FILE2,
    TSICPC3775_FILE2,
    TSISMPS3938_ROW_TAB,
)

from pypana.analysis.fits import fit_collection_efficiency
from pypana.data.defs import Quantity
from pypana.plots.base.param import ParamSlider
from pypana.plots.efficiency.elements import EfficiencyFit
from pypana.plots.efficiency.plot import CollectionEfficiencyPlot
from pypana.plots.histograms.elements import HighlightPlot, LinePlot
from pypana.plots.timeseries.elements import TimeSeriesLine
from pypana.readers import SmartReader

FITTED_SCAN = 13
POINTS_AND_FIT = 2


def trace_count(figure: Figure) -> int:
    """The number of traces of the figure."""
    return len(list(figure.select_traces()))


def test_histogram() -> None:
    """A fitted scan with its fit, cdf and highlight, and a slider over all scans."""
    data = SmartReader(TSISMPS3938_ROW_TAB).read()
    data.measurements[FITTED_SCAN].fit()
    fitted = (
        data.histogram(FITTED_SCAN, "dN/dlogdp")
        + LinePlot("fit_pdf")
        + LinePlot("cdf")
        + HighlightPlot()
    )
    slider = data.histogram(ParamSlider(range(len(data))), "dN/dlogdp")

    assert trace_count(fitted.render()) > 0
    assert len(slider.render().layout.sliders[0].steps) == len(data)


def test_collection_efficiency() -> None:
    """The pairs of the WELAS file with a sigmoid fit."""
    ce = SmartReader(PALASWELAS_FILE1).read().collection_efficiency()
    fit_collection_efficiency(ce, model="sigmoid")

    assert (
        trace_count((CollectionEfficiencyPlot(ce) + EfficiencyFit()).render())
        == POINTS_AND_FIT
    )


def test_heatmap() -> None:
    """Scans with pauses of an SMPS and an APS."""
    for path in (PALASUSMPS_FILE1, TSIAPS3321_FILE2):
        data = SmartReader(path).read()

        assert trace_count(data.heatmap(range(len(data)), "dN/dlogdp").render()) == 1


def test_time_series() -> None:
    """All samples, and averaged, of a CPC."""
    data = SmartReader(TSICPC3775_FILE2).read()
    plot = data.time_series(range(len(data)), Quantity.NUMBER)
    averaged = plot + TimeSeriesLine(average=timedelta(seconds=30))

    assert trace_count(plot.render()) == len(data)
    assert trace_count(averaged.render()) == len(data)
