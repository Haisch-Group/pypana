Data Overview - Histogram
=========================

This short example walks through getting an overview of imported data by plotting a histogram of measurements.

.. tip::
    All figures are interactive when you run the code: hover for values, zoom with the mouse, and click legend
    entries to hide them. The images on this page are static exports.
    The notebook :download:`histogram.ipynb <../../../JupyterNotebooks/tutorials/histogram.ipynb>` holds the code
    of this tutorial, already executed.

Loading the data
----------------

The pypana package can read the output of many different aerosol measurement devices.
You don't have to change your import code for different devices. Although you can still manually select the device,
pypana provides the :class:`~pypana.readers.discovery.SmartReader` class
that automatically chooses the correct reader of the  :mod:`~pypana.readers` module for you.

.. important::
    For this tutorial, we will use one of the example files, specifically :file:`/ExampleFiles/20250822_PALAS_WELAS.txt`.
    You can either directly pass the file path as a string to the :class:`~pypana.readers.discovery.SmartReader`,
    or select the file to read in an interactive dialogue. The paths are relative to :file:`/JupyterNotebooks/tutorials`.

.. literalinclude:: code/histogram/01_load.py
    :language: python

The data of your measurements is now successfully loaded into the data object.
The :class:`~pypana.data.instrument_data.InstrumentData` object stores a :class:`~pypana.data.measurement.Measurement`
object per loaded measurement and acts as a wrapper. To perform data manipulation, you can either modify each
:class:`~pypana.data.measurement.Measurement` object individually, or apply transformations to all simultaneously by using the
:class:`~pypana.data.instrument_data.InstrumentData` object as a proxy.

.. hint::
    Depending on how much low-level checks you want to perform on the loaded data, instead of printing the length,
    there are some other methods available:

    - :meth:`~pypana.data.instrument_data.InstrumentData.summary` to get a pandas DataFrame with key attributes per measurement,
    - and :meth:`info(verbose=True) <pypana.data.instrument_data.InstrumentData.info()>` to show the underlying datastructure in great detail.


Plotting a histogram
--------------------

You can now plot the loaded data as histogram. The magic happens when calling the :meth:`~pypana.data.instrument_data.InstrumentData.histogram`.
It returns a ready plot, which you extend with elements added by ``+``. The following subsections introduce some use cases.

.. hint::
    How plots are built from elements, how to style them and how to add your own is explained in the
    :doc:`/tutorials/plotting` tutorial.

In general, you have to specify three things:
    1. which data to display (measurements)
    2. what to display — the data type. You can pass it however is convenient: a string (``"dN"``, ``"dN/dlogdp"``), a :obj:`~pypana.data.defs.quantity.Quantity` (defaults to per-bin, e.g. :attr:`Quantity.NUMBER<pypana.data.defs.quantity.Quantity.NUMBER>` ≡ ``"dN"``), or a :class:`~pypana.data.defs.data_type.DataType` (built directly or via DataType.parse(...)). These are the :data:`~pypana.data.defs.data_type.DataTypeLike` accepted everywhere a data type is asked for.
    3. how to display (elements added with ``+``)


Single measurement
~~~~~~~~~~~~~~~~~~

The following code plots the simplest of all histograms, just one single measurement for easy analysis.
Great to visualize specific data.

.. literalinclude:: code/histogram/02_single.py
    :language: python

.. figure:: /_static/histogram/02_single.svg
    :alt: Histogram of a single measurement
    :width: 100%

    Histogram of a single measurement with no additional elements.

As you can see, it produces a valid histogram of the measured data. But there are some things to note:

    - The x-axis covers the entire measurement's device's range. In this case, the data is centered in the lower portion of the range.
    - X/Y-labels and the legend are automatically generated, there is no title.
    - The bars have no border.
    - A histogram is nice, but showing an additional function is nicer.

We can solve this by adding some elements. Note that the datatype to plot is now given as specific
:class:`~pypana.data.defs.data_type.DataType` object. It encapsulates all possible datatypes supported by pypana,
but you can still default to their textual representations, as in the first histogram.

.. literalinclude:: code/histogram/03_single_elements.py
    :language: python

.. figure:: /_static/histogram/03_single_elements.svg
    :alt: Histogram of a single measurement with elements
    :width: 100%

    Histogram of a single measurement with additional elements.

To save a plot instead of showing it, call ``.save("./path/to/save.png")`` on it.

Multiple measurements
~~~~~~~~~~~~~~~~~~~~~

The following code plots multiple histograms together. Great to compare a trend over different measurements.

