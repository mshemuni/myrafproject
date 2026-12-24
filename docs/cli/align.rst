myraf align
===========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, angle in enumerate((0, 2, -1), start=1):
   ...     image = Fits.sample().crop(300, 300, 400, 400).rotate(angle).save(f"frame{number}.fits")

.. command:: align

Examples
--------

By default the first file is the reference, and the others are brought to it by the pattern of their stars. That finds the
shift, the turn and the scale, and needs no WCS:

.. code-block:: console

   $ myraf align "frame*.fits" --output-dir aligned
   wrote 3 image(s) to aligned

The reference can be another of the files, by its number from 0, or any image. If all of them have a WCS, they can be aligned
by it, which also works without stars:

.. code-block:: console

   $ myraf align "frame*.fits" --reference 1 --output-dir aligned2
   wrote 3 image(s) to aligned2
   $ myraf align "frame*.fits" --reference frame3.fits --method wcs --output-dir aligned3
   wrote 3 image(s) to aligned3

To measure stars, the images need not be aligned: :doc:`phot` can follow the stars. In the window:
:menuselection:`Geometry --> Align`.
