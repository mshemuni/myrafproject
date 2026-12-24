myraf extract
=============

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: extract

Examples
--------

It finds all that is brighter than the sky around it, stars and others, and measures the shape and the brightness of each. For
stars only, use :doc:`daofind`.

.. code-block:: console

   $ myraf extract horsehead.fits --threshold 5 --n-pixels 10 --format csv > sources.csv
   $ myraf show horsehead.fits --positions sources.csv --output sources.png
   wrote sources.png

In the window: :menuselection:`Measure --> Detection`, with *sources (extract)*.
