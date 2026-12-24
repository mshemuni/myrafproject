myraf value
===========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: value

Examples
--------

The same pixel, counted from 0 and from 1:

.. code-block:: console

   $ myraf value horsehead.fits --xy 107 519
   # pixel positions count from 0 (add 1 for IRAF/DS9)
          image          x   y  value
   -------------------- --- --- -----
   /data/horsehead.fits 107 519 20398
   $ myraf value horsehead.fits --xy 108 520 --one-based
   # pixel positions count from 1 (IRAF/DS9)
          image          x   y  value
   -------------------- --- --- -----
   /data/horsehead.fits 108 520 20398

In the window: :menuselection:`Measure --> Statistics`, with *Pixel values at these positions:*.
