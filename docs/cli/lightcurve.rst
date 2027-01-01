myraf lightcurve
================

..
   The files of the examples:

   >>> import numpy as np
   >>> from myraflib import Fits
   >>> noise = np.random.default_rng(3)
   >>> y, x = np.mgrid[:150, :150]
   >>> places = ((75, 28), (80, 82), (30, 30), (118, 36), (36, 74), (120, 78), (117, 115))
   >>> for number, seen in enumerate((1, 0.95, 0.7, 0.92, 1)):
   ...     light = 300 + sum(peak * np.exp(-((x - at_x - number) ** 2 + (y - at_y + 2 * number) ** 2) / 8)
   ...                       for (at_x, at_y), peak in zip(places, (4000 * seen, 9000, 5000, 3000, 2000, 2500, 7000)))
   ...     image = Fits.from_data_header(noise.poisson(light).astype("float32"))
   ...     image = image.hedit(["DATE-OBS", "EXPTIME", "GAIN"], [f"2026-07-15T21:{10 * number:02}:00", 120.0, 1.0])
   ...     image = image.save(f"night{number}.fits")

.. command:: lightcurve

Examples
--------

On the first image the star at x 75 and y 28 varies. It is compared with two others, whose light is added. The one at x 30 and
y 30 is the check star. ``--pixels`` says that the stars are given in pixels:

.. code-block:: console

   $ myraf lightcurve "night*.fits" --pixels --star "75 28" --comparison "80 82" "117 115" --check "30 30" --apertures 5 \
       --epadu GAIN --target "20:20:00 +04:38:00" --site 36.82 30.34 2500 --save curve.ecsv --format compact
   wrote 5 row(s) to curve.ecsv
   # rows: 5; columns: 9 of 25; all in curve.ecsv
   # aperture=5, flag="", itime=EXPTIME, epadu=GAIN, zmag=25
   # aperture in pix
   image,bjd,airmass,dmag,dmag_err,dmag_check,dmag_err_check
   night0.fits,2461237.3817,1.30447,1.5098,0.0044,1.2664,0.0039
   night1.fits,2461237.38864,1.2801,1.5599,0.0045,1.2686,0.0039
   night2.fits,2461237.39559,1.25883,1.8937,0.0053,1.2585,0.0039
   night3.fits,2461237.40253,1.24044,1.5948,0.0045,1.2636,0.0039
   night4.fits,2461237.40948,1.22475,1.5046,0.0043,1.263,0.0039

``dmag`` is the magnitude of the star minus that of the comparison stars, and ``dmag_err`` its error. In the middle the star is
0.4 mag fainter. ``dmag_check`` is the same for the check star. It hardly changes, so the comparison stars are constant.
``bjd`` is the middle of the exposure.

The images need not be aligned. The pixels are those of the first one, and each of the others is matched to it by the pattern
of its stars.

The file also has the flux and the magnitude of each star, with their errors. ``--columns`` prints them:

.. code-block:: console

   $ myraf lightcurve "night*.fits" --pixels --star "75 28" --comparison "80 82" --apertures 5 --epadu GAIN \
       --target "20:20:00 +04:38:00" --site 36.82 30.34 2500 --format compact \
       --columns bjd flux_star flux_error_star mag_star mag_err_star mag_comparison1 mag_err_comparison1
   # rows: 5; columns: 7 of 15; --save FILE writes all
   # itime=EXPTIME, epadu=GAIN, zmag=25
   # flux_star, flux_error_star in adu
   bjd,flux_star,flux_error_star,mag_star,mag_err_star,mag_comparison1,mag_err_comparison1
   2461237.3817,95354.5,346.271,17.7496,0.0039,16.8655,0.0025
   2461237.38864,91067.7,339.587,17.7995,0.004,16.8635,0.0025
   2461237.39559,66818.4,303.241,18.1357,0.0049,16.8666,0.0025
   2461237.40253,88286.6,336.12,17.8332,0.0041,16.8648,0.0025
   2461237.40948,96065.7,346.328,17.7415,0.0039,16.8602,0.0025

The stars can also be taken from a table, by the ``id`` that ``daofind`` gave them:

.. code-block:: console

   $ myraf daofind night0.fits --fwhm 5 --threshold 10 --save stars.ecsv --format compact
   wrote 7 row(s) to stars.ecsv
   # rows: 7; columns: 5 of 12; all in stars.ecsv
   # image=night0.fits
   # pixels count from 0
   id,x_centroid,y_centroid,flux
   1,74.99,27.99,77344.1
   2,30,30.01,96920.7
   3,118.01,35.98,58204.1
   4,35.98,74,38934.7
   5,119.97,78.01,49027.8
   6,80,82,174301
   7,117.01,115,136081
   $ myraf lightcurve "night*.fits" --positions stars.ecsv --star 1 --comparison 6 7 --apertures 5 --epadu GAIN \
       --target "20:20:00 +04:38:00" --site 36.82 30.34 2500 --format csv > curve.csv

If the images have a WCS, a star can be given as RA and Dec, as in the examples of the help. Then ``--target`` is not needed.

An image on which one of the stars cannot be measured keeps its row. ``flag`` says which star and why, such as
``comparison1: off image``, or ``all stars: low SNR`` behind a cloud. :meth:`~myraflib.FitsArray.light_curve` explains all columns of the table. In the window:
:menuselection:`Measure --> Light curve`.
