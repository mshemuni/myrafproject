# MYRaf 4, for LLMs

Copy these commands, change names and numbers; several in one step (`&&`). `myraf COMMAND --help` only for what is missing.

## Rules
- Without `-o FOLDER` the FILES THEMSELVES change. Copies keep their names; an existing file is an error.
- A command does the same to every file it gets: find those that need it with `hselect -k KEY`. One bad file stops the batch (not `reduce`): leave it out.
- Pixels count from 0, x is the column.
- `-f compact` prints 20 rows at most, `--save` writes all: .ecsv, or .csv after a `#` line. `--columns`, `--sort` (`-mag`: largest first) and `--limit` choose.
- Never `--force` a correction.
- Do not calculate results again: tests compare `combine`, `ccdproc` (`reduce` is both), `arith`, `stat`, `bin`, `phot`, HJD and airmass with IRAF's; sky positions stay right. `reduce`, `combine`, `ccdproc` and `clean` print what to check.
- Master zeros and darks are 0.1 to 0.3 x the noise too low, as IRAF's; not with `--reject avsigclip`.

## Look
    myraf group "night/*.fits" -k IMAGETYP FILTER EXPTIME -f compact
    myraf info "night/*.fits" --columns image size kind filter fwhm --sort -fwhm -f compact

## A night: masters, then correct
    myraf reduce "night/*.fits" -o done --masters master
It reads from the headers what each image is, makes zero.fits, dark-120s.fits, flat-V.fits..., corrects each object with those of its size, filter and exposure, and names what it leaves out: no master fits, corrected before, broken. With masters that are there (`none`: do without):

    myraf reduce "night/obj*" --zero master/zero.fits --dark "master/dark*" --flat "master/flat*" -o one
Single steps: `combine --kind zero` (`dark`, `flat`), `ccdproc`.

## Cosmic rays, headers
    myraf clean "done/*.fits" --gain 1.5 --readnoise 6 --no-gain-apply -o clean
    myraf hedit "done/*.fits" -k OBSERVER -v "A. Reader" -k SITE -v TUG -o edited
    myraf hcalc shift "edited/*.fits" --amount -3 --unit h --output-key DATE-OBS -o utc

## Align, combine, measure stars
    myraf align "done/*.fits" -o aligned
    myraf combine "aligned/*.fits" --output sum.fits
    myraf daofind sum.fits --fwhm 5 --threshold 10 --save stars.ecsv --limit 5 -f compact
    myraf phot sum.fits -p stars.ecsv -a 3 5 --wide --itime EXPTIME --epadu GAIN --save phot.ecsv --sort mag_5 --limit 9 -f compact
    myraf background sum.fits
    myraf show sum.fits -p stars.ecsv --output stars.png
`--fwhm` is what `info` measured. `--wide`: a row per star, with `mag_3`, `flag_3`; else one per aperture, with `mag`, `flag`. Trust stars with empty flags (masked when read back). `align` masks empty borders.

## Light curve
    myraf lightcurve "done/*.fits" -p stars.ecsv --star 1 --comparison 2 3 --check 4 -a 5 --epadu GAIN --site 36.82 30.34 2500 --save curve.ecsv -f compact
A row per image: `bjd` (TDB, mid-exposure), `airmass`, `dmag` (star minus comparisons); the file also has `flux_star`, `mag_comparison1`..., with errors. Stars: `id`s of `-p`, "RA DEC", or "X Y" with `--pixels`; they are followed. `--site`: north, east, metres. `hcalc timing` writes times to headers.

## Pixels and sky
    myraf s2p sum.fits --sky "305.0 4.63" --sky "305.01 4.64" -f compact
    myraf p2s sum.fits --xy 75 28
    myraf value sum.fits --xy 75 28
    myraf crop "done/*.fits" --x 20 --y 30 --width 100 --height 80 -o cropped
    myraf bin "cropped/*.fits" --factor 2 -o binned
    myraf arith "done/*.fits" sub sum.fits -o difference
Also `arith FILE div 2`, `fix-sky`, `rotate -d 90`, `shift --dx 3.5 --dy -2`. `map2sky` and `solve` need the internet.

## Pictures, videos, cubes
    myraf convert sum.fits --to png --output sum.png
    myraf convert "done/*.fits" --to mp4 --fps 5 --limits 200 900 --output night.mp4
    myraf convert "done/*.fits" --to cube --output cube.fits
    myraf from-video night.mp4 --start-time 2026-07-15T21:00:00 -o frames
    myraf from-cube cube.fits -o planes
Also `--to adv`, `from-adv`, `from-image`. Row 0 is the bottom of a picture.

## Python, for what no command does
    from myraflib import FitsArray
    images = FitsArray.from_pattern("done/*.fits")
    pixels = images[0].data()
    images.bin(2, save_to="small")
