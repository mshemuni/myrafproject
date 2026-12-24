myraf daofind
=============

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: daofind

Examples
--------

``--fwhm``, the width of the stars in pixels, matters most. A higher ``--threshold`` finds fewer stars.

.. code-block:: console

   $ myraf daofind horsehead.fits --fwhm 5 --threshold 10 --format csv > stars.csv
   $ myraf show horsehead.fits --positions stars.csv --output stars.png
   wrote stars.png

:doc:`phot` measures the stars of such a table. In the window: :menuselection:`Measure --> Detection`,
with *stars (daofind)*.
