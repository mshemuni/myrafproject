# MYRaf 4, for LLMs

Copy these commands, change names and numbers; several in one step (`&&`). `myraf COMMAND --help` only for what is missing.

## Rules
- Without `-o FOLDER` the FILES THEMSELVES change. Copies keep their names; an existing file is an error.
- A command does the same to every file it gets: find those that need it with `hselect -k KEY`. One bad file stops the batch: leave it out.
- Pixels count from 0, x is the column.
- `-f compact` prints 20 rows at most, `--save` writes all: .ecsv, or .csv after a `#` line. `--columns`, `--sort` (`-mag`: largest first) and `--limit` choose.
- Never `--force` a correction.
- Do not calculate results again: tests compare `combine`, `ccdproc`, `arith`, `stat`, `bin`, `phot`, HJD and airmass with IRAF's; sky positions stay right. `combine`, `ccdproc` and `clean` print what to check.
- Master zeros and darks are 0.1 to 0.3 x the noise too low, as IRAF's; not with `--reject avsigclip`.

## Look
    myraf group "night/*.fits" -k IMAGETYP FILTER EXPTIME -f compact
    myraf info "night/*.fits" --columns image size kind filter fwhm --sort -fwhm -f compact

## Masters, then correct
A night by its headers, in Python (`save_to` is `-o`):

    import logging
    from myraflib import FitsArray
    logging.basicConfig(level="INFO")
    kinds = FitsArray.from_pattern("night/*.fits").group_by("IMAGETYP")
    zero = kinds["zero",].zero_combine("master/zero.fits")
    dark = kinds["dark",].zero_correction(zero, save_to="tmp").dark_combine("master/dark.fits")
    for (band,), flats in kinds["flat",].group_by("FILTER").items():
        flat = flats.ccdproc(zero=zero, dark=dark, save_to="tmp").flat_combine(f"master/flat-{band}.fits")
        kinds["object",].group_by("FILTER")[band,].ccdproc(zero=zero, dark=dark, flat=flat, save_to="done")

One by one (also `--kind dark`, `flat`):

    myraf combine "night/zero*" --kind zero --output zero.fits
    myraf ccdproc "night/obj*" --zero zero.fits --dark master/dark.fits --flat master/flat-V.fits -o one

## Cosmic rays, headers
    myraf clean "done/*.fits" --gain 1.5 --readnoise 6 --no-gain-apply -o clean
    myraf hedit "done/*.fits" -k OBSERVER -v "A. Reader" -k SITE -v TUG -o edited
    myraf hcalc shift "edited/*.fits" --amount -3 --unit h --output-key DATE-OBS -o utc

## Align, combine, measure stars
    myraf align "done/*.fits" -o aligned
    myraf combine "aligned/*.fits" --output sum.fits
    myraf daofind sum.fits --fwhm 5 --threshold 10 --save stars.ecsv --limit 5 -f compact
    myraf phot sum.fits -p stars.ecsv -a 3 5 --itime EXPTIME --epadu GAIN --save phot.ecsv --sort mag --limit 9 -f compact
    myraf background sum.fits
    myraf show sum.fits -p stars.ecsv --output stars.png
`--fwhm` is what `info` measured. `phot` has a row for each star and aperture: trust those with an empty `flag` (masked when read from a file). Without `--itime` magnitudes are for 1 second. `align` fills borders with the last pixel.

## Light curve
    myraf hcalc timing "done/*.fits" --target "20:20:00 +04:38:00" --site 36.82 30.34 2500 -o timed --limit 1 -f compact
    myraf phot "timed/*.fits" -p stars.ecsv --track -a 5 --itime EXPTIME --epadu GAIN --headers MY-BJD MY-ARMSS --save curve.ecsv --limit 2 -f compact
`--site`: north, east, metres. MY-BJD is TDB, mid-exposure. `--track` follows the stars; with a WCS `--sky "RA DEC"`, once for each star, does too. Then subtract the `mag` of two `id`s.

## Pixels and sky
    myraf s2p sum.fits --sky "305.0 4.63" --sky "305.01 4.64" -f compact
    myraf p2s sum.fits --xy 75 28
    myraf value sum.fits --xy 75 28
    myraf crop "done/*.fits" --x 20 --y 30 --width 100 --height 80 -o cropped
    myraf bin "cropped/*.fits" --factor 2 -o binned
    myraf arith "done/*.fits" sub sum.fits -o difference
Also `arith FILE div 2`, `rotate -d 90`, `shift --dx 3.5 --dy -2`. `map2sky` and `solve` need the internet.

## Pictures, videos, cubes
    myraf convert sum.fits --to png --output sum.png
    myraf convert "done/*.fits" --to mp4 --fps 5 --limits 200 900 --output night.mp4
    myraf convert "done/*.fits" --to cube --output cube.fits
    myraf from-video night.mp4 --start-time 2026-07-15T21:00:00 -o frames
    myraf from-cube cube.fits -o planes
Also `--to adv`, `from-adv`, `from-image`. Row 0 is the bottom of a picture.