.. note::

    1.  The histograms are plotted on top of each other, starting with the first specified measurement.
        Each measurement gets the next color of the color cycle of :class:`~pypana.plots.histograms.elements.Histogram`.
        A single color instead of a cycle plots all measurements in the same color.

    2.  When dividing by the total concentration (see `Relative values`_), the measurements are normalized
        individually. Therefore, differences in magnitude between single measurements are not preserved.

Let's get a little bit more fancy with the histograms and show the number concentration of four different
measurements. We can select multiple measurements by passing them as a tuple, as well as change
the label of the legend.

The left plot displays the measurements as bars, while the right displays them as stairs to less obstruct the other measurements.

.. literalinclude:: code/histogram/04_multi_bars.py
    :language: python

.. literalinclude:: code/histogram/05_multi_stairs.py
    :language: python

.. grid:: 2

    .. grid-item::

        .. figure:: /_static/histogram/04_multi_bars.svg

            Multiple histograms as bars.

    .. grid-item::

        .. figure:: /_static/histogram/05_multi_stairs.svg

            Multiple histograms as stairs.


Multiple histograms
~~~~~~~~~~~~~~~~~~~

The following code plots a matrix of histograms, each subplot may contain one or multiple histograms.
Great to get an overview of the collected data.

You can specify the measurements to show in the matrix like before, but this time as a 2-dimensional list in row-major order.
Each entry represents one subplot. All subplots share their axes, and each measurement appears once in the legend:
clicking it hides the measurement in every subplot.

.. note::

    When adding a curve such as a fit or the cumulative share, the reference measurement is the first one
    specified for that subplot.

.. literalinclude:: code/histogram/06_matrix_stairs.py
    :language: python

.. figure:: /_static/histogram/06_matrix_stairs.svg
    :alt: Matrix histogram
    :width: 100%

    Histogram matrix of multiple different measurements.

.. literalinclude:: code/histogram/07_matrix_single.py
    :language: python

.. figure:: /_static/histogram/07_matrix_single.svg
    :alt: Matrix histogram
    :width: 100%

    Histogram matrix of a single measurement each.

Fits and highlights
~~~~~~~~~~~~~~~~~~~

Once a measurement is fitted, its fit can be drawn over the histogram. Great to judge the fit and to mark
characteristic diameters.

:class:`~pypana.plots.histograms.elements.LinePlot` draws a curve of the first measurement in each subplot: its fit
(``"fit_pdf"``, optionally with the single modes), the cumulative share of the data (``"cdf"``) or of the fit
(``"fit_cdf"``), a given fit, or a function of the values. :class:`~pypana.plots.histograms.elements.HighlightPlot`
marks the median and a range between two quantiles, :class:`~pypana.plots.histograms.elements.Quantiles` draws lines
at quantiles, both of the fit or of the data.

.. literalinclude:: code/histogram/08_fits.py
    :language: python

.. figure:: /_static/histogram/08_fits.svg
    :alt: Histogram with fit, highlight and quantiles
    :width: 100%

    A lognormal fit with the quartile range of the fit and the 10 % and 90 % quantiles of the data.

Relative values
~~~~~~~~~~~~~~~

The third argument of :meth:`~pypana.data.instrument_data.InstrumentData.histogram` transforms the values.
``"relative"`` divides each measurement by its total concentration, so measurements of different strength compare
by their shape; a function transforms the values in any other way. Great to compare size distributions.

.. literalinclude:: code/histogram/09_relative.py
    :language: python

.. figure:: /_static/histogram/09_relative.svg
    :alt: Relative histograms
    :width: 100%

    The four measurements from above, each divided by its total concentration.

Browsing measurements
~~~~~~~~~~~~~~~~~~~~~

A :class:`~pypana.plots.base.param.ParamSlider` instead of a measurement adds a slider to the figure, which switches
between the measurements. Great to go through a whole file. Measurements without the selected data type are skipped.

.. literalinclude:: code/histogram/10_slider.py
    :language: python

.. figure:: /_static/histogram/10_slider.svg
    :alt: Histogram with a slider
    :width: 100%

    The first measurement of the slider; in the notebook, the slider switches between all of them.

Conclusion
----------

The showcased plots only cover some of the elements. All of them are listed in
:mod:`~pypana.plots.histograms.elements`, and :doc:`/tutorials/plotting` shows the settings every plot shares.

After the first visual impressions of the data, you might want to modify it.
You can always create your own plots based on pypana data and access the :class:`~pypana.data.instrument_data.InstrumentData`
or a :class:`~pypana.data.measurement.Measurement` directly to extract the necessary information.
The :doc:`/tutorials/data_manipulation` tutorial will help you with that.

For further quick reference, here are all arguments:

.. automethod:: pypana.data.instrument_data.InstrumentData.histogram
   :noindex:
