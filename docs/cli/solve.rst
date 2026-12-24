myraf solve
===========

.. command:: solve

Examples
--------

It asks `nova.astrometry.net <https://nova.astrometry.net>`_, which needs a key. Get a free one there and store it once:

.. code-block:: bash

   myraf config set api_key "your key"
   myraf solve "m51*.fits" --output-dir solved

Then the images have a WCS, so :doc:`p2s`, :doc:`s2p` and :doc:`map2sky` work on them.

.. note::

   Only the positions of the brightest stars are sent, or the image if it has fewer than 10 stars, or if you ask for it with
   ``--force-image-upload``. Others may see what is sent.

In the window: :menuselection:`Measure --> Astrometry`.
