from myraflib import FitsArray

groups = FitsArray.from_pattern("night/*.fits").group_by("IMAGETYP")
zero = groups["zero",].zero_combine("master/zero.fits")
dark = groups["dark",].zero_correction(zero, save_to="tmp").dark_combine("master/dark.fits")
flat = groups["flat",].ccdproc(zero=zero, dark=dark, save_to="tmp").flat_combine("master/flat.fits")
print(groups["object",].ccdproc(zero=zero, dark=dark, flat=flat, save_to="reduced"))
