Data Overview - Time Series
===========================

This short example walks through plotting the samples of counters and photometers over time, such as the number
concentration a CPC records every second.

.. tip::
    All figures are interactive when you run the code: hover for values, zoom with the mouse, and click legend
    entries to hide them. The images on this page are static exports.
    The notebook :download:`time_series.ipynb <../../../JupyterNotebooks/tutorials/time_series.ipynb>` holds the
    code of this tutorial, already executed.

Loading the data
----------------

As in the :doc:`/tutorials/histogram` tutorial, we let the :class:`~pypana.readers.discovery.SmartReader`
pick the correct reader for us.

.. important::
    This tutorial uses :file:`/ExampleFiles/20230222_TSI_CPC3775.txt`, a TSI CPC 3775 file of 17 sampling runs with
    one value per second. Each run is a :class:`~pypana.data.measurement.Measurement` holding a
    :class:`~pypana.data.time_series.TimeSeries` instead of a size distribution.
    The paths are relative to :file:`/JupyterNotebooks/tutorials`.

.. literalinclude:: code/time_series/01_load.py
    :language: python

Plotting a time series
----------------------

The magic happens when calling the :meth:`~pypana.data.instrument_data.InstrumentData.time_series`. Like
:meth:`~pypana.data.instrument_data.InstrumentData.histogram`, it returns a ready plot, which you extend with
elements added by ``+`` (see :doc:`/tutorials/plotting`).

In general, you have to specify three things:
    1. which data to display (measurements), as a tuple of keys or a ``range``; all of them share one panel
    2. what to display — the :obj:`~pypana.data.defs.quantity.Quantity` of the series, e.g. :attr:`Quantity.NUMBER<pypana.data.defs.quantity.Quantity.NUMBER>`
    3. how to display (elements added with ``+``)

All samples
~~~~~~~~~~~

The following code plots every sample of all runs. Great to check a recording as a whole.

.. literalinclude:: code/time_series/02_all.py
    :language: python

.. figure:: /_static/time_series/02_all.svg
    :alt: Time series of all runs
    :width: 100%

    The number concentration of all 17 runs; the static image cuts the legend, the interactive one scrolls it.

As you can see, each run is a line of its own, colored like a measurement of the histogram. There are some things to
note:

    - Every sample is drawn, nothing is averaged unless you ask for it.
    - The pauses between runs stay empty, as the lines are not connected.
    - Lines with more than 1000 points are drawn with WebGL, so even long recordings stay fluid in the browser.

Averaging
~~~~~~~~~

:class:`~pypana.plots.timeseries.elements.TimeSeriesLine` draws the lines, and its ``average`` reduces the samples
to means over intervals. Great to smooth noisy signals or to thin out long recordings.

.. literalinclude:: code/time_series/03_average.py
    :language: python

.. figure:: /_static/time_series/03_average.svg
    :alt: Averaged time series
    :width: 100%

    Three runs as 10 s means.

The averaging follows a few rules:

    - The intervals start at the first sample of each run, so every run is averaged on its own.
    - Each mean sits at the center of its interval.
    - A shorter last interval is kept, as the mean of fewer samples.
    - Missing samples are skipped; an interval without any value leaves a gap in the line.

Transforms and zooming
~~~~~~~~~~~~~~~~~~~~~~

The third argument of :meth:`~pypana.data.instrument_data.InstrumentData.time_series` transforms the values, e.g. to
other units; it applies after the averaging. The time axis takes dates as limits.

.. literalinclude:: code/time_series/04_transform.py
    :language: python

.. figure:: /_static/time_series/04_transform.svg
    :alt: Time series in other units, zoomed in
    :width: 100%

    Three runs in 1000 per cm³, between 16:26 and 16:40.

Long recordings
~~~~~~~~~~~~~~~

The room monitoring file below holds 52 runs of 10 hours each, which is three weeks of one value per second. Averaged
over 10 minutes and drawn in one color, they read as one continuous recording.

.. literalinclude:: code/time_series/05_long.py
    :language: python

.. figure:: /_static/time_series/05_long.svg
    :alt: Three weeks of room air
    :width: 100%

    Three weeks of room air as 10 minute means.

Conclusion
----------

The showcased plots cover the elements of :mod:`~pypana.plots.timeseries.elements`; the settings of
:doc:`/tutorials/plotting` work as for every plot, and its last section shows how to add your own elements, e.g. a
line at the mean of each run.

For further quick reference, here are all arguments:

.. automethod:: pypana.data.instrument_data.InstrumentData.time_series
   :noindex:

.. autoclass:: pypana.plots.timeseries.elements.TimeSeriesLine
   :noindex:
