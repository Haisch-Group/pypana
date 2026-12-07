Plotting Language
=================

This tutorial explains how plots in pypana are built: from the data you select, over the elements you add,
to the figure you see. At the end, you extend pypana with your own elements and plot types.

.. tip::
    All figures are interactive when you run the code: hover for values, zoom with the mouse, and click legend
    entries to hide them. The images on this page are static exports.
    The notebook :download:`plotting.ipynb <../../../JupyterNotebooks/tutorials/plotting.ipynb>` holds the code
    of this tutorial, already executed.

Loading the data
----------------

As in the :doc:`/tutorials/histogram` tutorial, the :class:`~pypana.readers.discovery.SmartReader` picks the correct reader for us.

.. important::
    This tutorial uses :file:`/ExampleFiles/TSISMSPS/20240620_CoatingHexadecanol_N_dWdlogDp_Row.TXT`, an SMPS
    recording of a coating experiment. Some scans are fitted with one lognormal mode, others with two, to have
    fits to show. The paths are relative to :file:`/JupyterNotebooks/tutorials`.

.. literalinclude:: code/plotting/01_load.py
    :language: python

A plot in two parts
-------------------

Every plot starts at an entry point that only says **which data** to show. Everything else is added with ``+``.

In general, you specify two things:
    1. which data to display: the entry point, e.g. :meth:`~pypana.data.instrument_data.InstrumentData.histogram`, with the measurements and the data type
    2. how to display it: elements added with ``+``

.. literalinclude:: code/plotting/02_first_plot.py
    :language: python

.. figure:: /_static/plotting/02_first_plot.svg
    :alt: Histogram of a single measurement
    :width: 100%

    The plot of an entry point without any element.

The entry point already gives a complete plot: the labels, the logarithmic diameter axis and its ticks are the
defaults of the histogram. Now we add a fit, a title and a zoom.

.. literalinclude:: code/plotting/03_elements.py
    :language: python

.. figure:: /_static/plotting/03_elements.svg
    :alt: Histogram with fit, title and zoom
    :width: 100%

    The same plot with three elements added.

As you can see, the plot grew by three elements. But there are some things to note:

    - ``+`` returns a new plot. ``plot`` itself is unchanged, so one base plot can be extended in several ways.
    - Nothing is computed while adding. The figure is built when the plot is shown, saved or rendered, which lets
      pypana assign colors and legend entries over the whole figure.
    - In a notebook, a plot shows itself as the last expression of a cell. In a script, call ``.show()``.

The entry points
~~~~~~~~~~~~~~~~

Each kind of plot has its own entry point and tutorial:

=========================================================================== ================================================================ =======================================
Entry point                                                                 Shows                                                            Tutorial
=========================================================================== ================================================================ =======================================
:meth:`~pypana.data.instrument_data.InstrumentData.histogram`               size distributions in a grid of panels                           :doc:`/tutorials/histogram`
:class:`~pypana.plots.efficiency.plot.CollectionEfficiencyPlot`             a collection efficiency over the diameter                        :doc:`/tutorials/collection_efficiency`
:meth:`~pypana.data.instrument_data.InstrumentData.heatmap`                 many scans over time and diameter, colored by concentration      :doc:`/tutorials/heatmap`
:meth:`~pypana.data.instrument_data.InstrumentData.time_series`             counter or photometer samples over time                          :doc:`/tutorials/time_series`
=========================================================================== ================================================================ =======================================

Elements
--------

Elements are of two kinds:

    - **Drawings** draw into each panel, e.g. :class:`~pypana.plots.histograms.elements.Histogram`,
      :class:`~pypana.plots.histograms.elements.LinePlot` or :class:`~pypana.plots.heatmap.elements.Heatmap`.
      A drawing belongs to one kind of plot, so a type checker rejects a
      :class:`~pypana.plots.heatmap.elements.Heatmap` added to a histogram.
    - **Settings** apply to the whole figure and fit every plot:
      :class:`~pypana.plots.base.settings.Title`, :class:`~pypana.plots.base.settings.FigureSize`,
      :class:`~pypana.plots.base.settings.Axis`, :class:`~pypana.plots.base.settings.Grid`,
      :class:`~pypana.plots.base.settings.Spines`, :class:`~pypana.plots.base.settings.Legend`,
      :class:`~pypana.plots.base.settings.Font` and :class:`~pypana.plots.base.settings.BackgroundColor`.

Defaults and keys
~~~~~~~~~~~~~~~~~

Every kind of plot starts with its defaults, the elements of the figure above:

.. literalinclude:: code/plotting/04_defaults.py
    :language: python

An element with a key replaces an earlier one with the same key, so the last one wins. Every setting has a key
(an :class:`~pypana.plots.base.settings.Axis` one per axis), and so do drawings that exist once per plot, such as
:class:`~pypana.plots.histograms.elements.Histogram`. Fields you leave unset are taken from the default with the
same key. Elements without a key are all drawn.

.. literalinclude:: code/plotting/05_keys.py
    :language: python

.. figure:: /_static/plotting/05_keys.svg
    :alt: Histogram with replaced style, new label and two curves
    :width: 100%

    The second Histogram replaced the first; the new x label kept the scale and ticks of the default.

Colors
~~~~~~

