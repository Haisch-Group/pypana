Collection Efficiency
=====================

This short example walks through computing the size-resolved collection efficiency of a
size-selective device - such as an impactor - from paired upstream and downstream measurements,
and extracting its cut diameter.

.. tip::
    All figures are interactive when you run the code: hover for values, zoom with the mouse, and click legend
    entries to hide them. The images on this page are static exports.
    The notebook :download:`collection_efficiency.ipynb <../../../JupyterNotebooks/tutorials/collection_efficiency.ipynb>`
    holds the code of this tutorial, already executed.

Loading the data
----------------

As in the :doc:`/tutorials/histogram` tutorial, we let the :class:`~pypana.readers.discovery.SmartReader`
pick the correct reader for us.

.. important::
    A collection-efficiency study measures each particle size twice: once *upstream* of the device
    (the undisturbed aerosol) and once *downstream* (after the device removed part of it). This tutorial
    uses :file:`/ExampleFiles/20250822_PALAS_WELAS.txt`, which holds upstream and downstream measurements
    for several sizes - but not in a tidy order, so matching each upstream scan to its downstream
    partner is part of the work below. The paths are relative to :file:`/JupyterNotebooks/tutorials`.

.. literalinclude:: code/collection_efficiency/01_load.py
    :language: python

The measurements rarely give a clean efficiency curve straight away. Two preparation steps come first:
cleaning each distribution, then arranging the trusted pairs.

Cleaning the distributions
--------------------------

The efficiency is built from each measurement's total concentration (:attr:`~pypana.data.measurement.Measurement.total`),
so for e.g. polydisperse aerosols, extra modes would distort it.
Cut the distributions to the size window of interest with
:meth:`~pypana.data.instrument_data.InstrumentData.cut` (on the whole dataset) or
:meth:`~pypana.data.measurement.Measurement.cut` (per measurement), which zeroes the bins outside the bounds
in place.

Here every scan is cut to 0.35-10 µm except the 0.4 µm pair (scans 4 and 5), whose mode sits at the low
end and would be removed by the cut, so it keeps its full distribution:

.. literalinclude:: code/collection_efficiency/02_cut.py
    :language: python

.. tip::
    There are multiple ways to do this. Because
    :meth:`~pypana.data.instrument_data.InstrumentData.keep_measurements` with ``inplace=False`` returns a
    a new :obj:`~pypana.data.instrument_data.InstrumentData` that shares the very same :class:`~pypana.data.measurement.Measurement` objects,
    cutting that view also cuts them in ``data`` - so you select the scans to clean and cut them all at once,
    no per-scan ``if``:

    .. code-block:: python

        to_clean = [key for key in data.measurements if key not in (4, 5)]
        data.keep_measurements(to_clean, inplace=False, verbose=False).cut((0.35e-6, 10e-6))

Arranging the pairs
-------------------

:meth:`~pypana.data.instrument_data.InstrumentData.collection_efficiency` consumes the measurements as
consecutive ``(upstream, downstream)`` pairs. Use
:meth:`~pypana.data.instrument_data.InstrumentData.permute` to keep only the measurements you trust and place
each upstream directly before its downstream. Here we keep the five clean pairs (0.4, 0.7, 1.2, 1.8 and
2.0 µm):

.. literalinclude:: code/collection_efficiency/03_permute.py
    :language: python

.. hint::
    ``permute`` both reorders **and** drops anything you leave out, re-keying the survivors to ``0, 1, 2, …``.

Computing the efficiency
------------------------

For each pair the method computes the fraction the device removed,

.. math::

    \eta = 1 - \frac{N_\text{down}}{N_\text{up}},

where :math:`N` is the total number concentration of a measurement. Each :math:`\eta` belongs to the
geometric mean diameter (:attr:`~pypana.data.measurement.Measurement.geo_mean`) of the upstream
measurement - the size of the particles presented to the device.
:func:`~pypana.analysis.fits.fit_collection_efficiency` then fits a sigmoid to extract the cut diameter
:math:`d_{50}`, the size at which half of the particles are collected.

