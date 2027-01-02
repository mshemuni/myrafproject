The command line
================

.. code-block:: text

   myraf COMMAND FILES --options

Each command does one thing to one file or to many. ``myraf --help`` lists the commands, and ``myraf bin --help`` says the same
about one as its page here. :doc:`common` explains what they share, above all when a command changes your files, and
:doc:`completion` how the :kbd:`Tab` key can finish what you type.

The first examples of a page are those of ``--help``. Put your own files in the place of ``night/*.fits`` (raw images),
``reduced/*.fits`` (corrected ones), ``image.fits`` and ``stars.ecsv`` (a table that :doc:`daofind` saved).

The others use images like the sample that comes with MYRaf. This makes it:

.. code-block:: bash

   python -c "from myraflib import Fits; Fits.sample().save('horsehead.fits')"

.. toctree::
   :hidden:

   common
   header
   hselect
   hedit
   group
   history
   hcalc
   info
   show
   value
   stat
   arith
   bin
   crop
   rotate
   shift
   align
   fix-sky
   combine
   reduce
   ccdproc
   clean
   background
   extract
   daofind
   phot
   lightcurve
   p2s
   s2p
   map2sky
   solve
   from-image
   from-video
   from-cube
   from-adv
   convert
   config
   observatory
   analyze
   completion
   guide
   gui

Headers
-------

.. commands:: header hselect hedit group history hcalc

Looking at images
-----------------

.. commands:: info show value stat

Changing images
---------------

.. commands:: arith bin crop rotate shift align

Calibrating
-----------

.. commands:: reduce combine ccdproc clean fix-sky

Measuring
---------

.. commands:: background extract daofind phot lightcurve

Sky positions
-------------

.. commands:: p2s s2p map2sky solve

Making FITS files
-----------------

.. commands:: from-image from-video from-cube from-adv

Making other files
------------------

.. commands:: convert

MYRaf itself
------------

.. commands:: config observatory analyze completion guide gui
