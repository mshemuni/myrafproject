myraf show
==========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: show

Examples
--------

.. code-block:: bash

   myraf show night1.fits
   myraf show "night*.fits" --interval 500

This opens a window, which needs Qt (it comes with ``myraf[gui]``) or Tk. Several images play one after another. To look at
images more closely, use :doc:`the window </gui/viewing>`.

With ``--output`` no window is needed, so it also works on a server:

.. code-block:: console

   $ myraf daofind night1.fits --fwhm 5 --threshold 10 --format csv > stars.csv
   $ myraf show night1.fits --positions stars.csv --output night1.png
   wrote night1.png
   $ myraf show "night*.fits" --output night.gif
   wrote night.gif
