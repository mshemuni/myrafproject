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

With ``--wide`` a star has one row, however many apertures there are. What depends on the aperture has its radius in its name.
The three stars that are the brightest in the larger one:

.. code-block:: console

   $ myraf phot frame1.fits --positions stars.csv --apertures 4 6 --wide --itime EXPTIME --sort mag_6 --limit 3 \
       --save phot.ecsv --format compact
   wrote 9 row(s) to phot.ecsv
   # rows: 3 of 9, smallest mag_6 first; columns: 10 of 35; all in phot.ecsv
   # all rows: image=frame1.fits, flag_4="", flag_6="", itime=EXPTIME, epadu=1, zmag=25
   # pixels count from 0
   id,x_centroid,y_centroid,mag_4,mag_err_4,mag_6,mag_err_6
   8,18.4,294.34,15.3584,0.0081,15.1656,0.0104
   7,174.21,286.57,15.9376,0.0255,15.78,0.034
   6,246.89,272.44,16.2339,0.0532,16.0529,0.0696

Follow the stars through a night. The images need not be aligned: the positions are those on the first one, and each of the
others is matched to it by the pattern of its stars.

.. code-block:: console

   $ myraf phot "frame*.fits" --positions stars.csv --track --itime EXPTIME --format csv > night.csv

Without positions, ``--track`` measures all the clean stars of the reference. :meth:`~myraflib.Fits.photometry` explains the
columns of the table. In the window: :menuselection:`Measure --> Photometry`.

To compare one star with others through a night, use :doc:`lightcurve`.
