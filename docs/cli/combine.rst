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

``--kind`` chooses what IRAF's tasks ``zerocombine``, ``darkcombine`` and ``flatcombine`` do. Any option you add changes that.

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
     - the mode

:doc:`ccdproc` shows a whole calibration. In the window: :menuselection:`Calibrate --> Combine`.
