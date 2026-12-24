myraf header
============

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: header

Examples
--------

The table has a row for each keyword of each file. ``--cards`` prints the headers as they are in the files instead, with
``COMMENT`` and ``HISTORY``, which the table leaves out:

.. code-block:: console

   $ myraf header "night*.fits" --format csv > headers.csv
   $ myraf header night1.fits --cards
   # /data/night1.fits
   DATE    = '2014-01-09        '  /FITS: Creation Date
   ORIGIN  = 'STScI/MAST'         /GSSS: STScI Digitized Sky Survey
   SURVEY  = 'SERC-ER '           /GSSS: Sky Survey
   ...
   BUNIT   = 'adu     '
   HISTORY MYRaf: crop(x=60, y=100, width=200, height=150) # ...
   ...

For a few keywords of many files, :doc:`hselect` is easier to read. In the window: :menuselection:`Header --> Header`.
