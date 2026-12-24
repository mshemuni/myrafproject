myraf bin
=========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: bin

Examples
--------

.. code-block:: console

   $ myraf bin "night*.fits" --factor 2 --output-dir binned
   wrote 4 image(s) to binned
   $ myraf bin "night*.fits" --factor 4 1 --method sum --output-dir columns
   wrote 4 image(s) to columns

At the right and upper edges, pixels that do not fill a block make one of their own. RA and Dec stay right. In the window:
:menuselection:`Geometry --> Bin`.
