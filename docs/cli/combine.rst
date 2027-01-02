myraf combine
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
   >>> for number in range(1, 5):
   ...     image = Fits.from_path(f"m51-{number}.fits").imarith(20 * number, "+", save_to="aligned")
   ...     image = image.shift(4 * number - 4)

.. command:: combine

Examples
--------

``--kind`` chooses what IRAF's tasks ``zerocombine``, ``darkcombine`` and ``flatcombine`` do, but flats are scaled by
their median. Any option you add changes that.

.. code-block:: console

   $ myraf combine "zero*.fits" --kind zero --output master-zero.fits
   wrote master-zero.fits: average of 4 images, minmax left out 25 %: median 99.89 to 100 -> 98.23 adu, noise 4.88 to 5.04 -> 2.59, values 87.34 to 108.1
   $ myraf combine "dark*.fits" --kind dark --reject avsigclip --output master-dark.fits
   wrote master-dark.fits: average of 4 images scaled by exposure, avsigclip left out 0.84 %: median 130 -> 130 adu, noise 4.91 to 5 -> 2.57, values 116.8 to 140.7
   $ myraf combine "m51-*.fits" --method median --output m51.fits
   wrote m51.fits: median of 4 images brought to one mean: median 1500 -> 1500 adu, noise 4.94 to 5.06 -> 2.76, values 1488 to 1510

The note has the numbers that one would look at first: which part of the values was left out, the median, the noise, and the
lowest and the highest value of the new image. Before an arrow stands what the images had, from the lowest to the highest, and
after it what the new one has. Here four images together have half the noise of one. It is the noise from one pixel to the next,
without stars and slopes. For flats the differences between the pixels are in it, and those do not get less.

Images of a field are aligned first (:doc:`align`). What an image does not cover is left out, and the note says how many images
each pixel has. The sky changes in a night, so there would be a step where some of the images end. To prevent it, a constant is
added to each image first, and the sky of all has one level, the mean of their means.

.. code-block:: console

   $ myraf combine "aligned/*.fits" --output deep.fits
   wrote deep.fits: average of 4 images (at least 1 at each pixel, all at 90 %) brought to one mean: median 1520 to 1580 -> 1550 adu, noise 4.94 to 5.06 -> 2.6, values 1535 to 1566

``--zero`` chooses another level, with the same values as in :doc:`fix-sky`. ``median`` is more exact, as a few bright pixels
change a mean; ``0.0`` is without the sky; ``0`` is the sky of the first image. ``none`` leaves the sky as it is, as IRAF does. An
average does not change by it where every image has the pixel.

``--method sum`` adds fewer images there, as IRAF does, so the average is the better choice.

What the kinds start with:

.. list-table::
   :header-rows: 1

   * - Kind
     - Method
     - Left out
     - Scaled by
     - Sky
   * - ``plain``
     - average
     - nothing
     - nothing
     - one mean
   * - ``zero``
     - average
     - the highest value (minmax)
     - nothing
     - as it is
   * - ``dark``
     - average
     - the highest value (minmax)
     - the exposure
     - as it is
   * - ``flat``
     - average
     - values far from the others (avsigclip)
     - the median
     - as it is

IRAF scales flats by their mode, the most frequent value. Where the corners of a flat are darker, no value is much more
frequent than the others, and IRAF's estimate can be several percent off. Then pixels of the master flat can be wrong. The median
does not have this problem. For the same master flat as IRAF's, add ``--scale mode``:

.. code-block:: console

   $ myraf combine "flat*.fits" --kind flat --scale mode --output master-flat-iraf.fits
   wrote master-flat-iraf.fits: average of 4 images scaled by mode, avsigclip left out 0.79 %: median 20000 -> 20000 adu, noise 4.98 to 5.07 -> 2.61, values 19983 to 20010

Where the camera has dead pixels, a flat is 0 or below, and an image divided by it would be infinite there. So
``--kind flat`` first raises every pixel below 1 to 1, like ``minreplace`` of IRAF's ``ccdproc``. Correct the flats with the
zero and the dark before. ``--minreplace`` sets another value:

.. code-block:: console

   $ myraf combine "flat*.fits" --kind flat --minreplace 100 --output master-flat.fits
   wrote master-flat.fits: average of 4 images scaled by median, avsigclip left out 0.85 %: median 20000 -> 20000 adu, noise 4.98 to 5.07 -> 2.6, values 19987 to 20011

Flats that you brought to a mean of 1 are left as they are, with a warning, as normal pixels are below 1 too. For them give a
small value, such as ``--minreplace 0.001``.

:doc:`reduce` makes the masters of a night by itself, and :doc:`ccdproc` shows its steps. In the window: :menuselection:`Calibrate --> Combine`.
