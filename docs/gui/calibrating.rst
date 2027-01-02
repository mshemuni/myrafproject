Calibrating
===========

A whole calibration
-------------------

Import all images of the night: the zeros, darks and flats, and those of the sky. Select their group, open
:ref:`Reduce <tool-reduce>`, choose a folder in *Save to*, and press :guilabel:`Run`. That is all, if the headers say in
``IMAGETYP`` what each image is.

You can also do it step by step, for example to do one of the steps in another way. *Group by…* (:doc:`importing`) splits the
group by ``IMAGETYP``. Then:

#. Select the zeros, open Combine, choose the *Kind* *zero (bias)*, and write ``zero.fits`` in *Save as*. This makes the
   master zero.
#. Select the darks. Correct them with CCDProc and the master zero, then combine them as *dark*.
#. Select the flats. Correct them with the master zero and the master dark, then combine them as *flat*. If you have several
   filters, make a master flat for each.
#. Select the images, and give CCDProc all three masters. Choose a folder in *Save to*, to keep the files as they are.
#. If you like, remove the cosmic rays.

You need not do all of it. Without darks, for example, leave *Dark* empty.

.. figure:: /images/gui-calibrate.png
   :alt: The Combine form, set up for flats, and the CCDProc form with a zero, a dark and a flat
   :align: center

   Combining the flats, and correcting images with the three masters.

.. _tool-reduce:

Reduce
------

:menuselection:`Calibrate --> Reduce` does a night in one step: it makes the masters, and corrects the objects with them. Select
all images, not only the objects. If your camera does not write ``IMAGETYP``, :ref:`Hedit <tool-hedit>` does.

Each object gets masters of its own size, and the flat of its filter. It gets the dark of its exposure, or else the longest one,
scaled. What does not fit is left out, and a message says so at the end; :doc:`/cli/reduce` has all the rules.

- *Zero*, *Dark* and *Flat*: with *auto* this master is made from the images. You can also give one that you have: the list shows
  the files you have imported, and :guilabel:`Browse…` takes any other. For several, such as a flat for each filter, write a
  pattern: ``masters/flat-*.fits``. *none* is without this correction.
- *Reject* says which values are left out when the masters are made, as in Combine. *auto* is *minmax* for zeros and darks, and
  *avsigclip* for flats.
- *Masters to* is the folder for the masters. Without one it is ``masters``, in the folder of *Save to*. Import them from there if
  you want to look at them.

The images themselves never change, so this tool always needs a folder in *Save to*. The corrected objects are a new group in the
list.

On the command line: :doc:`/cli/reduce`.

.. _tool-combine:

Combine
-------

:menuselection:`Calibrate --> Combine` makes one image from many, pixel by pixel.

- *Kind* sets the other options as IRAF's ``combine``, ``zerocombine``, ``darkcombine`` or ``flatcombine`` do. You can
  change them, and a line under them says what is not as in IRAF. Each kind remembers its own options. From the start the line
  names ``zero`` for *plain*, as IRAF does not bring the sky to one level, and ``scale`` for flats: MYRaf scales them by
  their median, IRAF by their mode, which is less exact where the corners are darker.
- *Method* says how the values of a pixel become one: *average*, *median* or *sum*.
- *Reject* leaves out values first, for example those a cosmic ray has hit. *minmax* leaves out the lowest and the highest.
  *avsigclip* and *sigclip* leave out what is too many sigma away.
- *Scale by* first brings the images to one level, for example by their exposure. For flats that is important, as the sky or
  the lamp is not always equally bright.
- *Sky level* adds a constant to each image, so that the sky of all has one level. The sky changes in a night, and without this
  there is a step where some of the aligned images end. You have the same choices as in :ref:`Fix sky <tool-fix-sky>`. *none*
  leaves the sky as it is, and zeros, darks and flats start with it.
- *Lowest value* is for flats: lower pixels are raised to it first, so that no image is divided by 0 where the camera has dead
  pixels. If you brought the flats to a mean of 1, give a small value, such as 0.001. With 1 they are left as they are, and a
  line in the log says so.
- *Save as* is the file to make. If you give only a name, it goes next to the images. MYRaf asks before it replaces a file.

On the command line: :doc:`/cli/combine`.

.. _tool-ccdproc:

CCDProc
-------

:menuselection:`Calibrate --> CCDProc` subtracts the zero and the dark, and divides by the flat. Give one, two or all three.
Each field lists the files you have imported, and :guilabel:`Browse…` takes any other.

- *Scale dark by* multiplies the dark, so that it fits the exposure of the image. With *auto* that is ``DARKTIME``, or
  ``EXPTIME`` if an image has none. *None* takes the dark as it is.
- MYRaf notes in the header which corrections were made, and refuses to make one twice. *Correct again* allows it.
- If the flat has pixels at or below 0, the images are infinite or have the wrong sign there, and the log says for how many
  pixels. Flats combined with *Lowest value* have none.

All images are checked first, so a wrong size is found before any of them is changed.

On the command line: :doc:`/cli/ccdproc`.

.. _tool-cosmic-clean:

Cosmic clean
------------

:menuselection:`Calibrate --> Cosmic clean` finds cosmic rays with the method of L.A.Cosmic, and replaces them by the pixels
around them. The new values count like all others when you measure or combine the image.

*Fill stars from their own profiles* keeps the brightness of stars that were hit: their pixels get the light that the star has
there without the cosmic ray. It finds cosmic rays in bright stars, too. Without it you get what L.A.Cosmic does in other
programs.

Set *Gain* and *Read noise* to those of your camera: they say how much noise is normal. If cosmic rays are left, lower the
*Sigma limit*. If the centres of stars are taken for cosmic rays, raise *Contrast*. Pixels at the *Saturation* level are
left alone. That level is in electrons, so a camera that saturates at 65535 ADU with a gain of 2 needs 131070.

Try it on one image first, with a folder in *Save to*, and compare the two (:menuselection:`View --> Compare`).

On the command line: :doc:`/cli/clean`.

.. _tool-fix-sky:

Fix sky
-------

:menuselection:`Calibrate --> Fix sky` brings the sky of the images to one level: it adds a constant to each. Combine does this by
itself. You need it for a video without flicker, for example, or to compare images by eye.

*Sky level* says which one:

- *mean*, *median* or *mode* is measured in every image, and all get the mean of it. The median is the most exact, as a few
  bright pixels change a mean.
- A number with a point, such as ``200.0``, is the level itself. ``0.0`` takes the sky off.
- An image gives the level that it has. The list shows the files you have imported, and :guilabel:`Browse…` takes any other. A
  whole number is an image, too: its place among those that you selected, from 0.

The form remembers only the three words, as the others belong to one set of images. Remove cosmic rays before: how much noise a
pixel may have depends on the level of the sky.

On the command line: :doc:`/cli/fix-sky`.
