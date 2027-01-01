myraf rotate
============

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: rotate

Examples
--------

.. code-block:: console

   $ myraf rotate "night*.fits" --degrees 90 --output-dir turned
   wrote 4 image(s) to turned
   $ myraf rotate "night*.fits" --degrees -2.5 --boundary constant --constant 0 --output-dir straight
   wrote 4 image(s) to straight

The size stays the same, so corners may be cut off, and the new corners, which the image does not cover, are masked. RA and
Dec stay right. In the window: :menuselection:`Geometry --> Rotate`.
