myraf clean
===========

..
   The files of the examples:

   >>> import numpy as np
   >>> from myraflib import Fits
   >>> noise = np.random.default_rng(3)
   >>> y, x = np.mgrid[:150, :200]
   >>> light = 300 + sum(9000 * np.exp(-((x - at_x) ** 2 + (y - at_y) ** 2) / 8)
   ...                   for at_x, at_y in ((40, 30), (150, 45), (90, 100)))
   >>> for number in range(1, 5):
   ...     electrons = noise.poisson(light) + noise.normal(0, 6, light.shape)
   ...     for at_x, at_y in ((93, 102), *noise.integers(5, 145, (8, 2))):
   ...         electrons[at_y, at_x:at_x + 3] += 4000  # a cosmic ray
   ...     image = Fits.from_data_header((electrons / 1.5).astype("float32"))
   ...     image = image.save(f"night{number}.fits")

.. command:: clean

Examples
--------

``--gain`` and ``--readnoise`` are those of your camera. They tell how much noise a pixel has, and so which ones stand out too
much.

.. code-block:: console

   $ myraf clean night1.fits --gain 1.5 --readnoise 6 --output-dir cleaned
   night1.fits: 9 cosmic rays, 31 pixels (0.1 %), 1 star hit, filled from its profile: (90, 100)
   wrote 1 image(s) to cleaned

The first line says what was found. Pixels that touch each other count as one cosmic ray. A star that was hit, here the one with
its peak at x 90 and y 100, keeps its brightness: its pixels get the light that its own profile has there. Where the line does
not say so, no profile fits the star, for example because it is saturated. It is filled from the pixels around, and may be
measured a little too bright or too faint. More than three images have one line for all:

.. code-block:: console

   $ myraf clean "night*.fits" --gain 1.5 --readnoise 6 --output-dir cleaned --overwrite
   4 images: 9 to 11 cosmic rays, 0.097 to 0.11 % of the pixels, 1 star hit, filled from its profile
   wrote 4 image(s) to cleaned

If many stars were hit, or several percent of the pixels, the options do not fit the camera.

The result is in electrons, unless you give ``--no-gain-apply``. Only the pixels that a cosmic ray has hit get new
values. If cosmic rays remain, lower ``--sigclip``. If the centres of stars are taken for cosmic rays, raise ``--objlim``.
``--no-stars`` is L.A.Cosmic alone, as in other programs: all pixels are filled from those around them, also in a star. In the
window: :menuselection:`Calibrate --> Cosmic clean`.
