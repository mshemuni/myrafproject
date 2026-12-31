myraf clean
===========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: clean

Examples
--------

``--gain`` and ``--readnoise`` are those of your camera. They tell how much noise a pixel has, and so which ones stand out too
much.

.. code-block:: console

   $ myraf clean night1.fits --gain 1.6 --readnoise 5 --output-dir cleaned
   wrote 1 image(s) to cleaned

The result is in electrons, unless you give ``--no-gain-apply``. Only the pixels that a cosmic ray has hit get new
values. If cosmic rays remain, lower ``--sigclip``. If the centres of stars are taken for cosmic rays, raise ``--objlim``. In
the window: :menuselection:`Calibrate --> Cosmic clean`.
