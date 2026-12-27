# MYRaf 4, for LLMs

Reduces astronomical images and measures stars, as IRAF does. Write Python with `myraflib` and print little. MYRaf 3 worked differently: its `im`, `output=`, `override=`, `add()` and DataFrames are gone.

## Rules
- An operation changes the image AND ITS FILE unless you give `save_to="folder"`. Always give it. A file that is there already is an error. `+ - * / **` make a new image in memory.
- Pixels count from 0, x is the column: `image.data()[y, x]`.
- `photometry`: give `itime="EXPTIME"`, and `epadu="GAIN"` if the header has it; else magnitudes are for 1 second. Trust only rows with `flag == ""`.
- `daofind` needs `fwhm`, the width of the stars in pixels. `info(stars=True)` measures it: column `fwhm`.
- A correction is refused the second time. `force=True` is not the answer.
- Results are astropy QTables, too long to print. `compact(table)` is short: 20 rows at most, the brightest stars of an image. `compact(table, columns=["id", "mag"], sort="mag", limit=5)` chooses; `"-mag"` sorts from the largest.
- `solve_field` (astrometry.net, needs a key) and `map_to_sky` (Simbad) use the internet.

## Images
`Fits.from_path(file)` is one image, `FitsArray.from_pattern("night/*.fits")` many, with the same methods. `images[0]`, `images[2:5]`, `images.group_by("FILTER")["V",]`.
Both: `info()` (what they are: size, filter, exposure, sky position, corrections), `hselect(keys)`, `hedit(keys, values)`, `imstat()`, `crop(x, y, width, height)`, `bin(factor)`, `align(reference)`, `cosmic_clean(gain=, readnoise=)`, `extract()`, `skys_to_pixels("05:41:00 -02:27:00")`, `pixels_to_skys(x, y)`, `show(output="a.png", sources=table)`. More, with examples: `help(Fits.crop)`, `myraf crop --help`.

## A night: masters, then correct
    from myraflib import Fits, FitsArray
    from myraflib.tables import compact
    groups = FitsArray.from_pattern("night/*.fits").group_by("IMAGETYP")
    zero = groups["zero",].zero_combine("master/zero.fits")
    dark = groups["dark",].zero_correction(zero, save_to="tmp").dark_combine("master/dark.fits")
    flat = groups["flat",].ccdproc(zero=zero, dark=dark, save_to="tmp").flat_combine("master/flat.fits")
    images = groups["object",].ccdproc(zero=zero, dark=dark, flat=flat, save_to="reduced")

## Stars on one image
    stars = images[0].daofind(fwhm=5, threshold=10)
    table = images[0].photometry(stars, apertures=5, calgorithm="centroid", itime="EXPTIME")
    print(compact(table[table["flag"] == ""], limit=5))

## A light curve
    timed = images.set_timing(target="20:20:00 +04:38:00", location=(lat, lon_east, metres), save_to="timed")
    table = timed.photometry(stars, track=True, apertures=5, itime="EXPTIME", epadu="GAIN", headers=["MY-BJD"])
`track` follows the stars, so the images need not be aligned. `stars` come from the first image; `id` 1, 2, ... is their order. The time is in `MY-BJD_hea`. Subtract the `mag` of a comparison star.

## In the shell
`-o folder` is `save_to`. `-f compact` prints a short table, and `--save` writes all of it to a file, for `QTable.read("phot.ecsv")`. `--columns id mag --sort mag --limit 5` chooses; `--sort -mag` has the largest first.

    myraf ccdproc raw/*.fits --zero master/zero.fits --flat master/flat.fits -o done
    myraf info done/a.fits --stars -f compact
    myraf daofind done/a.fits --fwhm 5 --threshold 10 -f compact --save stars.ecsv
    myraf phot done/*.fits -p stars.ecsv --track -a 5 --itime EXPTIME -f compact --save phot.ecsv
