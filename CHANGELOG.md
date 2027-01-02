# Changelog

## 4.0.0 "Arf" (not released yet)

The release is named after the Turkish mathematician Cahit Arf.

MYRaf 4 is written anew. Scripts for MYRaf 3 need changes:
[From MYRaf 3 to 4](https://myraf.readthedocs.io/en/latest/migration.html) has the old and the new names side by side.

**MYRaf 3 is discontinued.** There will be no further releases of it, so the faults below stay in it. MYRaf 4 needs
Python 3.14 or newer. The last MYRaf 3, for Python 3.11, can still be installed with `pip install "myraf<4"`.

### New

- The command `myraf` does everything the library does, and replaces `im`. Combining, calibrating, finding stars,
  photometry, plate solving, times and more are new on the command line. The Tab key completes commands, options,
  file names and header keywords.
- A new window, `myraf gui`: a list of files in groups, images as frames or side by side, positions picked on the image,
  and tables that can be sorted, filtered, plotted and exported. It keeps working while a job runs, and a job can be
  cancelled.
- A whole night in one step: `reduce`, `myraf reduce "night/*.fits" -o reduced` and *Reduce* in the window read from the headers
  what each image is, make the master zero, darks and flats, and correct the images of the sky with those that fit their size,
  filter and exposure. What does not fit is left out and named, and the raw images never change.
- Photometry as IRAF's `phot`, with the sky from a ring around each star. It can follow the stars through a night, so
  the images need not be aligned.
- Light curves in one step: `light_curve`, `myraf lightcurve` and *Light curve* in the window compare a star with one or more
  others on every image of a night. The table has the time (BJD), the airmass and the difference in magnitude, and the flux
  and the magnitude of each star, all with their errors. A check star shows whether the others are constant.
- Images are kept in memory, and only what is asked for is read. Several processes share the work on many images, and
  results that are too large for the memory go to temporary files.
- Every operation is written to the header's history.
- Times: JD, HJD, BJD and airmass, and moving the time in a header, in the library and on the command line, too.
- Masks and uncertainties are kept, compressed files (`.fz`, `.gz`, `.bz2`) are read and written, and a FITS cube can be
  split into images, each with its own time, exposure or wavelength.
- A file with several images, such as one for each CCD, gives all of them: `mosaic.fits[1]`, `mosaic.fits[2]`, named as in
  IRAF. An operation changes only its own image in the file, and copies of the images of one file are one file again.
- Images can be written as another kind of file, and `myraf convert` and the window's *Convert* do the same: one FITS file
  with all images, one for each, a FITS cube, an MP4 or GIF video, or ADV (Astronomical Digital Video). A cube and an ADV
  file keep the header of every image. ADV files, as SharpCap records them for occultations, can be read, too.
- Images become pictures, too: `myraf convert image.fits --to png --output image.png`, or `jpg` and `tiff`, with one pixel
  for each pixel. `save(..., save_as="png")` and the window's *Convert* do the same.
- Shift, rotate and bin can give the same pixels as IRAF; they are compared with the output of IRAF 2.18.1.
- What an image does not cover after it was shifted, rotated or aligned is masked. Combining leaves it out and says how many
  images each pixel has, and photometry gives no magnitude for a star there.
- `combine` brings the sky of the images to one level first, the mean of all. Otherwise there is a step where some of them end.
  `zero` says which level, as in IRAF or a number, an image or its place, and `zero=None` leaves the sky as it is.
- `fix_sky`, `myraf fix-sky` and *Fix sky* in the window do the same without combining.
- Images with a `TNX` or `ZPX` WCS, as those of KPNO and of IRAF's `mscred`, keep it with its polynomial when they are
  cropped, binned, shifted, rotated or aligned, so IRAF and astropy find the same positions. It is also read when a
  `WAT` card ends with a blank, where astropy alone finds no WCS, and with all of its coefficients when one of them is
  0, where astropy alone loses those after it and gives wrong positions. The two axes may have half cross terms and
  different orders, where astropy alone gives wrong positions or no WCS, and can crash Python.
- One set of settings and observatories for the library, the command line and the window.
- The window remembers the options of every tool. Align, Shift and Rotate share theirs, so *As IRAF* is ticked once for all
  three, there or in Settings. An image window saves what it shows as a PNG, JPEG or PDF file.
- New documentation, with example notebooks.
- A compact format for tables, `--format compact`, with what one needs first in few characters. `MYRAF_FORMAT` or the
  setting `format` choose a format for all commands, and `--save` writes the whole table to a file.
- `--columns`, `--sort` and `--limit` choose what a command prints of its table. `--sort -flux` has the largest first.
- Photometry with one row for each star, also in several apertures: `photometry(..., wide=True)`, `myraf phot --wide` and a
  box in the window. What depends on the aperture has its radius in its name, such as `mag_3` and `mag_5`.
- In a batch the same warning is said once, with the number of images and the first of them, and no longer for every
  image. The window's log has the warnings of all processes.
- `myraf info`, `info()` and the window's *Statistics* say what an image is: its size, filter, exposure and date, where it
  is on the sky, how it was corrected, and, if you want, the level of the sky and the width of its stars.
- Photometry warns when it was given no exposure and the header has one in `EXPTIME`. It still takes 1 second then, as IRAF
  does. In the window the warnings of *Photometry* are shown when the table opens.
- The signatures say which values an option takes, so an editor offers them, and a type checker finds a wrong one before the
  script runs. `myraflib.inputs` has the types of positions, places and times.
- The help of every command ends with examples, and `help()` of the methods that one needs first has them, too, also for a
  whole night.
- `--format json` has all that a program needs: beside the rows the units, the options of the measurement, how each image
  was placed with `phot --track`, and the warnings. An error is JSON, too, with its kind and what helps. Commands that
  write files take `--format json` and say which files they wrote.
- The tables of `extract`, `daofind` and `background_level` have their options in `meta`, as those of photometry have.
- Combining, correcting and cosmic-ray cleaning say what they did, in the numbers that one would look at first: how much was
  left out, median and noise before and after, the factor of the dark, how bright the corners are against the middle, how
  many cosmic rays there were and which stars they hit. The commands print it, `--format json` has it under `summary`, the
  window has it in its log, and a script gets it with `logging.basicConfig(level="INFO")`.
- Stars that a cosmic ray hit keep their brightness when they are cleaned. MYRaf measures the profiles of the stars, finds rays
  in the light of bright stars, too, and fills the pixels of a star from its own profile. In real images half of such stars
  come within 0.5 % of their true brightness; with L.A.Cosmic alone it is 2.6 %. `myraf clean --no-stars`,
  `cosmic_clean(stars=False)` and a box in the window switch it off.
- A short guide for LLMs that work with MYRaf comes with it: `myraf guide` prints it, and `myraf --help` names it in its
  first lines. It has a command, ready to copy, for each usual job.

### Changed

- An operation changes the image and its file, unless `save_to` names a folder for a changed copy. `output` and
  `override` are gone, and the error for them says what to use.
- Tables are astropy `QTable`s, not pandas `DataFrame`s, and `image` is a column, not the index.
- The commands print tables; JSON needs `--format json`.
- `rotate` takes degrees, not radians, and turns counter-clockwise with row 0 at the bottom.
- Pictures and videos are read the way up they look, as in IRAF: the bottom row is row 0. It was the top row, so `y` counts
  from the other side.
- The defaults are IRAF's, or SExtractor's for `extract`. Master zeros, darks and flats are averages with rejection, not
  medians, and a dark is scaled to the exposure. Only flats differ from IRAF: they are scaled by their median, as IRAF's
  estimate of the mode can be several percent off where the corners are darker. `scale="mode"` gives IRAF's master flat.
- Two settings of `extract` are called what they are: `n_pixels`, the smallest area of a source, was `maximum_area`, and
  `threshold` was `sigma`. The old names still work, and the settings file keeps them.
- An image that cannot be processed stops the work with an error. It was left out of the result, with a message in the
  log.
- The library and the command are installed with `pip install myraf`; the window needs `pip install "myraf[gui]"`.
- No C compiler is needed: sep and astroalign are gone. pandas and PyQt5 are no longer needed either.

### Faults of MYRaf 3 that are fixed

Files and headers:

- Pixels with decimals were saved as whole numbers. A flat with a mean of 1 became zeros and ones.
- Crop, bin, shift, rotate, align and plate solving threw away the header, except for the WCS.
- The WCS after bin, shift and rotate was fitted to 20 random positions, for bin and rotate rounded to whole pixels. It was
  not exact, and not the same twice.
- If the folder in `output` did not exist, the results of many images went to temporary files, which were then deleted.
- For an image in an extension, the header came from another part of the file. The keywords of the primary header count for
  it, too, if it says so with `INHERIT`, as in IRAF.
- `hedit` without a comment deleted the comment that was there.
- A combined image had no header, so a master dark could not be scaled to the exposure.

Pixels:

- `value(x, y)` and `im value` gave the pixel at column `y`, row `x`.
- `bin([x, y])` and `im bin` used the factor for `x` on the rows, and the one for `y` on the columns.
- `combine(clipping="minmax")` rejected nothing.
- Cleaning cosmic rays left those at the border of an image, and changed sharp stars near it that no ray had hit.
  With `cleantype="median"` the pixels that were hit became 0; it does the same as `medmask` now. Pixels without a value
  (NaN or infinite) spread to others, at worst to thousands.
- Dead pixels of a flat, at or below 0, gave infinite pixels or ones of the wrong sign, without a message. Now flats are
  combined with a lowest value of 1, as in IRAF, and dividing by a flat with such pixels gives a warning.

Photometry:

- The sky was not subtracted from the flux, so magnitudes were too bright.
- The signal to noise ratio was worked out from one pixel, at `x` and `y` the wrong way round, and with the noise of the
  sky in place of its level.
- The errors were worked out with the level of the sky in place of its noise, and the exposure in place of the gain.
- `extract` should have raised an error when it found no source, but its check was never true. It returns an empty table
  now.

Times and sky positions:

- The header calculator wrote the HJD as `MY_BJD` and the BJD as `MY_HJD`.
- A video with a start time got wrong times.
- `map_to_sky` rounded the corners of the image to 0.1 degrees, so objects on small fields could be missing.
- `solve_timeout` had no effect.

Command line, window and installation:

- `im rotate` always failed, `im align` did not take the number of an image as the reference, and `--sepmed` and
  `--gain_apply` of `im clean` could not be turned off.
- The window froze while an image was being processed.
- The package lacked the files of `im` and of the window, so neither started after `pip install`.
