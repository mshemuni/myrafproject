myraf hselect
=============

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: hselect

Examples
--------

.. code-block:: console

   $ myraf hselect "night*.fits" --keys FILTER GAIN
         image        key   value     comment
   ----------------- ------ ----- ----------------
   /data/night1.fits FILTER     V Detector: Filter
   /data/night1.fits   GAIN    --               --
   /data/night2.fits FILTER     R Detector: Filter
   /data/night2.fits   GAIN    --               --
   /data/night3.fits FILTER     V Detector: Filter
   /data/night3.fits   GAIN    --               --
   /data/night4.fits FILTER     R Detector: Filter
   /data/night4.fits   GAIN    --               --

A keyword that a file does not have is shown as ``--``. In the window: :menuselection:`Header --> Hselect`.
