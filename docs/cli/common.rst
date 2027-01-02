What all commands share
=======================

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")
   >>> from astropy.io import fits
   >>> chips = [fits.ImageHDU(image.crop(75 * n, 0, 70, 150, save_to=f"chip{n}").data(), name=f"im{n + 1}") for n in (0, 1)]
   >>> fits.HDUList([fits.PrimaryHDU(), *chips]).writeto("mosaic.fits")

Choosing files
--------------

Give one file, several, or a pattern: ``*`` is any text, ``?`` one character, ``[12]`` one of these, and ``**`` any number of
folders. Put a pattern in quotes, so that MYRaf reads it and not the shell. That works the same in every shell.

.. code-block:: console

   $ myraf stat night1.fits "night[23].fits" --format csv > some.csv

The files of a pattern are taken in the order of their names.

Changing files, or writing copies
---------------------------------

.. important::

   A command that changes images changes **the files themselves**, without asking. To keep them, give ``--output-dir`` (``-o``),
   a folder for the changed copies. A file that is write-protected is never changed.

.. code-block:: console

   $ myraf bin "night*.fits" --factor 2 --output-dir binned
   wrote 4 image(s) to binned
   $ myraf bin night4.fits --factor 2
   changed 1 image(s) in place

A copy has the name of its file. The folder is made if needed. If one of the files is there already, the command stops and
writes nothing, unless you add ``--overwrite``. Then the old files are replaced when all the copies are ready; if the command
fails, they stay as they were.
An image that you name twice, for example with two patterns, is taken once.

:doc:`reduce`, :doc:`combine`, :doc:`ccdproc`, :doc:`clean` and :doc:`fix-sky` also say what they did, in the numbers that one
would look at first. Up to three images have a line each. More have one line for all, with the lowest and the highest of each
number. ``--quiet`` hides these lines, too.

Files with several images
-------------------------

Some cameras write one file for several CCDs, with an image in each extension. A command takes all of them. In tables and
messages each has the number of its extension, as in IRAF; the primary HDU is 0. Use that name to take only one. The name of
the extension works, too: ``mosaic.fits[im2]``, or ``mosaic.fits[sci,2]`` with its ``EXTVER``. Put it in quotes, because
brackets mean something else to the shell.

.. code-block:: console

   $ myraf stat mosaic.fits --format csv > chips.csv
   $ myraf arith "mosaic.fits[2]" add 100
   changed 1 image(s) in place
   $ myraf arith mosaic.fits sub "mosaic.fits[1]" --output-dir difference
   wrote 2 image(s) to difference

If the file itself changes, only that image does: the other extensions, tables too, stay as they are. Copies are written as
the file was given, ``difference/mosaic.fits`` with both images. A copy has only the images you chose, and no tables.

Tables
------

Commands that measure print a table. ``--format`` (``-f``) chooses how:

- ``table``, for reading;
- ``csv``, for a spreadsheet or for another command;
- ``json``, for a program (see :ref:`json`);
- ``compact``, for a quick look, and for an LLM, which pays for every character.

Only the table goes to the output; notes, errors and the progress bar do not. So ``>`` writes a clean file:

.. code-block:: console

   $ myraf daofind night1.fits --fwhm 5 --threshold 10 --format csv > stars.csv

``--save`` writes the whole table to a file as well, in any format: ``.ecsv``, which keeps the units, ``.csv``, ``.fits`` or
``.vot``. A file that is there is replaced only with ``--overwrite``.

.. code-block:: console

   $ myraf stat "night*.fits" --format compact --save night.ecsv
   wrote 4 row(s) to night.ecsv
   # rows: 4
   image,npix,mean,stddev,min,max
   night1.fits,30000,7838.99,949.014,5582,22907
   night2.fits,30000,8457.38,1436.95,3759,22907
   night3.fits,30000,9173.5,1505.92,3759,22466
   night4.fits,7500,10481.5,1867.49,5261.25,21906.8

A compact table says once, in the lines with ``#``, what is the same in every row, also in those that it leaves out. It has
the columns that one needs first, the digits that mean something, and 20 rows at most: the brightest stars if they are all on
one image, else the first rows. So take a table from ``--save`` for more work, and the compact one to read:

.. code-block:: console

   $ myraf daofind night1.fits --fwhm 5 --threshold 10 --format compact --save stars.ecsv
   wrote 11 row(s) to stars.ecsv
   # rows: 11; columns: 5 of 12; all in stars.ecsv
   # image=night1.fits
   # pixels count from 0
   id,x_centroid,y_centroid,flux
   1,88.16,10.91,124182
   2,105.19,14.64,130424
   3,136.95,34.78,105495
   4,145.35,54.53,77393.6
   5,86.01,57.47,360893
   6,198.05,69.99,70208
   7,163.95,72.09,264749
   8,30.71,83.07,135359
   9,197.5,105.02,65704.5
   10,7.94,116,258654
   11,186.53,123.93,77653.3

Three options choose what is printed, in every format. ``--columns`` takes the names of the columns, in the order you want;
:kbd:`Tab` completes them. ``--sort`` sorts by a column, and with a ``-`` before its name the largest comes first. ``--limit``
prints so many rows at most, after sorting. The three brightest stars:

