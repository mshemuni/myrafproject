myraf group
===========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: group

Examples
--------

.. code-block:: console

   $ myraf group "night*.fits" --keys FILTER
   # group 1: FILTER='V' (2 image(s))
         image
   -----------------
   /data/night1.fits
   /data/night3.fits
   # group 2: FILTER='R' (2 image(s))
         image
   -----------------
   /data/night2.fits
   /data/night4.fits

With more than one keyword, the files of a group have the same value of each. In the window: *Group by…* in the menu of a
group (:doc:`/gui/importing`).
