myraf p2s
=========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: p2s

Examples
--------

.. code-block:: console

   $ myraf p2s horsehead.fits --xy 107 519 --xy 325 590
   # pixel positions count from 0 (add 1 for IRAF/DS9)
          image           x     y           ra                dec
                         pix   pix         deg                deg
   -------------------- ----- ----- ----------------- -------------------
   /data/horsehead.fits 107.0 519.0  85.36983494...       -2.43797167...
   /data/horsehead.fits 325.0 590.0 85.30869818...       -2.41804293...

RA and Dec are ICRS, in degrees. The image needs a WCS; :doc:`solve` finds it. In the window:
:menuselection:`Measure --> WCS`, with *RA and Dec of pixels*.
