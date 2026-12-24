myraf ccdproc
=============

..
   The files of the examples:

   >>> import numpy as np
   >>> from myraflib import Fits
   >>> from astropy.io.fits import Header
   >>> noise = np.random.default_rng(1)
   >>> for kind, level, exposure in (("zero", 100, 0), ("dark", 130, 60), ("flat", 20000, 5), ("m51-", 1500, 300)):
   ...     for number in range(1, 5):
   ...         header = Header({"EXPTIME": exposure, "BUNIT": "adu"})
   ...         image = Fits.from_data_header(noise.normal(level, 5, (100, 120)), header)
   ...         image = image.save(f"{kind}{number}.fits")

.. command:: ccdproc

Examples
--------

A whole calibration. First the master zero. The darks and the flats have the zero in them as well, so it is subtracted from
them before they are combined:

.. code-block:: console

   $ myraf combine "zero*.fits" --kind zero --output master-zero.fits
   wrote master-zero.fits
   $ myraf ccdproc "dark*.fits" --zero master-zero.fits --output-dir work
   wrote 4 image(s) to work
   $ myraf combine "work/dark*.fits" --kind dark --output master-dark.fits
   wrote master-dark.fits
   $ myraf ccdproc "flat*.fits" --zero master-zero.fits --dark master-dark.fits --output-dir work
   wrote 4 image(s) to work
   $ myraf combine "work/flat*.fits" --kind flat --output master-flat.fits
   wrote master-flat.fits

Then the images:

.. code-block:: console

   $ myraf ccdproc "m51-*.fits" --zero master-zero.fits --dark master-dark.fits --flat master-flat.fits -o reduced
   wrote 4 image(s) to reduced

The corrections are made in this order, whatever the order of the options. The dark is scaled to the exposure of each image.
An image that has had a correction is refused, so that none is made twice; ``--force`` makes it all the same.

If you have flats in several filters, :doc:`group` lists which files belong together. In the window:
:menuselection:`Calibrate --> CCDProc`.
