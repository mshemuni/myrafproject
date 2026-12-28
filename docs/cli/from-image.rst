myraf from-image
================

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().crop(0, 0, 60, 40).show(output="moon.png")
   PosixPath('moon.png')

.. command:: from-image

Examples
--------

.. code-block:: console

   $ myraf from-image "*.png" --output-dir fits
   wrote 1 image(s) to fits

``moon.png`` becomes ``fits/moon.fits``. Colours become grey, and the bottom row of the picture is row 0, so that MYRaf shows
the image the same way up. :doc:`convert` makes pictures from images. In the window:
:menuselection:`Tools --> Import pictures, video or cube`.
