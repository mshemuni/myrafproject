myraf stat
==========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: stat

Examples
--------

.. code-block:: console

   $ myraf stat "night*.fits"
         image        npix        mean              stddev        min     max
   ----------------- ----- ------------------ ------------------ ------ -------
   /data/night1.fits 30000  7838.991533333333  949.0142880548638 5582.0 22907.0
   /data/night2.fits 30000           8457.384 1436.9495070252788 3759.0 22907.0
   /data/night3.fits 30000  9173.500466666666 1505.9158861044164 3759.0 22466.0
   /data/night4.fits 30000 10481.463466666666   1901.91376630605 3759.0 22466.0

Pixels that are masked are left out. In the window: :menuselection:`Measure --> Statistics`; the list of files shows the same
numbers under each file.