.. code-block:: console

   $ myraf daofind night1.fits --fwhm 5 --threshold 10 --columns id peak flux --sort -flux --limit 3
   # rows: 3 of 11, largest flux first; --save FILE writes all
    id        peak               flux
   --- ------------------ ------------------
     5 13294.243200088991  360893.2233800189
     7  14080.69406089434 264749.11667541595
    10 14740.665272227483 258654.44691345535

When rows are left out, the first line says how many there are, and JSON has their number in ``total_rows``. A missing value
comes last. The file of ``--save`` is the whole table, whatever is printed.

To have a format without writing it each time, set ``MYRAF_FORMAT`` in the shell, or the setting ``format`` for all your
terminals. ``--format`` goes before both, and ``MYRAF_FORMAT`` before the setting:

.. code-block:: bash

   export MYRAF_FORMAT=compact
   myraf config set format compact

.. _json:

For a program
-------------

With ``--format json`` a command prints one JSON object, with all that a person would see:

.. code-block:: console

   $ myraf phot night1.fits --xy 47 57 --itime 30 --columns id mag --format json > star.json

.. list-table::
   :widths: 20 80

   * - ``rows``
     - The rows of the table. A missing value is ``null``.
   * - ``units``
     - The units of the columns that have one: ``{"mag": "mag"}``.
   * - ``meta``
     - The options of the measurement, such as ``apertures`` and ``zmag``. With ``phot --track``, ``tracking`` says how each
       image was placed: ``match``, ``wcs``, ``none`` or ``skipped``.
   * - ``pixel_origin``
     - Where the pixel positions count from, 0 or 1, if there are any.
   * - ``total_rows``
     - How many rows there are, if ``--limit`` left some out.
   * - ``files``, ``in_place``
     - For a command that writes images: which files it wrote, and whether these are the files you gave, changed
       (``true``), or new ones (``false``).
   * - ``summary``
     - What :doc:`reduce`, :doc:`combine`, :doc:`ccdproc`, :doc:`clean` and :doc:`fix-sky` did: a list with their lines, but
       not with ``--quiet``.
   * - ``warnings``
     - The warnings, and what was left out of the input. With ``--quiet``, too.

Commands that change or make images take ``--format`` as well. With ``json`` they print ``files``, ``in_place`` and
``warnings``; with the other formats only their note, as always:

.. code-block:: console

   $ myraf bin night1.fits --factor 2 --output-dir small --format json > files.json
   wrote 1 image(s) to small

``group`` has ``groups`` instead of rows, and ``config show`` prints the settings by their names.

When a command fails, the JSON has the error instead of a result:

.. code-block:: json

   {
     "error": {
       "kind": "OverwriteError",
       "message": "/data/small/night1.fits exists",
       "advice": "use --overwrite to replace it"
     },
     "warnings": []
   }

``kind`` is the name of the error in :doc:`/api/errors`, or of one of Python's own, such as ``FileNotFoundError``.
``UsageError`` is a command that was not written correctly. ``advice`` is ``null`` when there is none. The line of the error
and the exit code are as without JSON. A command that has no ``--format`` prints its errors only as a line.

Positions
---------

Commands that need positions take them in one of three ways:

- ``--xy 107 519``, a pixel;
- ``--sky "05:41:00 -02:27:00"``, RA in hours and Dec in degrees, or both in degrees;
- ``--positions stars.csv``, a table with the columns ``x`` and ``y``, ``x_centroid`` and ``y_centroid``, ``sky``, or ``ra`` and
  ``dec``.

``--xy`` and ``--sky`` can be repeated. :doc:`lightcurve` has to know which star is which, and has options of its own.

Pixels count from 0, so the centre of the first one is 0, 0. IRAF, DS9 and SExtractor count from 1. With ``--one-based`` a command
reads and prints positions their way. The first line of a table says which it is, but that line is not read again: if you made
a table with ``--one-based``, use it with ``--one-based``.

Many files
----------

Several processes share the work, half as many as the computer has CPUs. ``--workers 4`` changes that for one command, and
``myraf config set workers 4`` for all. ``--quiet`` (``-q``) hides the progress bar and the notes. :kbd:`Ctrl+C` stops a command;
the files that are finished are kept.

A warning that is the same for several files is said once, at the end, with their number:

.. code-block:: text

   WARNING: myraflib._timing: the target is below the horizon: it has no airmass (12 of 12 images, the first is obj-00.fits)

To see it for each file, and which process it comes from, use ``myraf --log-level DEBUG`` before the name of the command.

Settings
--------

The library, the commands and the window share their settings, such as the key for astrometry.net. :doc:`config` shows and
changes them.

Errors and exit codes
---------------------

An error is one line that says what is wrong. With ``--format json`` it is JSON, too (see :ref:`json`). A script can look at
the exit code:

.. list-table::
   :widths: 10 90

   * - 0
     - Done.
   * - 1
     - The command failed, for example because a file cannot be read.
   * - 2
     - The command was not written correctly.
   * - 130
     - Stopped with :kbd:`Ctrl+C`.

Two options stand before the command. ``--log-level INFO`` shows more of what MYRaf does, and ``--debug`` shows where in the
program an error happened, which helps in a problem report:

.. code-block:: bash

   myraf --log-level INFO stat night1.fits
   myraf --debug stat night1.fits
