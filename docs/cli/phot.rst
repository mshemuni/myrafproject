myraf phot
==========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number in (1, 2, 3):
   ...     image = Fits.sample().crop(300 + 7 * number, 300 - 4 * number, 400, 400).hedit("EXPTIME", 60)
   ...     image = image.save(f"frame{number}.fits")

.. command:: phot

Examples
--------

Find the stars of an image, and measure them in two apertures. ``--itime`` is the header keyword of the exposure in seconds:
only with it are the magnitudes and the times in the table right. Without it the exposure is 1 second, as in IRAF, and a
warning says so when the header has another one in ``EXPTIME``.

.. code-block:: console

   $ myraf daofind frame1.fits --fwhm 5 --threshold 10 --format csv > stars.csv
   $ myraf phot frame1.fits --positions stars.csv --apertures 4 6 --itime EXPTIME --format csv > phot.csv

Follow the stars through a night. The images need not be aligned: the positions are those on the first one, and each of the
others is matched to it by the pattern of its stars.

.. code-block:: console

   $ myraf phot "frame*.fits" --positions stars.csv --track --itime EXPTIME --format csv > night.csv

Without positions, ``--track`` measures all the clean stars of the reference. :meth:`~myraflib.Fits.photometry` explains the
columns of the table. In the window: :menuselection:`Measure --> Photometry`.