.. literalinclude:: code/collection_efficiency/04_compute.py
    :language: python

Computing and plotting are separate: the method returns a
:class:`~pypana.data.collection_efficiency.CollectionEfficiency` without plotting anything, so :math:`d_{50}` is
available for your own tables, and a result could also come from two different instruments.

Plotting the efficiency
-----------------------

:class:`~pypana.plots.efficiency.plot.CollectionEfficiencyPlot` shows the result, and elements are added with ``+``
as for every plot (see :doc:`/tutorials/plotting`). :class:`~pypana.plots.efficiency.elements.EfficiencyFit` draws the
fitted curve. A wide ``diameter_range`` draws it well beyond the data points so the full S-shape is shown (the curve
is otherwise only drawn between the smallest and largest data point); the y limits pin the axis to the
full 0-100 % efficiency range.

.. literalinclude:: code/collection_efficiency/05_plot.py
    :language: python

.. figure:: /_static/collection_efficiency/05_plot.svg
    :alt: Collection efficiency with a sigmoid fit
    :width: 100%

    Collection efficiency of the five cleaned pairs with a sigmoid fit. The cut diameter is the 50 %
    crossing.

Choosing the fit
~~~~~~~~~~~~~~~~

The ``model`` argument of :func:`~pypana.analysis.fits.fit_collection_efficiency` selects the fitted curve:

* ``"sigmoid"`` (default) - a symmetric 0 %/100 % curve; reports :math:`d_{50}`.
* ``"gompertz"`` - allows asymmetric asymptotes for skewed efficiency curves.

Without :class:`~pypana.plots.efficiency.elements.EfficiencyFit`, the plot shows only the data points.

.. literalinclude:: code/collection_efficiency/06_gompertz.py
    :language: python

.. literalinclude:: code/collection_efficiency/07_points.py
    :language: python

.. grid:: 2

    .. grid-item::

        .. figure:: /_static/collection_efficiency/06_gompertz.svg

            The same pairs with a Gompertz fit.

    .. grid-item::

        .. figure:: /_static/collection_efficiency/07_points.svg

            The data points only - useful to inspect the pairs before committing to a model.

.. warning::
    The fit-functions are currently an early implementation and may not be fully working. The ``sigmoid`` function
    will always fit between ``0.0`` and ``1.0``. Without the preparation above, the pairs form no S-shape at all
    (some efficiencies are even negative) and the Gompertz fit does not converge.

.. _ce-result:

Reading the result
~~~~~~~~~~~~~~~~~~

Besides plotting, the :class:`~pypana.data.collection_efficiency.CollectionEfficiency` holds every
number for your own tables and plots.

.. literalinclude:: code/collection_efficiency/08_result.py
    :language: python

Making it pretty
~~~~~~~~~~~~~~~~

:class:`~pypana.plots.efficiency.elements.EfficiencyPoints` styles the data points and
:class:`~pypana.plots.efficiency.elements.EfficiencyFit` the fitted curve, both with their own label; the
settings of :doc:`/tutorials/plotting` work as for every plot.

.. literalinclude:: code/collection_efficiency/09_pretty.py
    :language: python

.. figure:: /_static/collection_efficiency/09_pretty.svg
    :alt: Styled collection efficiency
    :width: 100%

    The same curve with a custom title, markers, and fit label.

Conclusion
----------

The showcased plots only cover a few arguments of the
:meth:`~pypana.data.instrument_data.InstrumentData.collection_efficiency` method and the elements of
:mod:`~pypana.plots.efficiency.elements`. Please refer to their documentation for further details.

The :class:`~pypana.data.collection_efficiency.CollectionEfficiency` lets you take the analysis
further - tabulate the per-pair efficiencies, compare :math:`d_{50}` across devices, or build your own plot.
The :doc:`/tutorials/data_manipulation` tutorial will help you with that.

For further quick reference, here are all arguments:

.. automethod:: pypana.data.instrument_data.InstrumentData.collection_efficiency
   :noindex:

.. autofunction:: pypana.analysis.fits.fit_collection_efficiency
   :noindex:
