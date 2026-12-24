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

``moon.png`` becomes ``fits/moon.fits``. Colours become grey. In the window:
:menuselection:`Tools --> Import pictures, video or cube`.
