Example notebooks
=================

These `Jupyter <https://jupyter.org>`_ notebooks do whole tasks in Python, and show what comes out:

- :doc:`one-image`: open an image, read and edit its header, calculate with it, cut out a part, save it
  (:download:`download <one-image.ipynb>`)
- :doc:`stars`: find the stars on an image, measure them, and work out their sky positions and the time
  (:download:`download <stars.ipynb>`)
- :doc:`calibration`: sort a night of raw images, combine zeros, darks and flats, correct the images, remove cosmic rays
  (:download:`download <calibration.ipynb>`)
- :doc:`light-curve`: follow a star through a night, draw its light curve, align and combine the images
  (:download:`download <light-curve.ipynb>`)

They use MYRaf's sample image, or images that they simulate, so you can run them as they are. To do so, download one,
install JupyterLab beside MYRaf, and open the notebook in the page that comes up:

.. code-block:: bash

   pip install myraf jupyterlab ipywidgets
   jupyter lab

In a notebook, :meth:`Fits.show <myraflib.Fits.show>` draws the image below the cell. The methods that need a window do not
work there: ``coordinate_picker``, and :meth:`FitsArray.show <myraflib.FitsArray.show>` without ``output``.

.. toctree::
   :hidden:

   one-image
   stars
   calibration
   light-curve
