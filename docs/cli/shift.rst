myraf shift
===========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: shift

Examples
--------

.. code-block:: console

   $ myraf shift "night*.fits" --dx 10 --dy -4 --output-dir moved
   wrote 4 image(s) to moved
   $ myraf shift night1.fits --dx 0.5 --interpolant poly3 --match-iraf --output-dir iraf
   wrote 1 image(s) to iraf

A shift by whole pixels copies them exactly. Any other calculates new ones; ``--match-iraf`` does this as IRAF does, to the last
digit. RA and Dec stay right. What the image does not cover any more is masked. In the window:
:menuselection:`Geometry --> Shift`.
