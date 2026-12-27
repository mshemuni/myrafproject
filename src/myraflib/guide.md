# MYRaf 4, for LLMs

Reduces astronomical images and measures stars, as IRAF does. Write Python with `myraflib` and print little. MYRaf 3 worked differently: its `im`, `output=`, `override=`, `add()` and DataFrames are gone.

## Rules
- An operation changes the image AND ITS FILE unless you give `save_to="folder"`. Always give it. A file that is there already is an error. `+ - * / **` make a new image in memory.
- Pixels count from 0, x is the column: `image.data()[y, x]`.
- `photometry`: give `itime="EXPTIME"`, and `epadu="GAIN"` if the header has it; else magnitudes are for 1 second. Trust only rows with `flag == ""`.
- `daofind` needs `fwhm`, the width of the stars in pixels. `photometry(..., fwhm_gauss=True)` measures it.
- A correction is refused the second time. `force=True` is not the answer.
- Results are astropy QTables. Choose columns and rows, and `round`, before you print.
- `solve_field` (astrometry.net, needs a key) and `map_to_sky` (Simbad) use the internet.

## Images
`Fits.from_path(file)` is one image, `FitsArray.from_pattern("night/*.fits")` many, with the same methods. `images[0]`, `images[2:5]`, `images.group_by("FILTER")["V",]`.
Both: `hselect(keys)`, `hedit(keys, values)`, `imstat()`, `crop(x, y, width, height)`, `bin(factor)`, `align(reference)`, `cosmic_clean(gain=, readnoise=)`, `extract()`, `skys_to_pixels("05:41:00 -02:27:00")`, `pixels_to_skys(x, y)`, `show(output="a.png", sources=table)`. More: `help(Fits.crop)`.

## A night: masters, then correct
    from myraflib import Fits, FitsArray
    groups = FitsArray.from_pattern("night/*.fits").group_by("IMAGETYP")
    zero = groups["zero",].zero_combine("master/zero.fits")
    dark = groups["dark",].zero_correction(zero, save_to="tmp").dark_combine("master/dark.fits")
    flat = groups["flat",].ccdproc(zero=zero, dark=dark, save_to="tmp").flat_combine("master/flat.fits")
    images = groups["object",].ccdproc(zero=zero, dark=dark, flat=flat, save_to="reduced")

## Stars on one image
    stars = images[0].daofind(fwhm=5, threshold=10)
    table = images[0].photometry(stars, apertures=5, calgorithm="centroid", itime="EXPTIME")
    table = table[table["flag"] == ""]; table.sort("mag"); table.round(3)
    print(table["id", "x_centroid", "y_centroid", "mag", "mag_err"][:5])

## A light curve
    timed = images.set_timing(target="20:20:00 +04:38:00", location=(lat, lon_east, metres), save_to="timed")
    table = timed.photometry(stars, track=True, apertures=5, itime="EXPTIME", epadu="GAIN", headers=["MY-BJD"])
`track` follows the stars, so the images need not be aligned. `stars` come from the first image; `id` 1, 2, ... is their order. The time is in `MY-BJD_hea`. Subtract the `mag` of a comparison star.

## In the shell
`-o folder` is `save_to`. Tables are long, so write them to a file. Its first line is a comment: `Table.read("phot.csv", format="csv", comment="#")`.

    myraf ccdproc raw/*.fits --zero master/zero.fits --flat master/flat.fits -o done
    myraf daofind done/a.fits --fwhm 5 --threshold 10 --format csv > stars.csv
    myraf phot done/*.fits -p stars.csv --track -a 5 --itime EXPTIME --format csv > phot.csv
