# Reference outputs

Outputs of independent software that the tests compare MYRaf with. The tools
were run once by hand; the tests only read the saved arrays.

## `iraf/`: geometry

IRAF 2.18.1 (Debian package `iraf` 2.18.1-2, amd64), tasks `images.imgeom`:
`imshift`, `rotate` and `blkavg`. The exact commands and parameters are in
`iraf/geometry.cl`; parameters not given there have IRAF's defaults.

- `input.npy` is the input: 83 x 67 pixels, float32, random values from 100 to
  1000. The size leaves partial blocks at both edges for `blkavg` 4 x 3.
- Every other array is the output of the command that names it.

To regenerate: write `input.npy` to `input.fits` (32-bit real), run
`irafcl -f geometry.cl` in that folder, and save each output as `.npy`.

Known differences from IRAF, so not saved here:

- `imshift` with `sinc` or `lsinc` gives wrong pixels in this IRAF.
  `t_imshift.x` passes the shift's fraction to `msisinit` in double precision,
  but `msisinit` takes a real, so the sinc table is made for another shift. On
  a smooth image the result was off by 7 to 38% of the signal's amplitude,
  or NaN. MYRaf uses the right fraction. `rotate` is not affected and its
  `sinc` and `lsinc` outputs are compared.
- IRAF reflects only once. If a shift, plus the interpolant's margin, reaches
  more than an image width outside, IRAF stops with "Pixel subscript out of
  bounds" or returns garbage; MYRaf keeps folding.
- `blkavg` on integer images works in integer arithmetic and truncates; `bin`
  returns float32 averages.

## `iraf/`: combining, calibration, photometry, arithmetic, times

The same IRAF 2.18.1, with `noao` (Debian package `iraf-noao` 2.18.1-2). `iraf/make.py` makes the inputs, runs the
`.cl` scripts beside it and saves everything; a second run gives the same files bit for bit. It needs `irafcl` and
`mkiraf`, and uses a home folder of its own, so no IRAF setting of yours plays a part:

    python tests/golden/iraf/make.py

All images are made up. Parameters not given in a script have IRAF's defaults.

| Folder | Tasks | Input |
|---|---|---|
| `combine/` | `combine`, `zerocombine`, `darkcombine`, `flatcombine` (`noao.imred.ccdred`); `imcombine` (`images.immatch`) for `sum`, which `combine` has not | 7 real and 7 16-bit images of 32 x 24 pixels with outliers, and their masks; 12 images of 150 x 9 pixels with stars that are not quite at the same place, as after aligning, and what lies beyond the border of each; the same 12 with another sky and exposure each, for `zero`; for that the 16-bit images are also there as real numbers, as IRAF would cut theirs to whole numbers, and MYRaf does so only without `zero`; `cases.txt` has the options of each run |
| `ccdproc/` | `ccdproc` (`noao.imred.ccdred`) | an unsigned 16-bit image, and a zero, dark and flat |
| `flats/` | `flatcombine` with `process=yes`, so that `ccdproc` corrects the flats first (`noao.imred.ccdred`) | five raw flats with a dead column, two rows without light and a pixel that is always 0, corrected with the zero of `ccdproc/`, with `minreplace` 1 and 400; and the same flats brought to a mean of 1, with nothing left to correct |
| `phot/` | `phot`, `txdump` (`noao.digiphot.apphot`) | 12 stars, among them two at the edge, one off the image, a hole, and two away from the position given; the same with four bad pixels |
| `widths/` | `psfmeasure` (`noao.obsutil`) with `size="FWHM"` | six stars, three with the profile of Gauss and three of Moffat, 2, 3 and 5 pixels wide |
| `arith/` | `imarith` (real), `imstatistics` (`images.imutil`) | two real and two 16-bit images |
| `times/` | `setjd`, `setairmass` (`noao.astutil`); the sidereal time from `asthedit` | six dates, targets and exposures, one site |

