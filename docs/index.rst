MYRaf
=====

MYRaf reduces astronomical images and measures the stars on them. It does what IRAF's tasks do, with today's Python
packages (astropy, photutils, ccdproc), in three ways that share the same code:

- ``myraflib``, a Python library;
- ``myraf``, a command for the terminal;
- ``myraf gui``, a window.

It calibrates, combines, moves and aligns images, removes cosmic rays, finds stars and measures their brightness through a
night, works out sky positions, times and airmass, and edits headers, for one image or for thousands.

:doc:`start` installs it and takes you through a first image. :doc:`overview` explains what to expect from it, above all
when it changes your files. :doc:`notebooks/index` do whole tasks in Python, from raw images to a light curve.
:doc:`gui/index` is a guide to the window, :doc:`cli/index` describes every command, and :doc:`api/index` every method.
:doc:`llms` is a short guide for LLMs that work with MYRaf for you.

If you used MYRaf 3, which is discontinued, :doc:`migration` shows what to change in your scripts, and :doc:`changelog` what
is new.

MYRaf is free software (GPLv3). Its source is on `GitHub <https://github.com/myrafproject/myrafproject>`_, where you can
also `report a problem <https://github.com/myrafproject/myrafproject/issues>`_.

.. toctree::
   :hidden:

   start
   overview
   notebooks/index
   gui/index
   cli/index
   api/index
   llms
   migration
   changelog
