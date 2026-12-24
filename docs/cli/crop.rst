myraf crop
==========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> Fits.sample().save("horsehead.fits")
   Fits('/data/horsehead.fits')

.. command:: crop

Examples
--------

.. code-block:: console

   $ myraf crop horsehead.fits --x 400 --y 300 --width 300 --height 350 --output-dir parts
   wrote 1 image(s) to parts

``--x`` and ``--y`` count from 0, or from 1 with ``--one-based``. The part must be on every image: this is checked before the first
one changes. RA and Dec stay right. In the window: :menuselection:`Geometry --> Crop`, where you can draw the part.
