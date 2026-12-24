myraf map2sky
=============

.. command:: map2sky

Examples
--------

.. code-block:: bash

   myraf map2sky horsehead.fits --format csv > objects.csv
   myraf show horsehead.fits --positions objects.csv
   myraf map2sky horsehead.fits --server simbad.harvard.edu

The table has the name, the pixel and the sky position of each object. The image needs a WCS; :doc:`solve` finds it. If the
server does not answer, choose another with ``--server``, or for good with
``myraf config set edit.wcs.simbad_server simbad.harvard.edu``. In the window: :menuselection:`Measure --> WCS`, with *objects in
the images (Simbad)*.