Each drawing has its own colors: a single hex color, or a cycle of them like the ones in
:class:`~pypana.plots.base.colors.ColorCycle`. :meth:`ColorCycle.rainbow(n) <pypana.plots.base.colors.ColorCycle.rainbow>`
and :meth:`ColorCycle.viridis(n) <pypana.plots.base.colors.ColorCycle.viridis>` spread ``n`` colors along a gradient.
Within a drawing, every scan keeps its color in all panels.

.. literalinclude:: code/plotting/06_colors.py
    :language: python

.. figure:: /_static/plotting/06_colors.svg
    :alt: Two panels sharing a scan
    :width: 100%

    Scan 14 has the same color in both panels.

Settings
~~~~~~~~

Settings change the figure as a whole. Sizes are in pixels unless a unit is given, and an
:class:`~pypana.plots.base.settings.Axis` sets label, limits, scale and ticks of one axis.

.. literalinclude:: code/plotting/07_settings.py
    :language: python

.. figure:: /_static/plotting/07_settings.svg
    :alt: Histogram with all settings
    :width: 100%

    The fitted plot with size, font, grid, spines, legend and background set.

Slider
~~~~~~

A :class:`~pypana.plots.base.param.ParamSlider` in the selection browses its values in one figure. Values the plot
cannot show are skipped, and ``{}`` in any text of an element is replaced by the current value.

.. literalinclude:: code/plotting/08_slider.py
    :language: python

.. figure:: /_static/plotting/08_slider.svg
    :alt: Histograms with a slider
    :width: 100%

    The first step of the slider; in the notebook, the slider switches between the scans.

Architecture
------------

Under the surface, a plot passes through four stages:

.. code-block:: text

    data.histogram(...) + elements  ──►  plot.content()  ──►  PlotlyRenderer  ──►  plotly Figure
    selection and elements               settings and         the only part        shown, saved
    (nothing computed)                   marks per panel      that knows plotly    or changed

1. The :class:`~pypana.plots.base.plot.Plot` holds the selection and the added elements. Its subclass
   (e.g. :class:`~pypana.plots.histograms.matrix.HistogramMatrix`) knows the data of each panel, the defaults and
   which slider values are valid.
2. :meth:`~pypana.plots.base.plot.Plot.content` resolves the elements and lets every drawing turn the data of each
   panel (e.g. a :class:`~pypana.plots.histograms.panel.HistogramPanel`) into marks.
3. Marks are the few shapes there are: :class:`~pypana.plots.base.marks.Line`, :class:`~pypana.plots.base.marks.Bins`,
   :class:`~pypana.plots.base.marks.Points`, :class:`~pypana.plots.base.marks.VLine`,
   :class:`~pypana.plots.base.marks.VBand` and :class:`~pypana.plots.base.marks.ColorMesh`.
4. The :class:`~pypana.plots.base.renderer.PlotlyRenderer` draws the marks and applies the settings.

You can look at each stage. :meth:`~pypana.plots.base.plot.Plot.content` shows what a plot computes:

.. literalinclude:: code/plotting/09_content.py
    :language: python

:meth:`~pypana.plots.base.plot.Plot.render` gives the plotly figure itself, for anything plotly offers but pypana does not:

.. literalinclude:: code/plotting/10_render.py
    :language: python

.. figure:: /_static/plotting/10_render.svg
    :alt: Histogram with a red title
    :width: 100%

    A title color set through plotly.

Extending pypana
----------------

Your own element
~~~~~~~~~~~~~~~~

A drawing is a small class: a :class:`~pypana.plots.base.element.PanelDrawing` of a panel type, declared with
:func:`~pypana.plots.base.element.validated_dataclass` so its fields are checked like those of the built-in
elements. Its :meth:`~pypana.plots.base.element.PanelDrawing.draw` returns the marks for one panel. Colors of a cycle
are given as :class:`~pypana.plots.base.colors.Auto`, so pypana assigns them per scan like for any other drawing.

.. literalinclude:: code/plotting/11_own_element.py
    :language: python

.. figure:: /_static/plotting/11_own_element.svg
    :alt: Histograms with a line at each geometric mean
    :width: 100%

    A line at the geometric mean of each scan, in the color of its histogram.

Your own plot type
~~~~~~~~~~~~~~~~~~

A new kind of plot needs a panel type, its drawings and a :class:`~pypana.plots.base.plot.Plot` with three methods:
:meth:`~pypana.plots.base.plot.Plot.panel` gives the data of a panel, :meth:`~pypana.plots.base.plot.Plot.is_valid`
says which slider values can be shown, and :meth:`~pypana.plots.base.plot.Plot.defaults` gives the elements every
plot of this kind starts with. Everything else, from ``+`` to the slider and saving, comes with it.

.. literalinclude:: code/plotting/12_own_plot.py
    :language: python

.. figure:: /_static/plotting/12_own_plot.svg
    :alt: Total concentration per scan
    :width: 100%

    The total concentration of each scan, with the default points replaced by red ones.

Saving
------

:meth:`~pypana.plots.base.plot.Plot.save` writes HTML, which stays interactive and works offline, or an image such
as PNG, SVG or PDF.

.. literalinclude:: code/plotting/13_save.py
    :language: python

Conclusion
----------

You now know how every plot of pypana is built, and how to add what is missing. The tutorials of the single kinds of
plots show their elements in detail, starting with the :doc:`/tutorials/histogram` tutorial.

For further quick reference, here are the methods every plot has:

.. autoclass:: pypana.plots.base.plot.Plot
   :members: content, render, show, save, defaults, panel, is_valid
   :noindex:
