myraf fix-sky
=============

..
   The files of the examples:

   >>> import numpy as np
   >>> from myraflib import Fits
   >>> from astropy.io.fits import Header
   >>> noise = np.random.default_rng(2)
   >>> for number, sky in enumerate((180, 195, 240, 210), start=1):
   ...     image = Fits.from_data_header(noise.normal(sky, 5, (100, 120)), Header({"BUNIT": "adu"}))
   ...     image = image.save(f"m51-{number}.fits")

.. command:: fix-sky

Examples
--------

The sky gets brighter and darker in a night. This adds a constant to each image, so that the sky of all has one level:

.. code-block:: console

   $ myraf fix-sky "m51-*.fits" --output-dir same-sky
   4 images: sky brought to one mean: median 180.1 to 240 -> 206.2 to 206.3 adu
   wrote 4 image(s) to same-sky

You need it for a video without flicker, for example, or to compare images by eye. :doc:`combine` does the same by itself to the
images that it combines, and :doc:`phot` measures the sky around each star. The history of an image has the constant that was
added (:doc:`history`).

``--zero`` says which level the images get:

.. list-table::
   :header-rows: 1

   * - ``--zero``
     - Level
   * - ``mean``
     - The mean of each image is measured, and all get the mean of these. This is the default.
   * - ``median``, ``mode``
     - The same with their medians, or with their modes, the most frequent values.
   * - ``200.0``
     - This one. ``0.0`` takes the sky off. Without a point it would be the place of an image.
   * - ``0``
     - That of the first image. ``1`` is the second one, and ``-1`` the last.
   * - ``first.fits``
     - That of this image. It need not be one of the others.
   * - ``none``
     - The sky stays as it is.

With a number, a place or a file it is the median that is measured. The median is also the most exact of the three words, as a
few bright pixels change a mean. Pixels that are masked or not a number do not count.

.. code-block:: console

   $ myraf fix-sky "m51-*.fits" --zero 0.0 --output-dir without-sky
   4 images: sky brought to 0: median 180.1 to 240 -> -0.06863 to 0.1342 adu
   wrote 4 image(s) to without-sky
   $ myraf fix-sky "m51-*.fits" --zero 0 --output-dir as-first
   4 images: sky brought to the median of m51-1.fits: median 180.1 to 240 -> 179.9 to 180.1 adu
   wrote 4 image(s) to as-first

The words and the numbers are never files. If a file is called just ``mean`` or ``7``, write ``./mean`` or ``./7``.

Remove cosmic rays before (:doc:`clean`): how much noise a pixel may have depends on the level of the sky. In the window:
:menuselection:`Calibrate --> Fix sky`.