The images are too small for the sampling of large ones (every j-th row and column) in the scaling statistics. That was
compared on flats of 2048 x 2048 pixels in phase 9 (issue #100): the master flat was the same in every pixel.

The same as IRAF: `combine` with every rejection, scaling, `zero` and method, with masks, and its presets (flats with
`scale="mode"`), to the last bit;
flats with dead pixels, corrected and combined, to the last bit;
`imarith`, to the last bit; `ccdproc` and `imstat`, to rounding; the first step of the centring; the centroid of the sky's
histogram; and the flux, magnitude and error that follow from a given sum and sky.

Different on purpose, or because IRAF rounds; the tests have the limits:

- `flatcombine` scales by the mode, `flat_combine` by the median: IRAF's estimate of the mode can be several percent off
  where the corners of a flat are darker (question 109 of the plan).
- IRAF has the clipping of `combine` twice, and MYRaf has that of `ccdred` (question 62 of the plan). `imcombine` of
  `images.immatch` is a newer copy: it goes on up to the highest value that is kept, and its sigma stays the same after
  `nkeep` brought values back. On 16 aligned images of a real night 64 of 4,194,304 pixels differ, all in bright stars.
- `ccdproc`: IRAF divides by the flat's mean in the header (`CCDMEAN`, seven digits). After `flatcombine` this is not the
  mean of the master flat but an estimate from the means of the flats, so real images differ by a constant factor
  (7.5e-5 in phase 9). MYRaf uses the mean of the master flat.
- `ccdproc`: if only one of the image and the dark has `DARKTIME`, IRAF compares it with the other's `EXPTIME`; MYRaf then
  uses `EXPTIME` of both.
- `ccdproc`: IRAF raises the pixels of a flat below `minreplace` while it corrects the flat with something else, and leaves
  a flat alone that has nothing left to correct. In MYRaf `flat_combine` raises them, but not in flats with a median below
  10 times `minreplace`. For raw flats and for flats with a mean of 1 the result is the same.
- `phot`, edge of the aperture: IRAF weighs a pixel by `radius + 0.5 - distance` (within 0 to 1), MYRaf by its exact area.
  The sums differ by up to 3.5% in an aperture of 2 pixels, 0.7% in 3.5 and 0.2% in 6 (stars with a sigma of 1.5 pixels).
- `phot`, centring: IRAF stops when a step is shorter than a pixel, MYRaf goes on until the star does not move (up to
  0.02 pixels here, 0.08 for the star that is 1.1 pixels off, 0.18 on the real images of phase 9). Where the star is
  further away than `maxshift`, IRAF measures at the centre it found, MYRaf at the position given.
- `phot`, sky: IRAF clips about the level itself, up to 50 times, with a first cut that is as wide on both sides, and its
  median is the mean of the middle 5%. MYRaf clips about the plain median, up to 10 times. The level differs by up to
  0.05 of the sky's sigma, with `centroid` by up to 0.08. IRAF's rules written in numpy give its pixel counts exactly, so
  there is no other cause. `phot/centroid_sky.csv` has the levels of the histogram without clipping; they are the same.
- `phot`, codes: IRAF's help and its program disagree on `sier` 201 and 202, and MYRaf follows the help. MYRaf also gives
  `pier` 304 for a flux below 0 and `cier` 101 for a star off the image without centring; IRAF gives 0.
- `phot`, an aperture that reaches over the edge of the image: neither measures it, but IRAF writes 0 for its flux and
  MYRaf NaN. If this is the smallest aperture, IRAF gives 301 ("outside") and MYRaf 302 ("partially outside").
- `phot`, bad pixels: IRAF knows them by `datamin` and `datamax`, MYRaf by the mask and NaN. Neither gives a magnitude for
  an aperture with one (305). IRAF's flux has the bad value in it, MYRaf's leaves the pixel out.
- `psfmeasure`: IRAF's width of a star is up to 0.5 pixel smaller than MYRaf's, which takes the centring and the sky of
  its photometry. For these stars IRAF's is up to 0.2 pixel below the true width, and MYRaf's up to 0.3 above it.
- `setjd`: IRAF's HJD has a rounded light time (0.005770 d for one astronomical unit, not 0.0057755 d), up to 0.5 s in all.
- `setairmass`: IRAF has mean sidereal time and precession only, up to 3e-4 in the airmass.

Not compared: a division by zero in `imarith`, where IRAF writes its parameter `divzero`, 0, and MYRaf infinity.
