myraf s2p
=========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: s2p

Examples
--------

.. code-block:: console

   $ myraf s2p horsehead.fits --sky "05:41:00 -02:27:00"
   # pixel positions count from 0 (add 1 for IRAF/DS9)
          image                 x                 y           ra   dec
                               pix               pix         deg   deg
   -------------------- ----------------- ----------------- ----- -----
   /data/horsehead.fits    534.1235215...    475.5504697... 85.25 -2.45
   $ myraf s2p horsehead.fits --ra 85.25 85.37 --dec -2.45 -2.44 --one-based
   # pixel positions count from 1 (IRAF/DS9)
          image                 x                  y           ra   dec
                               pix                pix         deg   deg
   -------------------- ------------------ ----------------- ----- -----
   /data/horsehead.fits     535.1235215...    476.5504697... 85.25 -2.45
   /data/horsehead.fits     107.4049892...    512.7512680... 85.37 -2.44

The pixels may be outside the image. In the window: :menuselection:`Measure --> WCS`, with *pixels of RA and Dec*.
