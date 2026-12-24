myraf arith
===========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: arith

Examples
--------

The words ``add``, ``sub``, ``mul``, ``div`` and ``pow`` are the same as the signs. A shell takes ``*`` for a pattern, so either use the
word or put the sign in quotes.

.. code-block:: console

   $ myraf arith "night*.fits" div 1.6 --output-dir divided
   wrote 4 image(s) to divided
   $ myraf arith "night*.fits" sub night1.fits --output-dir differences
   wrote 4 image(s) to differences

If the last argument is a pattern for as many files as there are images, they are taken in pairs, in order:

.. code-block:: console

   $ myraf arith "night*.fits" sub "divided/*.fits" --output-dir rest
   wrote 4 image(s) to rest

``--reverse`` puts the number or the other image first. The results have decimals (float32). In the window:
:menuselection:`Tools --> Arithmetic`.
