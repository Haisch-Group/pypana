Data Overview - Heatmap
=======================

This short example walks through getting an overview of many measurements at once by plotting them as a heatmap:
the size distributions over time, colored by their values.

.. tip::
    All figures are interactive when you run the code: hover for values, zoom with the mouse, and click legend
    entries to hide them. The images on this page are static exports.
    The notebook :download:`heatmap.ipynb <../../../JupyterNotebooks/tutorials/heatmap.ipynb>` holds the code
    of this tutorial, already executed.

Loading the data
----------------

As in the :doc:`/tutorials/histogram` tutorial, we let the :class:`~pypana.readers.discovery.SmartReader`
pick the correct reader for us.

.. important::
    This tutorial uses :file:`/ExampleFiles/TSISMSPS/20240620_CoatingHexadecanol_N_dWdlogDp_Row.TXT`, an SMPS
    recording of a coating experiment over an afternoon, with pauses between groups of scans.
    The paths are relative to :file:`/JupyterNotebooks/tutorials`.

.. literalinclude:: code/heatmap/01_load.py
    :language: python

Plotting a heatmap
------------------

The magic happens when calling the :meth:`~pypana.data.instrument_data.InstrumentData.heatmap`. Like
:meth:`~pypana.data.instrument_data.InstrumentData.histogram`, it returns a ready plot, which you extend with
elements added by ``+`` (see :doc:`/tutorials/plotting`).

In general, you have to specify three things:
    1. which data to display (measurements), as a tuple of keys or a ``range``; all of them share one panel
    2. what to display — the data type, as for the histogram
    3. how to display (elements added with ``+``)

All measurements
~~~~~~~~~~~~~~~~

The following code plots all measurements of the file. Great to see a whole experiment at a glance.

.. literalinclude:: code/heatmap/02_all.py
    :language: python

.. figure:: /_static/heatmap/02_all.svg
    :alt: Heatmap of all measurements
    :width: 100%

    Heatmap of all 27 measurements.

As you can see, the time runs along the x-axis and the diameter along the y-axis. There are some things to note:

    - Each column lasts from the start of its measurement to the start of the next one; the last one lasts as long
      as the median interval. Measurements only store their start time.
    - A gap longer than twice the median interval stays empty, so the pauses of the experiment are visible.
    - The colors show the values on a logarithmic scale; values of zero or below get the lowest color.
    - Hovering a cell shows the start of its measurement, the diameter and the value.

The color bar
~~~~~~~~~~~~~

The :class:`~pypana.plots.heatmap.elements.Heatmap` element holds everything about the colors: the colors from low
to high, the scale, the limits, the label and the format of the color bar. Great to bring out the range you are
interested in.

.. literalinclude:: code/heatmap/03_colors.py
    :language: python

.. figure:: /_static/heatmap/03_colors.svg
    :alt: Heatmap with rainbow colors and limits
    :width: 100%

    The same heatmap in rainbow colors, limited to 10 to 100k per cm³.

.. note::
    The colors are part of the :class:`~pypana.plots.heatmap.elements.Heatmap` element and not a setting of the
    whole figure, so a type checker rejects them on other plots.

Relative values
~~~~~~~~~~~~~~~

As for the histogram, ``"relative"`` divides each measurement by its total concentration, so the shape of the
distributions can be followed over time even when the concentration changes. A linear scale fits these values.

.. literalinclude:: code/heatmap/04_relative.py
    :language: python

.. figure:: /_static/heatmap/04_relative.svg
    :alt: Relative heatmap on a linear scale
    :width: 100%

    Each measurement divided by its total concentration, on a linear color scale.

Zooming in
~~~~~~~~~~

The time axis takes dates as limits, the diameter axis diameters in metres. Great to look at a single phase of an
experiment.

.. literalinclude:: code/heatmap/05_zoom.py
    :language: python

.. figure:: /_static/heatmap/05_zoom.svg
    :alt: Heatmap zoomed into one hour
    :width: 100%

    The growth of the coated particles between 14:00 and 15:10.

A single measurement fills the whole time axis, with one tick at its start:

.. literalinclude:: code/heatmap/06_single.py
    :language: python

.. figure:: /_static/heatmap/06_single.svg
    :alt: Heatmap of a single measurement
    :width: 100%

    Heatmap of a single measurement.

Other instruments
~~~~~~~~~~~~~~~~~

Every instrument with size distributions works the same way. The APS 3321 file below holds a scan per minute,
started and paused by hand.

.. literalinclude:: code/heatmap/07_aps.py
    :language: python

.. figure:: /_static/heatmap/07_aps.svg
    :alt: Heatmap of an APS
    :width: 100%

    Heatmap of 107 APS measurements; the pauses stay empty.

Conclusion
----------

The showcased plots cover the elements of :mod:`~pypana.plots.heatmap.elements`; the settings of
:doc:`/tutorials/plotting` work as for every plot. To look at single measurements of a heatmap more closely, the
:doc:`/tutorials/histogram` tutorial will help you.

For further quick reference, here are all arguments:

.. automethod:: pypana.data.instrument_data.InstrumentData.heatmap
   :noindex:

.. autoclass:: pypana.plots.heatmap.elements.Heatmap
   :noindex:
