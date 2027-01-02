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

:doc:`reduce` does all of this for a whole night, with one command. These are its steps, for when you want to do one of them in
another way. First the master zero. The darks and the flats have the zero in them as well, so it is subtracted from them before
they are combined:

.. code-block:: console

   $ myraf combine "zero*.fits" --kind zero --output master-zero.fits
   wrote master-zero.fits: average of 4 images, minmax left out 25 %: median 99.89 to 100 -> 98.23 adu, noise 4.88 to 5.04 -> 2.59, values 87.34 to 108.1
   $ myraf ccdproc "dark*.fits" --zero master-zero.fits --output-dir work
   4 images: zero: median 130 -> 31.68 to 31.79 adu
   wrote 4 image(s) to work
   $ myraf combine "work/dark*.fits" --kind dark --output master-dark.fits
   wrote master-dark.fits: average of 4 images scaled by exposure, minmax left out 25 %: median 31.68 to 31.79 -> 30.06 adu, noise 5.52 to 5.62 -> 3.64, values 15.38 to 44.89
   $ myraf ccdproc "flat*.fits" --zero master-zero.fits --dark master-dark.fits --output-dir work
   4 images: zero, 0.08333 x dark: median 20000 -> 19899 adu
   wrote 4 image(s) to work
   $ myraf combine "work/flat*.fits" --kind flat --output master-flat.fits
   wrote master-flat.fits: average of 4 images scaled by median, avsigclip left out 0.86 %: median 19899 -> 19899 adu, noise 5.47 to 5.61 -> 3.5, values 19882 to 19912

Then the images:

.. code-block:: console

   $ myraf ccdproc "m51-*.fits" --zero master-zero.fits --dark master-dark.fits --flat master-flat.fits -o reduced
   4 images: zero, 5 x dark, flat: median 1500 -> 1251 to 1252 adu, corners/middle 1.000 -> 1.001 to 1.002
   wrote 4 image(s) to reduced

What was done stands before the files: the corrections, with the factor of the dark, then the median of the images before and
after them, and how bright the four corners are against the middle. After the right flat that is about 1 when the sky is even.
A flat of another filter shows here, for example as ``corners/middle 0.952 -> 1.070``. :doc:`combine` explains the numbers of
the masters.

The corrections are made in this order, whatever the order of the options. The dark is scaled to the exposure of each image.
An image that has had a correction is refused, so that none is made twice; ``--force`` makes it all the same.

If you have flats in several filters, :doc:`group` lists which files belong together, and :doc:`reduce` finds it by itself. In
the window:
:menuselection:`Calibrate --> CCDProc`.
