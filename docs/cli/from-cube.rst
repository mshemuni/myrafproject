myraf from-cube
===============

..
   The files of the examples:

   >>> import numpy as np
   >>> from astropy.io import fits
   >>> fits.PrimaryHDU(np.zeros((3, 40, 60), dtype=np.int16)).writeto("kinetics.fits")

.. command:: from-cube

Examples
--------

.. code-block:: console

   $ myraf from-cube kinetics.fits --output-dir planes
   wrote 3 plane(s) to planes

It makes ``planes/kinetics_00000.fits`` and so on, one for each plane, with the header of the cube. In the window:
:menuselection:`Tools --> Import pictures, video or cube`.
