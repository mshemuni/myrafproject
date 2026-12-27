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

.. command:: combine

Examples
--------

``--kind`` chooses what IRAF's tasks ``zerocombine``, ``darkcombine`` and ``flatcombine`` do, but flats are scaled by
their median. Any option you add changes that.

.. code-block:: console

   $ myraf combine "zero*.fits" --kind zero --output master-zero.fits
   wrote master-zero.fits
   $ myraf combine "dark*.fits" --kind dark --reject avsigclip --output master-dark.fits
   wrote master-dark.fits
   $ myraf combine "m51-*.fits" --method median --output m51.fits
   wrote m51.fits

What the kinds start with:

.. list-table::
   :header-rows: 1

   * - Kind
     - Method
     - Left out
     - Scaled by
   * - ``plain``
     - average
     - nothing
     - nothing
   * - ``zero``
     - average
     - the highest value (minmax)
     - nothing
   * - ``dark``
     - average
     - the highest value (minmax)
     - the exposure
   * - ``flat``
     - average
     - values far from the others (avsigclip)
     - the median

IRAF scales flats by their mode, the most frequent value. Where the corners of a flat are darker, no value is much more
frequent than the others, and IRAF's estimate can be several percent off. Then pixels of the master flat can be wrong. The median
does not have this problem. For the same master flat as IRAF's, add ``--scale mode``:

.. code-block:: console

   $ myraf combine "flat*.fits" --kind flat --scale mode --output master-flat-iraf.fits
   wrote master-flat-iraf.fits

Where the camera has dead pixels, a flat is 0 or below, and an image divided by it would be infinite there. So
``--kind flat`` first raises every pixel below 1 to 1, like ``minreplace`` of IRAF's ``ccdproc``. Correct the flats with the
zero and the dark before. ``--minreplace`` sets another value:

.. code-block:: console

   $ myraf combine "flat*.fits" --kind flat --minreplace 100 --output master-flat.fits
   wrote master-flat.fits

Flats that you brought to a mean of 1 are left as they are, with a warning, as normal pixels are below 1 too. For them give a
small value, such as ``--minreplace 0.001``.

:doc:`ccdproc` shows a whole calibration. In the window: :menuselection:`Calibrate --> Combine`.
