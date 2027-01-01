Measuring
=========

These tools are in the menu :guilabel:`Measure`. They only read your files; Astrometry alone writes to them. What they
measure opens as a :doc:`table <tables>`.

.. _picking:

Marking positions
-----------------

Statistics, Photometry, Light curve and WCS can work on positions, and have the same list for them.

.. figure:: /images/gui-picking.png
   :alt: The Photometry form with a list of positions, and the image with a numbered mark on each
   :align: center

   The list and the marks on the image always show the same.

- :guilabel:`Pick on image` lets you mark them. A double-click on the image adds a mark, a click selects one, and dragging a
  selected mark moves it, with all others that are selected. The wheel still zooms, and dragging elsewhere still moves the
  image. :guilabel:`Finish`, above the image, takes you back to the tool.
- :guilabel:`Snap to star` puts new marks on the centre of the star beside the mouse.
- :guilabel:`Detect` replaces the list by all stars it finds on the image.
- :guilabel:`Load…` takes the positions from a table: pixels, or RA and Dec if the image has a WCS. :guilabel:`Save…` writes
  such a table.
- You can also type *x* and *y* in the last row of the list, or paste one position per line there.
- :guilabel:`Undo` takes back one step after the other.

Positions count from 0. IRAF, DS9 and SExtractor count from 1, so subtract 1 from theirs (:ref:`more <positions>`).

.. _tool-statistics:

Statistics
----------

:menuselection:`Measure --> Statistics` gives the number of pixels, mean, standard deviation, lowest and highest value of
each file, as IRAF's ``imstat``. You can choose something else instead:

- *What the images are* gives their size, filter, exposure and date, where they are on the sky, and how they were corrected.
  Tick *With the sky and the width of the stars* to measure these, too. The width, in the column ``fwhm``, is what
  :ref:`Detection <tool-detection>` asks for as *FWHM*.
- *Pixel values at these positions:* gives the values of the pixels in the list.

On the command line: :doc:`/cli/stat`, :doc:`/cli/info` and :doc:`/cli/value`.

.. _tool-detection:

Detection
---------

:menuselection:`Measure --> Detection` finds what is on the images, and marks it there. Choose in *Find*:

- *stars (daofind)*, as IRAF's ``daofind``. Set *FWHM* to the width of the stars in your image, in pixels. A lower
  *Threshold* finds fainter ones.
- *sources (extract)*, as SExtractor. This finds anything that is brighter than the sky, galaxies too.
  *Separate overlapping sources* splits what touches.
- *sky background* measures the level of the sky and its noise. If you choose a folder in *Save to*, you get an image of it
  for each file, which you can subtract with :ref:`Arithmetic <tool-arithmetic>`.

:guilabel:`Use in Photometry` in the table takes the stars to the next tool.

On the command line: :doc:`/cli/daofind`, :doc:`/cli/extract` and :doc:`/cli/background`.

.. _tool-photometry:

Photometry
----------

:menuselection:`Measure --> Photometry` measures the brightness of stars, as IRAF's ``phot``. It has three pages:

- *Stars* has the list of the stars to measure.
- *Measurement* says how. The ones to look at first:

  - *Apertures* are the radii in pixels, one or several, such as ``3 5 8``. About the FWHM of the stars is a good start.
    Each aperture has a row of its own in the table. With *One row for each star* they are beside each other, as ``mag_3``
    and ``mag_5``.
  - *Sky ring* is where the sky is measured: its inner radius, which should be well outside the star, and its width.
  - *Exposure time* is the header keyword that has it, such as ``EXPTIME``. Only with it are the magnitudes and the times in
    the table right. An empty field stands for 1 second, and a message says so when ``EXPTIME`` has another one.
  - *Gain* is in electrons per count, or the keyword that has it. The errors depend on it.

- *Header columns* adds keywords of the header to the table, such as the filter.

With *Track the stars through the images* the images need not be aligned. The image you marked the stars on is the
*Reference*. MYRaf matches each of the others to it by the pattern of its stars, or by the WCS if that fails. Without any
positions, all clean stars of the reference are measured. An image that cannot be matched keeps its rows, with a *flag* that
says so.

On the command line: :doc:`/cli/phot`. :meth:`~myraflib.Fits.photometry` explains the columns of the table.

.. _tool-light-curve:

Light curve
-----------

:menuselection:`Measure --> Light curve` compares one star with others that do not vary, on every image of a night. Clouds and
the airmass make all the stars of an image fainter alike, so the difference shows what the star itself does. The images need
not be aligned:

#. Open one good image, and select all images of the night in the list.
#. On *Stars*, mark your star first, and then some others to compare it with. *Snap to star* helps.
#. On *Measurement*, set the aperture and the gain, as in :ref:`Photometry <tool-photometry>`. Both tools have the same
   settings there. An empty *Exposure time* stands for ``EXPTIME`` here.
#. On *Times*, choose your observatory, if the headers do not have it. Where the star is on the sky follows from the WCS, or
   from the header. If neither has it, write it in *Target*.
#. Press :guilabel:`Run`. The table opens, and the plot of the magnitude over the time, with bright at the top.

.. figure:: /images/gui-light-curve.png
   :alt: The form with five marked stars, and the plot of the difference in magnitude over the time
   :align: center

   A star that varies, in 40 simulated images.

The first star of the list is compared with all others together. To choose others, write their numbers in *Star* and
*Comparison stars*. A *Check star* is one more that does not vary. It is compared with the same stars, and if its difference
changes, one of them varies.

The table has a row for each image, with the time as BJD, the airmass, and the difference in magnitude, ``dmag``. The flux and
the magnitude of each star follow. Everything measured has its error. If a star is missing on an image, ``dmag`` is empty there
and *flag* says why.

On the command line: :doc:`/cli/lightcurve`. :meth:`~myraflib.FitsArray.light_curve` explains the columns of the table.

.. _tool-wcs:

WCS
---

:menuselection:`Measure --> WCS` works out positions on the sky, for images that have a WCS. Choose in *Find*:

- *RA and Dec of pixels*, for the positions in the list.
- *pixels of RA and Dec*, for those you write, one per line. They are marked on the images.
- *objects in the images (Simbad)* asks the Simbad database what is there, and marks it. This needs the network. If it does
  not answer, choose another *Server*.

On the command line: :doc:`/cli/p2s`, :doc:`/cli/s2p` and :doc:`/cli/map2sky`.

.. _tool-astrometry:

Astrometry
----------

:menuselection:`Measure --> Astrometry` finds the WCS of images that have none, and writes it to their headers. The work is
done by `nova.astrometry.net <https://nova.astrometry.net>`_, which needs an *API key*. It is free; the form has a link to
get one. *Remember the key* keeps it in MYRaf's settings file, as plain text.

.. note::

   Only the positions of the brightest stars are sent, or the image if it has fewer than 10 stars, or if you tick
   *Send the image, not its stars*. Others may see what is sent.

On the command line: :doc:`/cli/solve`.
