myraf reduce
============

..
   The files of the examples:

   >>> import numpy as np
   >>> from myraflib import Fits
   >>> from astropy.io.fits import Header
   >>> noise = np.random.default_rng(1)
   >>> def expose(name, kind, count, level, exposure, band=None):
   ...     for number in range(1, count + 1):
   ...         header = Header({"IMAGETYP": kind, "EXPTIME": exposure, "BUNIT": "adu"})
   ...         if band is not None:
   ...             header["FILTER"] = band
   ...         image = Fits.from_data_header(noise.normal(level, 5, (100, 120)), header).save(f"raw/{name}{number}.fits")
   >>> expose("zero", "Bias Frame", 5, 100, 0)
   >>> expose("dark", "Dark Frame", 5, 130, 120)
   >>> expose("flat-r", "Flat Field", 4, 21000, 3, "R")
   >>> expose("flat-v", "Flat Field", 4, 20000, 5, "V")
   >>> expose("m51-b", "Light Frame", 1, 900, 120, "B")
   >>> expose("m51-r", "Light Frame", 4, 1500, 60, "R")
   >>> expose("m51-v", "Light Frame", 4, 1200, 120, "V")
   >>> expose("m52-v", "Light Frame", 2, 1100, 600, "V")

.. command:: reduce

Examples
--------

Give it all images of a night. It makes the master zero, darks and flats, and corrects the images of the sky with those that fit:

.. code-block:: console

   $ myraf reduce "raw/*.fits" --output-dir reduced
   29 images: 5 zero, 5 dark, 8 flat, 11 object
   masters in reduced/masters: zero.fits (5 images), dark-120s.fits (5), flat-R.fits (4), flat-V.fits (4)
   R, 4 images: zero, 0.5 x dark, flat: median 1500 -> 1386 adu, corners/middle 0.999 to 1.000 -> 0.999 to 1.000
   V, 4 images: zero, 1 x dark, flat: median 1200 -> 1071 to 1072 adu, corners/middle 1.000 -> 1.000
   V, 2 images: zero, flat: median 1100 -> 1001 adu, corners/middle 1.000 -> 1.000
   wrote 10 image(s) to reduced

The raw images stay as they are. The corrected ones are in ``reduced``, and the masters in ``reduced/masters``; ``--masters``
says another folder. The lines tell what was done: how many images of each kind there are, from how many of them each master is,
and what the images of each filter got. :doc:`ccdproc` explains the numbers there. The pixels are the same as with the single
steps, which that page shows, too.

What the command did not do as you may expect is a warning. Here it says why one of the 11 images is missing, and why two of
them have no dark:

.. code-block:: text

   WARNING: myraflib.fitsarray: left out: m51-b1.fits: there is no flat for the filter B
   WARNING: myraflib.fitsarray: corrected without a dark: m52-v1.fits, m52-v2.fits: the longest one would be multiplied by 5, and its noise, too

What each image is
------------------

``IMAGETYP`` in the header says it, or else ``OBSTYPE``, in any of the usual words:

.. list-table::
   :header-rows: 1

   * - Kind
     - For example
   * - zero
     - ``zero``, ``Bias Frame``, ``BIAS``
   * - dark
     - ``dark``, ``Dark Frame``, and ``DARKFLAT`` for the exposure of the flats
   * - flat
     - ``flat``, ``Flat Field``, ``SKYFLAT``, ``dome flat``
   * - object
     - ``object``, ``Light Frame``, ``science``, ``EXPOSE``, ``standard``

:doc:`info` shows what your images have. If your camera does not write it, :doc:`hedit` does:

.. code-block:: console

   $ myraf hedit "raw/m51-*.fits" --key IMAGETYP --value object --output-dir named
   wrote 9 image(s) to named

Which masters an image gets
---------------------------

Only those from images of its own size. If the header says how many pixels were read out as one (``XBINNING``), that must be the
same as well, and in files with several images each chip has its own masters.

- **Flat:** that of its filter (``FILTER``).
- **Dark:** that of its exposure. If there is none, the longest dark is scaled to it. But it is not multiplied by more than 2,
  because its noise is multiplied, too, and that is often worse than no dark. A warning says which images go without one.
  Without any darks all images do, and the first line says ``no dark``: a cold camera needs none.
- **Zero:** the one there is.

What does not fit is left out, and a warning says what and why: an image of another size, one without a flat for its filter, one
that was corrected before, or a broken file. If no image is left, nothing is written.

With masters that you have, or without some
-------------------------------------------

``--zero``, ``--dark`` and ``--flat`` take masters from another night. Give one file, several or a pattern; each image gets
the one that fits. ``none`` is without this correction, for example for images in a filter without flats:

.. code-block:: console

   $ myraf reduce "raw/m51-b*.fits" --zero reduced/masters/zero.fits --dark "reduced/masters/dark*.fits" --flat none -o blue
   1 image: 1 object
   B, 1 image: zero, 1 x dark: median 899.9 -> 771.4 adu
   wrote 1 image(s) to blue

``--reject`` changes which values are left out when the masters are made; :doc:`combine` explains it.

What comes after it
-------------------

Cosmic rays (:doc:`clean`), moved stars (:doc:`align`) and a deep image (:doc:`combine`) have commands of their own, as their
options depend on your images. In the window: :menuselection:`Calibrate --> Reduce`.
