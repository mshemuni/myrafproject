myraf background
================

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: background

Examples
--------

Without ``--output-dir`` it prints the level of the sky and its noise. With it, it writes the background as an image, which you
can then subtract:

.. code-block:: console

   $ myraf background horsehead.fits
          image          background     rms
   -------------------- ----------- ---------
   /data/horsehead.fits 10149.47... 581.77...
   $ myraf background horsehead.fits --output-dir maps
   wrote 1 background map(s) to maps
   $ myraf arith horsehead.fits sub maps/horsehead.fits --output-dir flat-sky
   wrote 1 image(s) to flat-sky

``--box-size`` must be larger than the stars, or they become a part of the background. In the window:
:menuselection:`Measure --> Detection`, with *sky background*.
