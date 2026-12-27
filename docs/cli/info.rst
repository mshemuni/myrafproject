myraf info
==========

..
   The files of the examples:

   >>> from myraflib import Fits
   >>> for number, band in enumerate("VRVR", start=1):
   ...     image = Fits.sample().crop(60 * number, 100, 200, 150).hedit("FILTER", band)
   ...     image = image.save(f"night{number}.fits")

.. command:: info

Examples
--------

What one image is, in few characters:

.. code-block:: console

   $ myraf info night1.fits --stars --format compact
   # rows: 1
   # ra, dec in deg; scale in arcsec
   image,size,type,unit,kind,object,filter,exposure,gain,date,keywords,ra,dec,scale,field,corrected,combined,planes,in_file,sky,noise,fwhm,stars,saturated
   night1.fits,200x150,int16,adu,,data,V,65,,1990-12-22T13:49:00,OBJECT FILTER EXPOSURE DATE-OBS,85.35502,-2.53435,1.00835,3.364x2.518 arcmin,,,,1,7753.78,511.352,3.70154,8,0

The filter of each image and the width of its stars. ``--stars`` is not needed when you name one of its columns:

.. code-block:: console

   $ myraf info "night*.fits" --columns image size filter fwhm stars
         image        size  filter        fwhm        stars
   ----------------- ------- ------ ------------------ -----
   /data/night1.fits 200x150      V 3.7015413274553604     8
   /data/night2.fits 200x150      R  3.771869306612367     9
   /data/night3.fits 200x150      V  3.852544090229002     7
   /data/night4.fits 200x150      R  3.877229314357259     4

The columns
-----------

- ``size`` is columns x rows, ``type`` that of the pixels.
- ``kind``, ``object``, ``filter``, ``exposure``, ``gain`` and ``date`` are as the header has them. ``keywords`` names the
  keywords they come from, in the same order.
- ``ra`` and ``dec`` are the sky at the centre of the image, ``scale`` is the size of a pixel, and ``field`` that of the image.
  They need a WCS; :doc:`solve` makes one.
- ``corrected`` says which of zero, dark and flat were done, and ``combined`` from how many images this one was made.
- ``planes`` says whether there is a mask or an uncertainty, and ``in_file`` how many images the file has.

What the header does not say is left empty. All this is read without the pixels, so it is quick for a whole night.
``--stars`` reads them, which takes a second or two for an image:

- ``sky`` and ``noise`` are the level of the sky and its scatter.
- ``fwhm`` is the width of the stars in pixels, which :doc:`daofind` needs. It is the median of the 50 brightest stars that
  stand alone, and each is measured as IRAF's ``psfmeasure`` does.
- ``stars`` is the number of such stars, and ``saturated`` that of the saturated pixels.

In the window: :menuselection:`Measure --> Statistics`, *What the images are*.
